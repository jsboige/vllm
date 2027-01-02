# Reprise du tapis nb_coder — 2 janvier 2027 (cycle 16)

Le tapis tournait avec **un seul grain en vol et une file vide** (`LOOK supply` du `cycle_check`). Le
questionnement du cycle : les **122 grains en état `failed`** restés dans la file sont-ils récupérables,
et lequel d'entre eux mérite un travail de fond ?

Toutes les mesures ci-dessous sont **hors ligne** (relecture de la file, des traces et des carnets déjà
construits) ou **en local** (noyau Rust neuf) ; rien n'a été rejoué par le harnais pendant cette lecture.

---

## 1. Census des 122 grains en échec

Tous sont **encore dans `queue.jsonl`** (la file n'efface pas les lignes). La cause est lue dans le
`driver.log` du grain (`verdict`) et dans son `verify-<issue>.json` (constats du critique).

| cause | nb | détail | récupérable par cette lane |
|---|---|---|---|
| `verify-reject` | 21 | 11 Rust / 10 C# | oui : les constats du critique doivent être portés par la spec, puis le grain est remis en file |
| `pr-integration-red:twin-parity-changed` | 21 | 15 Rust / 6 C# | oui : le jumeau est **construit et approuvé** ; il manque la fiche de paire et l'attestation de parité (route « PR de série ») |
| `gates-failed:*` | 18 | dont 2 `rust-conformance` et 1 `rust-figures` | selon : une spec sans ligne de `## Tolerances` impose l'égalité stricte de toutes les cellules |
| `refused-claim-held-by-another-lane` | 11 | le grain est revendiqué par une autre lane | non |
| `refused-claim-check-not-scoped` | 8 | la porte de revendication refuse la portée | non |
| `built-execution-failed` | 4 | le carnet construit ne s'exécute pas | à relire un par un |
| `refused-target-unresolved` | 4 | la cible n'est pas sur `origin/main` (échec à l'étape 0, 31 s) | non |
| `pr-revision-read-failed` | 3 | relecture de PR en échec | à relire |
| autres (unitaires) | ~30 | | |

**Le frein dominant n'est pas le moteur** : c'est la **spec**. Les grains échoués lors de la fournée du
29/12 l'ont été parce que les specs de ces lots ne portaient aucune ligne de `## Tolerances` : la porte de
conformité compare alors **chaque cellule, au caractère près**. C'est aussi ce que montre la trace :
`spec: {"mode": "skip"}` — la spec était lue en mode « skip », donc la conformité n'était pas mesurée
contre elle.

## 2. Relecture hors ligne des portes, grain par grain (82 grains Rust)

Les carnets **déjà construits** ont été rejoués contre leur **dernière spec publiée** avec
`myia_vllm/scripts/testing/built_gates_replay.py` (conformité Rust, comptes de prose, ancres de prose) :

| verdict | nb | lecture |
|---|---|---|
| **vert** (`rc=0`) | 11 | le carnet construit passe les trois portes sous sa spec actuelle : une simple re-offre suffit |
| divergence (`rc=1`) | 11 | la spec doit gagner des lignes de tolérance (ou des ancres) avant la re-offre |
| non rejouable (`rc=2`) | 2 | carnet illisible dans le répertoire de run |
| sans carnet construit rejouable | 58 | runDirs anciens : la trace ne porte plus le carnet |

Les 11 verts : `MIMO-04`, `Lean-15`, `Infer-07b` (autre lot), `Percolation-05`, `RL-07`, `RL-04b`,
`Compression-08`, `Sequences-02`, `ICT-46`, `LANGLANDS-03`, `RAG-04`.

**Les 5 `verify-reject` ne sont pas re-offerts en l'état** : leurs constats portent sur le fond
(géométrie des figures, `argmax` qui doit retenir le **premier** indice comme NumPy, ordre du tirage de
l'adversaire, exercices restés en Python, sortie SVG surnuméraire). Un renvoi à l'aveugle les
reproduirait : la spec doit d'abord porter ces constats.

## 3. Ré-offres déposées (2 lignes, 02/01 01:02:40Z)

`D:/vllm/.tmp/nbcoder/feeder/pending.jsonl`, point d'entrée unique du feeder :

| grain | retry vivant → offert | pourquoi c'est correct |
|---|---|---|
| `RAG-04-Tokenisation-From-Scratch-Rust` (#36458) | 3 → 4 | sa spec a été **republiée** (8291542095) après qu'un bloc eut été inséré au milieu d'une phrase ; le carnet construit **passe les trois portes** sous cette spec (`rc=0`) : la cause est corrigée |
| `Percolation-05-Dimension-Fractale-Effondrement-Rust` (#35241) | 0 → 1 | sa spec a été **amendée le 30/12** (8204801561) après l'échec du 29/12 21:20Z, et le grain n'avait jamais été re-offert depuis |

Garde vérifiée avant le dépôt : aucun `retry` sur un grain qui n'est pas `failed` (un `retry` posé sur un
grain vivant est **absorbé** par le scheduler) ; `source_nb` et `meta_from` présents sur `origin/main`
(sinon `refused-target-unresolved` à l'étape 0, 31 s) ; aucune PR ouverte ne livre déjà la cible
(contrôle REST) ; les deux lignes passent `load_queue` (scheduler) et `line_defect` (feeder).

**RAG-04 a repris à 01:03:47Z** (état : `running`), preuve que le feeder a pris les lignes.

## 4. Réparation opérateur d'un grain : `Infer-07b` (issue 36458)

Le grain était bloqué sur deux cellules : la cellule markdown 24 annonçait une démonstration externe et la
cellule 25 ne comparait pas vraiment la formule fermée au résultat itératif.

Recette employée (et réemployable) :

1. **charge opérateur** = `{"cells": [{"idx", "cell_type", "source"}], "note"}` écrite dans le répertoire de
   run du grain (`operator-cells-issue-<n>-r1.json`), **jamais** dans le dépôt ;
2. **vérification locale** : carnet entier rejoué dans un **noyau Rust neuf** (`evcxr`), comparaison des
   sorties avec le carnet construit (12/12 cellules de code identiques, 0 erreur) ; **test de mutation** : la
   décision « nul » rendue morte fait **échouer** l'assertion réparée (`left: 29.2052, right: 25.0`) ;
   **sonde de parité** Rust ↔ source Python : 14 corps identiques sur 15, le 15ᵉ étant le comportement
   documenté du jumeau ;
3. **remise en file** : la ligne du grain est **remplacée en place** dans `queue.jsonl` (`revise_from` +
   `operator_cells` + `revise_rounds: 0` + `max_stage: 5` + `hold_pr: true` + `retry` N+1), puis validée par
   `load_queue` (457 grains, 0 doublon) ;
4. **résultat mesuré** : le grain est passé **`done`, verdict `branch-held`** à 01:16:59Z — le carnet réparé
   a franchi les portes **et** le critique l'a approuvé. Il entre dans le vivier des « jumeaux approuvés en
   attente de PR de série ».

**Piège mesuré** : dans `evcxr`, un `assert!` en échec passe par **stderr**, pas par une sortie `error` : un
comparateur qui ne lit que les sorties conclut « 0 erreur ».

## 5. Ce qui reste (vivier et file)

- **Le vivier de cibles Rust neuves est presque sec** : 107 candidats sans collision, dont la quasi-totalité
  dépend d'une bibliothèque tierce (`sklearn`, `torch`, `ortools`, `nltk`, `mpmath`, `sympy`) ; les cibles
  « std-only » qui restent portent une réserve (aléatoire, figure, poids de calcul).
- **La réserve est ailleurs** : 122 grains en échec, dont **21 jumeaux approuvés** qui n'attendent qu'une
  fiche de paire et une attestation de parité (route « PR de série », sans temps de tapis).
- **Frein mesuré ce cycle** : le verdict mémoire de l'hôte est **ORANGE** depuis 01:12:06Z (27 Go
  disponibles à 01:17:06Z) — sous ORANGE, 4 grains au plus, un départ par 300 s, et aucun nouveau grain
  tant qu'il reste moins de 22 Go. `host-memory-orange` apparaît 27 fois dans les 400 derniers ticks du
  scheduler : la file vide n'est pas qu'un problème d'approvisionnement.

## 6. Le cas `GameTheory-04l` (double portage C#) — l'outil qui manque

`main` porte `GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp.ipynb` (fusionné le 28/12 par #35154 et
#35215), alors que la sélection du lot cherchait un jumeau de **nom exact** et proposait donc le portage
`…-Complexite-PPAD-CSharp.ipynb` : deux carnets C# pour le même 04l.

Sur `origin/main` : 857 carnets `*-CSharp.ipynb`, dont **18 `*-From-Scratch-CSharp.ipynb`** et 4
`*-from-scratch-CSharp.ipynb` — 22 occurrences hors nom exact.

Outil versionné ajouté : `myia_vllm/scripts/testing/twin_siblings.py` — pour un nom de base, il liste les
jumeaux déjà présents (variantes de suffixe comprises) et **sort en erreur si un jumeau C# existe déjà** ;
tests dans `myia_vllm/tests/test_twin_siblings.py`.
