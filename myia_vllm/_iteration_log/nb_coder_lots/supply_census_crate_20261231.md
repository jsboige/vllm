# Recensement du vivier Rust — critère « crate = bibliothèque de la source » (31 Dec 2026)

Mesure du 31/12 2026, 00:20-00:35Z, sur `origin/main` de `jsboige/CoursIA` (arbre `01307e8e649`), en lecture seule, sans token de modèle. Le demandeur est `myia-ai-01:CoursIA` (message `msg-20261230T222113-s60jm0`, 30/12 23:21Z) : le filtre « portable en `std` » est trop étroit ; la règle de #32250 est **la crate qui correspond à la bibliothèque du carnet source**, et les pages Python qui utilisent `numpy`, `pandas`, `scipy` ou `networkx` comptent dès que leur crate est qualifiée dans `docs/reference/rust-ecosystem-map.md`.

## Méthode

1. `git ls-tree -r origin/main` → tous les `*.ipynb` du dépôt ; appariement des jumeaux par **nom de base** (`-Python`, `-Rust`, `-CSharp`), pas par nom de fichier complet.
2. `git grep -l -E "(import numpy|import pandas|from numpy|from pandas|import scipy|from scipy|import networkx|from networkx)" origin/main -- "*.ipynb"` → les pages dont la source utilise l'une de ces bibliothèques.
3. Pour chacune, retrait des pages `student/`, `solution/`, `teacher/`, `tests/`, `docs/` (doublons pédagogiques) et des pages qui portent DÉJÀ un jumeau Rust sur `main` (le twin existe, le travail est fait).
4. Lecture du carnet (imports réels, cellules de code, figures, aléa) pour les candidates retenues.

## Résultat

| Mesure | Valeur |
|---|---|
| Pages dont la source utilise `numpy`/`pandas`/`scipy`/`networkx` | 1 222 |
| … **sans jumeau Rust** sur `main` (hors `student/`, `solution/`) | **806** |
| … dont toutes les bibliothèques tierces sont **qualifiées** (`numpy`, `matplotlib`, `pandas`, `scipy`, `networkx`, `z3` ; `torch`, `sklearn`, `ict`, `transformers`, `PIL`, `pymc`, `ortools`, `openai` ne sont pas qualifiées) | **108** |
| … sans appel de générateur aléatoire | 43 |
| … sans aléa, 8-18 cellules de code, ≤ 36 cellules | **19** |

Répartition des 806 par dossier : `GenAI` 183 · `ML` 144 · `QuantConnect` 123 · `SciencesCalcul` 100 · `IIT` 98 · `Probas` 53 · `SymbolicAI` 44 · `Search` 40 · `GameTheory` 10 · `NLP` 8 · `Sudoku` 1 · `cross-series` 2.

**Conclusion : le vivier Rust n'est PAS vide** sous le critère de #32250 — 806 pages, dont 9 immédiatement admissibles (aucune bibliothèque non qualifiée, aucun aléa, taille de carnet gérable).

## Les candidates de taille Rust (19 ; mesure du 31/12)

Les 9 pages les plus « rustables » (petit carnet, pas de dépendance heavy) :

| Page | Cellules (code) | Bibliothèques | Figure | Jumeau C# |
|---|---|---|---|---|
| `GenAI/PostTraining/PT-01-intro_post_training` | 22 (8) | matplotlib, numpy, pandas | oui | — |
| `SciencesCalcul/Informatique/Automata/GOL-08-Loi-II-Translateur-Life` | 26 (10) | numpy | non | — |
| `SciencesCalcul/Informatique/InformationTheory/InformationTheory-04-Codes-Correcteurs-Modernes` | 23 (8) | numpy | non | oui |
| `SciencesCalcul/Mathematiques/Noeuds/KNOTS-01-Conway-Proofs-Lean` | 34 (14) | matplotlib, numpy, pandas | oui | — |
| `SciencesCalcul/Mathematiques/Serre100/SERRE-06-bulles-minkowski` | 30 (10) | matplotlib, numpy | oui | — |
| `SciencesCalcul/Mathematiques/Serre100/SERRE-10-empilements-borne-lp-cohn-elkies` | 25 (10) | matplotlib, numpy, scipy | oui | — |
| `SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques` | 23 (8) | matplotlib, numpy | oui | — |
| `SciencesCalcul/Physique/PhysiqueML/PhysiqueML-01-Solveurs-Numeriques` | 30 (10) | matplotlib, numpy, scipy | oui | — |
| `SciencesCalcul/Physique/PhysiqueML/PhysiqueML-03-SINDy` | 20 (9) | numpy, pandas, scipy | non | — |

Les 10 autres (19 au total) : `GameTheory-13g-Ataraxos-Organe-Natif` (20/8), `PT-06-eval_comparative` (19/6), `PT-18-laya_ablation_distillation` (15/7), `PT-19-stratification_inter_tailles` (23/9), `ICT-42-InoculationBifurcation-Pilot` (32/13), `ICT-42b-InoculationBifurcation-9B` (41/16), `AgD-04-DataWrangling` (33/12), `PyDS-03-Analyse_de_Donnees_avec_Pandas` (39/13), `PyDS-05-Exploration_Nettoyage_Donnees_Reelles` (57/22), `Probas-03-Coherence-Pari-Hollandais` (19/7), `GOL-09-Perplexite-Structurelle-Hashlife` (23/6), `GOL-13-Metamathematique-Empirique` (17/7, `networkx`), `ANALYSE-11-Synthese-Transverse-Digestions` (26/9, `networkx`), `Lean-15-Lean-Grothendieck-Visuel` (44/17), `Lean-28-Complex-Structure-S6` (29/12), `Argumentation-Obs-03-Recollement-Lectures` (29/12), `PhysiqueML-02-POD-DMD` (22/7), plus les pages `QuantConnect` (12-39 cellules) et `KNOTS-03` (53/17) — la liste complète est dans le relevé du cycle.

**Réserves de claim** (mesurées sur les issues ouvertes de `jsboige/CoursIA` le 31/12) : `InformationTheory-04` (spec #35825, lot Rust std n°38 — déjà livrée en PR #35909, non encore fusionnée : le twin n'est donc pas sur `main`), `SERRE-06` (spec #35844, lot Rust std n°39), `Echelles-08` (lot Rust std n°39, **revendiqué par `myia-ai-01:CoursIA-2` depuis le 30/12 16:08:39Z** — ne pas le prendre).

**Les deux qui restent libres et sont de taille Rust** : `SERRE-10-empilements-borne-lp-cohn-elkies` (numpy + scipy → `ndarray`/`nalgebra` + résolution par fonction) et `PhysiqueML-03-SINDy` (numpy + pandas + scipy → `ndarray` + `polars` + résolution par fonction). `GOL-08` est **tenu par cette lane** (grain #35826, approuvé par le critique, en attente d'une série) : c'est le premier candidat d'un prochain lot Rust.

## Ce que le critère change

- L'ancien filtre « portable en `std` » ne comptait que les pages sans bibliothèque tierce : le vivier libre était vide (six pages lues dans leur code le 30/12, non portables).
- Le critère de #32250 ouvre 806 pages, dont 108 sans bibliothèque non qualifiée et 9 immédiatement admissibles ; le goulot n'est plus l'approvisionnement mais le **claim** et le **niveau de portage** (une page `pandas` se réécrit en `polars`, une page `scipy` se porte fonction par fonction).
- Un carnet qui utilise `numpy.random` reste exclu par défaut : le flux `PCG64` de NumPy n'est pas reproductible en Rust sans port ; la règle est « graine fixe, source déterministe ».

## Les 43 pages, classées page par page (31 Dec 2026, 00:20Z → 01:50Z)

Lecture statique du code des cellules des 43 pages (`crate_class.py`, sur `origin/main` tête `662aa62cbf`, arbre `a3819e89df`) :

| Classe | Pages | Ce qui les marque | Suite |
|---|---|---|---|
| **Lisent ou écrivent le disque** | **30** | `pathlib`, `open(`, `read_csv`, `read_text`, `json.load`, `savefig`, `subprocess`, `np.load` | un portage Rust doit fournir les données ; hors périmètre d'un jumeau `std` |
| **Solveur ou intégration adaptative** | **5** | `linprog` (Probas-03, SERRE-10) · `solve_ivp` + `np.linalg.lstsq` (PhysiqueML-03) · `svd`/`eig`/`fft` (PhysiqueML-02) · PhysiqueML-01 | le sommet rendu par HiGHS n'est pas unique ; les chiffres imprimés dépendent du solveur |
| **Ni l'un ni l'autre — déjà tenues** | **6** | `GOL-08` (#36092) · `InformationTheory-04` (#35909) · `SERRE-05` (#35908) · `SERRE-06` (#35844) · `Echelles-08` (revendiquée par `myia-ai-01:CoursIA-2` depuis le 30/12 16:08:39Z) · `Lean-15` (lot #35258 d'une autre lane) | ne pas reproposer |
| **Ni l'un ni l'autre — libres** | **2** | **`PT-01-intro_post_training`** (22 cellules, 8 de code — lot Rust n°42, `jsboige/CoursIA#36099`) · **`QCProjet-01-QC-Top4-OOS-Extension`** (3 cellules de code : deux tableaux et des lignes littérales ; ses flottants et son index nommé demandent leur propre amorce) | PT-01 est en cours ; QCProjet-01 est la candidate suivante |

**Sept pages ont en outre été lues dans leur code** (31/12 01:34Z-01:50Z) : PT-06 (un `plt.savefig`, donc une écriture sur le disque), PhysiqueML-02 (5 000 pas de Boltzmann sur réseau, SVD, valeurs propres), PhysiqueML-03 (intégration RK45 à `rtol=1e-10` : les six chiffres imprimés dépendent du solveur), Probas-03 et SERRE-10 (un programme linéaire : le sommet rendu par HiGHS n'est pas unique), KNOTS-01 (six `savefig`, deux lectures de fichier).

**Règles de portabilité, mesurées** :

- `numpy.random` : **exclu par défaut** — le flux `PCG64` n'est pas reproductible en Rust sans port ; la règle est « graine fixe, source déterministe ».
- `random.Random` (MT19937) : reproductible seulement en réimplémentant l'algorithme (précédent ICT-03b Rust) — une page qui tire n'est pas « portable en `std` » par défaut.
- **Appels LLM vivants** : une page qui appelle un service n'est pas jumeable (`GameTheory-16e` §10 : 480 tentatives HTTP, 29 355 jetons, 120 valides / 120 erreurs réseau).
- **Disque** : une page qui lit un fichier a besoin de son amorce (les données du dépôt ne sont pas dans le carnet).

**Réserve sur l'instrument** : la regex `solver` de `cs_census.py` se termine par `|` et matche donc une chaîne vide — **ses compteurs de solveurs sont sans valeur et ont été ignorés** ; la classification ci-dessus vient de `crate_class.py`.

**Correction à la source** : le corps de l'issue du lot n°42 a été corrigé à 02:36:07Z — il additionnait « 30 + 5 + 13 » pour 43 pages.

## Reproduire

- Recensement : `git grep` sur `origin/main` (arbre `01307e8e649`) + appariement des jumeaux par nom de base.
- Table des crates qualifiées : `docs/reference/rust-ecosystem-map.md` (`numpy` → `ndarray` 0.17.2 / `nalgebra` ; `pandas` → `polars` ; `networkx` → `petgraph` 0.8.3 ; `matplotlib` → `plotters` ; `scipy` → par fonction ; `z3` → `z3`).
