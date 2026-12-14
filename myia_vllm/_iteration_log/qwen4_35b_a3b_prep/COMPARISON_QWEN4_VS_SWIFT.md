# Qwen4-35B-A3B contre Swift-1.5-Qwen3.8-27B — capacités physiques et mentales

**Date** : 2026-12-14 · **Lane** : `myia-ai-01:vllm` · **Objet** : comparer le modèle en production
depuis le 13/12 23:05:36Z au précédent, et en tirer ce que cela implique pour le **gisement Haiku**,
**nb_audit** et **nb_coder**.

**Provenance** : **MESURE** = relevé sur ce siège, avec sa date et ses conditions ; **RAPPORTE** =
chiffre d'un tiers ou d'une carte modèle ; **CALCUL** = dérivé d'une mesure ; **ABSENT** = on ne sait pas.

> **La phrase qui compte avant les tableaux** : les deux modèles **n'ont pas été mesurés par le même
> instrument**. Le banc de capacités 34 items (`bench_qwen4_capabilities.py`) n'a tourné que sur Qwen4.
> Swift a une batterie 13 portes, un passage de prover Lean et un A/B de condensation — trois
> instruments différents, non transposables item par item. Toute case « comparaison » ci-dessous est
> donc soit une mesure appariée explicite, soit une absence.

---

## 1. Capacités physiques

### 1.1 Ce qui est comparable (relevé sur ce siège)

| Grandeur | Swift-1.5-Qwen3.8-27B | Qwen4-35B-A3B | Conditions |
|---|---|---|---|
| Architecture | dense 27B, hybride **48 GDN + 16 attention** | MoE **35B total / ~3B actifs** | cartes |
| Quantification | W4A16-AWQ, **KV NVFP4** | W4A16 HAWQ (QAT), **KV fp8** | profils |
| GPUs | TP=2 (0,1) | TP=2 (0,1) | — |
| `gpu-util` | 0,71 | **0,86** | 14/12 11:37Z |
| Contexte servi | 262 144 | 262 144 | — |
| **KV GPU (jetons)** | **793 516** (NVFP4) | **1 187 246** (0,86) · 1 270 828 (0,88) | boot |
| Concurrence à 262 K | **3,03×** | **4,53×** | CALCUL |
| VRAM à froid | 19 937 / 18 930 (fp8, 8192/48) | 22 483 / 21 694 | — |
| VRAM en charge | 22 043 / 21 270 (NVFP4 + tier, 0,71) | 23 207-23 223 / 22 406-22 418 | 09/12 vs 14/12 |
| **Débit mono** | **57,8 tok/s** (bascule) · 48,3 (fenêtre 0,70) | **55,5-74,9 tok/s** (banc 14/12) | instruments ≠ |
| **Agrégat N=16** | 412-414 (8192/48, frais-frais) · 313,9 sous charge 65 req/min | **526,9 tok/s** | instruments ≠ |
| N=32 / N=48 | 698-723 / **907,5** | ABSENT | — |
| Prefill 157 K (anti-préfixe) | 1 595-1 608 tok/s | ABSENT | sonde à rejouer |
| Tiers KV | RAM 32 GiB + fs (`-fstier`) | **aucun** (phase 1) | — |
| Boot | ~3,5 min (chaud) | ~5 min | — |
| Marge VRAM restante | ≈ 2 GiB | **≈ 1,3 GiB** | 0,86 |

**Mesure appariée même fenêtre** (`NOTES` fenêtre 5, 12-13/12) : Qwen4 **×1,63 en requête unique** et
**×1,54-1,56 à N=16** face à Swift. ⚠️ Ce ×1,63 mono **ne se réconcilie pas** avec les 57,8 tok/s de la
bascule et la parité 55,5-74,9 du banc : il manque la charge de chaque mesure pour le reproduire.
**Ne pas citer ce ratio sans sa condition** ; le chiffre défendable est **l'agrégat ×1,54-1,56 à N=16**,
et la **parité** en mono-flux.

### 1.2 Ce que le changement a réellement apporté

- **Capacité** : +49,6 % de KV pour une facture VRAM **plus élevée de 1,2-1,4 GiB** et une marge plus
  étroite (1,3 GiB contre ~2). Concrètement : **+1,5 « lane à 262 K »** (3,03 → 4,53).
- **Débit** : gain **agrégé** net à N=16 ; **parité** en mono-flux. Le modèle n'est pas plus rapide
  pour un agent seul, il absorbe mieux plusieurs agents.
- **Coût caché** : la marge VRAM est passée sous le seuil qui a précédé les deux WEDGE du 14/12
  (`shm_broadcast`, 07:57Z et 08:19Z, à 0,88). Lien pression VRAM ↔ blocage : **SUPPOSE, non établi** ;
  à 0,86 depuis 11:37Z, marge 1,3 GiB.
- **Pathologie du précédent, probablement levée** : sur le 27B dense, toute requête ≥ ~100 K jetons
  monopolisait le préfill 130-170 s et **affamait les nouvelles arrivées** (seuil watchdog relevé de
  40 à 90 s le 26/09 pour cette raison). Qwen4 a 3 B de paramètres actifs : la structure veut que ce
  soit bien moins coûteux. **Aucune mesure de prefill n'a été faite sur Qwen4** — 5 jours de prod sans
  incident de ce type n'en tiennent pas lieu.

## 2. Capacités mentales

| Capacité | Swift-1.5-27B | Qwen4-35B-A3B | Comparabilité |
|---|---|---|---|
| **Suite 34 items** (notre banc) | **jamais passée** | **33/34** | **aucune base** |
| Batterie 13 portes | 9/13 — 4 échecs **en cascade** d'un restart watchdog au prefill 235 K, pas de la qualité | non passée | instruments ≠ |
| Appel d'outils | `get_weather` Lyon OK (13 portes) | **6/6** dédié + boucle multi-tours **3/3** | Qwen4 plus fin |
| JSON structuré | ABSENT | **4/4** | — |
| Raisonnement | thinking + preserve_thinking OK | **6/6** | — |
| Python exécuté | ABSENT | **4/4** | — |
| **Rust compilé** | ABSENT | **8/8** avec et sans raisonnement | **le plus pertinent pour nb_coder** |
| Vision | **4/4** couleurs | **ABSENT** | régression possible, non vérifiée |
| Contexte long | prefill 95 K et 235 K servis | 24 K **2/2** ; 88,7 K moyens en charge réelle | — |
| Prover Lean (cible dure) | 2→2 **honnête**, 3 037 s (parité MoE 3 276 s) | ABSENT | — |
| Condensation RSM | qualité **≥ MoE** sur entrée réelle, 30,8 s | ABSENT | — |
| Consigne de forme (« exactement 5 mots ») | ABSENT | **échec** (4 produits) | seule faiblesse du banc |

**Lecture** : Qwen4 est **au moins aussi bon** que Swift sur tout ce que les deux instruments couvrent
en commun (outils, raisonnement, long contexte), et il est **mesuré** sur des axes où Swift ne l'est
pas (JSON, Python, Rust, boucle d'outils). Les deux **trous** sont : la vision de Qwen4 (jamais
testée) et la base Swift du banc 34 items (jamais produite). Aucun élément ne montre une régression de
qualité ; aucun élément ne **prouve** l'absence de régression sur la vision.

## 3. Implications par consommateur

### 3.1 Gisement Haiku (lanes claude-code routées en local)

Ce qui gouverne ce rôle, dans l'ordre mesuré : le **débit mono-flux** (un tour d'agent), le **TTFT sur
contexte long**, l'**agrégat à quelques lanes**, puis la **capacité KV** avant que la file d'admission
ne s'allonge.

| Levier | Effet du changement | Statut |
|---|---|---|
| Débit mono-flux | parité (55,5-74,9 contre 57,8) | MESURE |
| Agrégat N=16 | ×1,54-1,56 | MESURE appariée |
| Capacité KV | +49,6 % ⇒ +1,5 lane à 262 K | MESURE + CALCUL |
| Cache de préfixe | **conservé** (×5,4 de TTFT) | MESURE |
| Affamement au prefill géant | attendu **en baisse** (3 B actifs) | **SUPPOSE, non mesuré** |
| Marge VRAM | 1,3 GiB au lieu de ~2 | MESURE |

⇒ Le rôle Haiku est **mieux servi** sur la capacité et l'agrégat, **à parité** sur la latence par
agent, avec un risque VRAM plus serré. La pathologie qui coûtait des redémarrages sous Swift
(affamement sur prompt géant) est **structurellement** atténuée mais **pas mesurée**.

### 3.2 nb_audit

- **Mesuré ce jour** : `nbaudit-hourly` a passé à **12:12Z** (`LastTaskResult = 0`), soit **après** la
  fenêtre de redémarrage de 11:37Z. La chaîne est verte sur Qwen4.
- Côté modèle, ce qui compte pour un audit est la **sortie structurée et l'appel d'outils** : Qwen4
  fait 6/6 en outils et 4/4 en JSON sur le banc. Le contrat de sortie tient.
- **Limite de la mesure** : `LastTaskResult = 0` mesure la **tâche**, pas la qualité de chaque audit.
  Aucun audit n'a été rejoué sur le banc de capacités ; on ne sait pas noter les audits produits.

### 3.3 nb_coder

- **État du tapis, mesuré à 12:13Z** : scheduler vivant (dernier tick 11:45:03Z, `gate-yellow`,
  `pending 0`, `active 0`) ; feeder `PENDING-EMPTY all fed grains terminal`. ⇒ **le moteur n'est pas le
  facteur limitant aujourd'hui : le gisement l'est.** Un modèle plus capable ne fera pas tourner un
  tapis sans grains.
- Côté modèle, le signal directement utile au mandat **Rust** est **Rust compilé 8/8** sur Qwen4, avec
  et sans raisonnement. Swift n'a **pas** été testé sur cet axe : c'est un gain **non comparé**.
- La faiblesse connue de nb_coder (le plan qui décale les types, `ms#2177`) est **côté harnais**, pas
  côté modèle : elle survivra au changement de modèle.

## 4. Les trois trous, et ce qu'ils coûtent à combler

| Trou | Ce qu'il faudrait | Coût |
|---|---|---|
| **Base Swift du banc 34 items** | rejouer `bench_qwen4_capabilities.py` sur le profil de rollback Swift (`medium-swift15-27b-fstier.yml`) | fenêtre **20-30 min**, annoncée, **sur GO** |
| **Prefill Qwen4** (affamement) | sonde 157 K à mots distincts, anti-prefix-cache | ~10 min, sans redémarrage |
| **Vision Qwen4** | 4 images de contrôle, comme la porte vision de Swift | ~5 min, sans redémarrage |

Les deux derniers ne demandent **aucune fenêtre** (pas de bascule de modèle) ; le premier en demande
une, et c'est le seul chemin vers une comparaison **sur le même instrument**. Il est au registre
(`ASK-USER`), non bloquant.

## 5. Le mode « looped » dans ce cadre

L'adaptateur `Adaptive-Looped` a été évalué séparément (`LOOPED_ADAPTER_ASSESSMENT.md`). Pour ce
document, un seul point suffit : il impose **×1,8 de calcul sans sortie anticipée**, ≈ **0,56× de
capacité KV** sur le chemin vLLM, et la **désactivation du cache de préfixe**. Les trois vont contre
les quatre leviers du rôle Haiku mesurés ci-dessus. Il n'est **pas** un candidat pour ce gisement.

## 6. Conclusion en une phrase par consommateur

- **Haiku** : mieux servi en capacité et en agrégat, à parité en latence par agent — la seule inconnue
  qui compte est le prefill long, et elle se mesure en 10 minutes.
- **nb_audit** : vert sur Qwen4 depuis la bascule (12:12Z) ; le contrat outils/JSON est tenu.
- **nb_coder** : le modèle a la compétence (Rust 8/8) ; c'est le **gisement** qui manque, pas la
  capacité du moteur.