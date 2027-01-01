# Étude des optims rejetées — porte franchie et référence mesurée (01/01)

**Suite de la demande du user** (30/12 15:00Z, verbatim) : « Si ça tient, j'aimerais après ça qu'on remette sur la table toutes les
optims rejetées juste avant la panne, en essayant de comprendre ce qui ralentit et pourquoi. »
Inventaire : [`OPTS_REJETS_20261230.md`](OPTS_REJETS_20261230.md). **Ce fichier est le point de départ mesuré de l'étude**, pas l'étude elle-même.

## 1. La porte : « ça tient » — mesurée à 15:56Z

La définition de la lane : **48 h sans erreur PCIe corrigée sur le port `00:01.1`, sans perte de GPU 1 et sans bascule**, à partir du 30/12 16:09Z.

| Critère | Mesure | Verdict |
|---|---|---|
| aucune erreur PCIe corrigée sur `00:01.1` | journal Windows `Microsoft-Windows-WHEA-Logger` : **0 événement sur 49 h** (requête depuis le 30/12 14:54Z, couvre toute la fenêtre) | tenu |
| aucune perte de GPU 1 | garde de bascule `muse_failover_guard.ps1` : 270 passes au journal, `gpu1=present` à chaque ligne | tenu |
| aucune bascule | `pair=0` à chaque passe, `armed=1 mode=prod` ; aucune bascule journalisée depuis le retour du 30/12 16:08:27Z | tenu |

**La réserve qui accompagne toujours « ça tient »** : le 30/12 à 21:37:12Z, le worker rang 1 (GPU 1) est mort sur `CUDA error: unknown error` dans le watchdog NCCL — carte présente, aucun événement WHEA, **cause non établie**. Ce refus ne fait pas échouer les trois critères ci-dessus (il n'y a ni erreur corrigée, ni perte, ni bascule), mais il interdit d'écrire « ça tient » sans cette réserve.

## 2. Référence mesurée (point 1 de la séquence proposée)

Profil prod en service (`medium-muse-glimmer-15.yml`, PP=2 + plafond de pré-remplissage, GPUs 0+1, image `vllm-openai-muse15-test:tiers-v1`, tiers KV RAM 16 GiB + fs), **trafic de la flotte dessus**. La ligne est la fenêtre de `cycle_check.py engine` (jamais « depuis le boot »), mesurée à 15:43:33Z.

| Grandeur | Valeur (fenêtre 56 min) |
|---|---|
| requêtes servies | 605 |
| premier jeton | p50 **1,9 s** · p95 **8,1 s** · p99 39,9 s |
| débit de sortie | **142 jetons/s** (860 jetons/s de prompt lus à froid) |
| hit du préfixe (tous tiers) | 93,9 % |
| intervalles sous 2 jetons/s | 3 % de 870 intervalles actifs |
| KV | 41,3 % · 9 requêtes en cours · 0 en attente · **0 préemption** |
| VRAM | GPU 0 22 150 MiB · GPU 1 20 610 MiB (sur 24 564) |
| élagueur fs | 23 min d'âge · tier 84,1 Go · 0 erreur |

**Trafic de la flotte** (journal d'accès, 419 min) : 5 124 requêtes, **toutes en 200**, 12,2/min ; chargées par les sièges `myia-po-2028` (922), `myia-ai-01` (843), `curl/8.23.0` (790), `myia-po-2027` (642), `myia-po-2023` (493), `myia-po-2026` (470). L'IP externe du site est volontairement omise (dépôt public).

**État de l'hôte au moment de la référence** : verdict mémoire **VERT depuis 15:37:05Z** (33,9 Go disponibles) ; commit 69,7 % ; D: 153 GiB libres sur 932 (16,4 %).

## 3. Ce que cette référence ne dit pas

- **Elle n'est pas comparable au banc du 29/12** : ce banc a tourné sur la carte 2 seule, en Gen4 x4 ; la paire rendue est en Gen4 x8 sur 0+1. Toute re-mesure doit refaire `v0` **comme référence, le même jour, sur la même machine**.
- **Elle ne sépare pas le moteur du trafic** : la prod a les tiers, le watchdog, le journal d'accès et le plafond de pré-remplissage. Un banc « propre » ne dit pas ce que la prod fait ; la prod ne dit pas ce qui ralentit. Les deux, sous le même trafic, avec la ligne de fenêtre.
- **Aucune cause n'est établie** pour les rejets eux-mêmes : `−13 %/−14 %` de vLLM 0.36.0 sur prompts courts, et l'anomalie DFlash **avec** les tiers (49–60 jetons/s contre 158,8 sans les tiers) restent « cause non établie ». L'étude doit les isoler, pas les supposer.

## 4. Suite (à arbitrer avec la coordination — Plan Marshall)

Ordre proposé, une variante par essai, sans toucher aux autres : `--block-size 32` (jamais mesuré) → 0.36.0 **+** GQA-packed (jamais mesurés ensemble) → 0.36.0 seul → DFlash **sans** les tiers (la référence ×3,40 en flux simple) puis **avec**.

Pour chaque essai : annonce sur `global` avant, garde de bascule `-Disarm` puis `-Arm`, repli Qwen4 local armé (son boot dans cet état n'est pas mesuré), **journal de la variante conservé** (l'échec des images sur 0.36.0 vient d'un journal non gardé), même jeu de prompts, même nombre de passes, médiane, et un chiffre par essai avec sa fenêtre et son état d'hôte — « cause établie » ou « non établie ».

**Ce qui n'est pas décidé ici** : l'ordre exact dépend du budget de fenêtre et du trafic de la flotte ; la porte Muse et l'arbitrage de la coordination peuvent déplacer un essai.
