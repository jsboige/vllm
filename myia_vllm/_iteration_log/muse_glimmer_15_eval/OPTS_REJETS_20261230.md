# Optims rejetées avant la panne — ce qui ralentit, et ce qu'il reste à mesurer

**Question du user (30/12 15:00Z, verbatim)** : « Si ça tient, j'aimerais après ça qu'on remette sur la table toutes les
optims rejetées juste avant la panne, en essayant de comprendre ce qui ralenti et pourquoi. »

**Porte** : le mot « tenu » est défini par la lane comme **48 h sans erreur PCIe corrigée sur le port `00:01.1`,
sans perte de GPU 1 et sans bascule**, soit **à partir du 01/01 16:09Z** (le user peut raccourcir). Ce fichier est
l'inventaire qui précède l'étude ; **l'étude elle-même n'est pas faite** et rien ici n'est mesuré depuis le 29/12.

**Sources** : `GPU1_LOSS_20261228.md` (tableau des variantes, 29/12), `community_recipe/README.md` (recette et état de
chaque brique), `RESULTS_20261220.md` (DFlash), `docs/history/current-state-history.md` (historique des décisions),
`CLAUDE.md` (état courant).

---

## 1. Ce qui a été mesuré le 29/12 (une carte = GPU 2, médiane de trois passes)

Même jeu de prompts, aucun autre trafic, **pas de tier KV**, pool KV 513 185 jetons à chaque passe. Débit en jetons
de sortie ; le premier jeton est le premier *visible* (Muse écrit d'abord 30 à 45 jetons cachés).

| Variante | 1 requête | 16 requêtes courtes | 6 × 12K jetons | 32K à froid, 1er jeton | 32K à nouveau, 1er jeton |
|---|---|---|---|---|---|
| `v0` : vLLM 0.35, réglages prod | 42,7 | 213,2 | 47,9 | 11,62 s | 1,35 s |
| `v0360` : vLLM 0.36.0 | 37,4 (−13 %) | 183,9 (−14 %) | 47,7 (0 %) | 11,79 s | 1,13 s |
| `v2` : 0.35 + attention GQA-packed | 40,7 (−5 %) | 205,4 (−4 %) | **49,5 (+4 %)** | 11,43 s | 0,98 s |

**Lecture, sans enjoliver** :

- **vLLM 0.36.0 n'est pas retenu.** Le débit *par requête qui décode* est égal (50,5 jetons/s) : la perte est sur
  les prompts courts (−13 % et −14 %), et **sa cause n'est pas connue**. Le changement amont qui accélère le décodeur
  de ce modèle (#76086) annonce son gain sur une autre carte.
- **L'attention GQA-packed est en service sur la paire.** Sur les contextes longs — ce que la flotte envoie — les
  passes ne se recouvrent pas et chaque requête décode **9 % plus vite** (20,7 → 22,5 jetons/s). Les −4 % et −5 %
  sur prompts courts sont **dans l'étalement des passes**.
- **Images sur 0.36.0 : non vérifié.** La variante qui accepte les images s'est arrêtée au boot après 51 s et la
  cause n'a pas été gardée dans le journal.
- **Non mesuré** : `--block-size 32`, 0.36.0 avec l'attention GQA-packed, le drafter DFlash à PP=2.
- **Une note ancienne est tombée** : « le tier RAM fait tomber la carte unique à 2 jetons/s » **n'est pas établie** —
  sans le tier, la carte unique était aussi lente sous la même charge.

## 2. Les optims à remettre sur la table, et l'état de chacune

| Optim | Mesure | Cause connue ? | État | Ce qu'il faudrait |
|---|---|---|---|---|
| vLLM 0.36.0 | −13 % / −14 % sur prompts courts, 0 % sur 12K, 1er jeton 32K égal | **non** | non retenu | Reproduire la perte sur la paire 0+1 en service, avec le profil prod (PP=2, tiers) — puis isoler le changement amont candidat |
| `--block-size 32` (préfixe : 128 jetons au lieu de 256) | **aucune** | — | jamais mesuré | Une seule variante à la fois, même banc que le 29/12 |
| 0.36.0 **+** GQA-packed | **aucune** (les deux briques n'ont jamais été mesurées ensemble) | — | jamais mesuré | Idem : c'est la combinaison que la prod utilise maintenant |
| Images sur 0.36.0 | variante arrêtée au boot à 51 s, cause non gardée | — | écarté | Relancer et **garder le journal** du boot |
| DFlash (drafter) **avec** les tiers KV | 49-60 jetons/s en flux simple, contre **158,8** pour le drafter **sans** les tiers (21/12) | **non établie** | non retenu | Isoler le tier du drafter : c'est la seule cause de ralentissement **réelle et non comprise** de la liste |
| DFlash à PP=2 | **aucune** (`VLLM_SPEC_CONFIG_MUSE15` : ×3,40 en flux simple sans les tiers, pool GPU ÷ 3,55, plus lent avec) | — | jamais tenté | Mesure sur la paire, tiers activé puis désactivé, sans faire tomber la prod sans annonce |
| Attention GQA-packed | +4 % sur 12K jetons, +9 % par requête qui décode | oui (noyau Triton) | **en service** | Ne pas la re-tester : mesurer la **base** autour d'elle |

**Reste hors de cette liste, pour mémoire** : Genesis (retiré le 08/11), TurboQuant k8v4 (−33 % à N=1, dominé par
NVFP4), la famille spec-dec au sens large — **CLOSE 0/5** (DFlash −15 % à 5 utilisateurs, DSpark −33 % à N=16,
MTP −36 % en flux simple), K2-Horizon, Inkling 2 Mini, les quants Qwen4 `derikn` / `nokeepai` NVFP4 / Nanbeige /
SenseNova (triage du 13/12). Aucun de ces rejets n'a été réévalué sur la paire rendue ; ils restent **rejetés sans
nouvelle mesure**.

## 3. Ce qui rendra la re-mesure propre (et les pièges)

- **Le banc du 29/12 a tourné sur la carte 2 seule** (GPU 1 étant hors du bus), en **Gen4 x4** ; la paire rendue est
  sur 0+1, en **Gen4 x8**. Les débits du banc et ceux de la paire **ne sont pas comparables** : toute re-mesure doit
  refaire la variante `v0` comme référence, sur la même machine et le même jour.
- **Une fenêtre prod avec la flotte dessus** : le profil prod a les tiers, le watchdog, le journal d'accès et le
  plafond de pré-remplissage. Un banc « propre » ne dit pas ce que la prod fait ; la prod ne dit pas ce qui ralentit.
  **Les deux** : une référence par variante, sous le même trafic, avec la ligne de fenêtre lue dans
  `cycle_check.py engine` (jamais « depuis le boot »).
- **Le drafter et les tiers** : toute tentative DFlash demande `VLLM_SPEC_CONFIG_MUSE15` **vide** ou rempli, et une
  annonce sur `global` avant, avec le repli Qwen4 armé. Le rollback est local (pin 404 sur le Hub) : son boot dans
  cet état **n'est pas mesuré**.
- **Le garde de bascule** : `-Disarm` avant toute fenêtre qui arrête le moteur, `-Arm` après.

## 4. Séquence proposée pour l'étude (à ouvrir au 01/01 si les 48 h tiennent)

1. Référence : profil prod actuel sur 0+1, trafic de la flotte, ligne de fenêtre relevée — **point de départ**.
2. Variante unique par essai, dans l'ordre du coût : `--block-size 32`, puis 0.36.0 + GQA-packed, puis 0.36.0 seul.
3. DFlash : d'abord **sans** les tiers (la mesure de référence : ×3,40 en flux simple), puis **avec** — l'anomalie des
   49-60 jetons/s est le point à comprendre.
4. Chaque essai : même jeu de prompts, même nombre de passes, médiane, et le **journal de la variante** conservé
   (l'échec des images sur 0.36.0 vient d'un journal non gardé).
5. Chaque résultat : un chiffre, sa fenêtre, son état d'hôte (VERT/ORANGE/ROUGE) et la décision — gardé ou rejeté, avec
   la cause quand elle est établie, et **« non établie »** quand elle ne l'est pas.

**Ce qui n'est pas décidé ici** : l'ordre exact dépend du budget de fenêtre et du trafic de la flotte ; la porte Muse
et l'arbitrage de la coordination (Plan Marshall) peuvent déplacer un essai.
