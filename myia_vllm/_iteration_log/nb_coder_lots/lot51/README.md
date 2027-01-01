# Lot Rust n°51 — `jsboige/CoursIA#36541`

**Cinq jumeaux Rust** (noyau `rust`, evcxr, bibliothèque standard seule), issue ouverte le 01/01/2027
20:49:07Z, specs publiées à 20:50-20:51Z, réservation posée à 20:54:30Z, cinq lignes de file déposées à
20:54:10Z.

| cible | source Python | spec (commentaire) |
|---|---|---|
| `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb` | `GenAI/FallacyDetection/` | 8290693146 |
| `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb` | `GenAI/FallacyDetection/` | 8290693671 |
| `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Rust.ipynb` | `SciencesCalcul/Mathematiques/Geometry/` | 8290694221 |
| `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Rust.ipynb` | `SciencesCalcul/Mathematiques/Geometry/` | 8290694851 |
| `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Rust.ipynb` | `SciencesCalcul/Informatique/Automata/` | 8290703785 |

Réservation : commentaire `[CLAIMED]` **8290707396** (20:54:30Z) ; corps de l'issue [`body.md`](body.md) ;
texte de la réservation [`claim.md`](claim.md) ; specs dans [`specs/`](specs/) ; outils dans
[`outils/`](outils/) (`patch_specs51.py`, `verify_specs51.py`, `feed_lot51.py`, `specs51.json`).

## 1. D'où viennent les cinq cibles — le vivier Rust (jumeau C# présent) est à sec

Census mesuré sur `origin/main` = `dcbd55835b64` (1 089 pages Python sans jumeau Rust,
`nb_coder_preflight_run.py`) :

| étape | compte |
|---|---|
| pages Python sans jumeau Rust (univers du census) | 1 089 |
| … dont avec jumeau C# présent (**vivier Rust**) | **180** |
| … dont sans aucun jumeau (vivier élargi) | 909 |
| cibles libres après **quatre balayages de collisions** (~240 appels REST chacun) | **7** |
| prises par ce lot | 5 |
| réservées pour le lot suivant | 2 (`Geometry-03b-Ritt-Decomposition`, `KNOTS-04-Geometrie-Hyperbolique`) |

**Rejetées sur des motifs mesurés, pas de goût** : `Jauge-02` et `Mathematiques-02-Ramanujan`
(reproduction de formes exactes `sympy`/`mpmath`, valeurs porteuses d'artefacts d'arrondi) ; les pages
sœurs de `GOL-06` (mêmes fichiers, même série).

**Le vivier élargi (909 pages sans aucun jumeau) ne donne pas de lot** : sur les pages simples qu'il
contient, la cellule impure est soit un import de modules du dépôt (`Compression-05d` charge
`recette_structure.py` et `recherche_programme.py` — le portage Rust réécrirait le modèle), soit un
`subprocess` vers Lean (`VERIF-09` : `import Mathlib…` exécuté), soit une crate tierce (`KNOTS-04` :
`snappy`, `mpmath`). Un jumeau Rust de ces pages serait une réécriture, pas un portage.

## 2. Ce que portent les specs

Chaque spec suit le modèle de [`lot50/specs/Geometry-03.md`](../lot50/specs/Geometry-03.md) : une ligne
**« Cible : `…` »** reconnue par le pilote, un bloc **« Rectifications exigées »** par cellule, et un
tableau **« Tolerances »** dont chaque ligne déclarée est de la famille `invariants`
(« invariants, pas le commité »). Contrôle : `verify_specs51.py` rejoue la contrôle générique, le
classement `spec_row_kind` et la cible ; **aucun refus, chaque ligne tombe dans sa famille** (5/5).

Contrats par cible (cellules citées = index source, à partir de 0) :

| cible | cellules | contrat |
|---|---|---|
| Fallacy-01 | 5, 7, 10, 14 | cellules 2 et 12 **strictes** (format exact `[{cat:8s}] {t:28s} :: ` et coupe à 60 caractères) ; exercices muets |
| Fallacy-03 | 2, 4, 6, 8, 13, 15 | cellule 10 **stricte** ; cellule 15 `invariants` (date d'exécution) ; cellule 6 `invariants` (représentation de liste Python) |
| Lean-38 | 6, 9, 12, 15 | cellule 3 **stricte** (helper de notation scientifique, `0.000e+00`) ; cellules 12 et 15 muettes, avec citation complète du lac Lean ; cellules 20, 22, 24 **strictes** (doivent imprimer `None`) |
| Geometry-05 | 3, 6, 9, 12, 15, 17, 20 | cellule 3 muette + citation ; cellules 6, 9, 12, 15, 17, 20 `invariants` (formes `sympy` non reproduites) ; exercices **stricts** (`Exercice a completer`) |
| GOL-06 | 2, 4, 7, 9, 12 | `invariants` (représentations `numpy` remplacées par les formes propres ; recomptes 242 880 / 105 / 5 classes 25-25-25-25-5) ; exercices **stricts** |

Note mesurée sur GOL-06 : la sortie de la cellule 9 de la source contient la chaîne « 5 cellules » — le
compte s'écrit **nom d'abord** (« nombre de nœuds : 1408 »), sinon la porte `prose-counts` refuse le
markdown.

## 3. Ce qui a été nourri

Cinq lignes déposées dans le point d'entrée unique `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` à
20:54:10Z ; `queue_line_check.py` → **5/5 ligne(s) passent, 0 refus**. À 20:59Z, le tapis portait
7 grains en vol (RAG-04b, Infer-07b, Fallacy-01, Fallacy-03 et trois autres), porte **verte**, hôte
**VERT** (35,5 Go disponibles).

## 4. Ce qui n'est pas mesuré

- La **convergence** des cinq grains : ils tournaient encore à la fin du cycle.
- Les **formes des nombres** : le jumeau Rust n'imprime pas les formes Python (représentations de
  listes, de dictionnaires, notations scientifiques) — chaque écart est déclaré, pas masqué.
- Les **exercices** deviennent des stubs compilables sans solution : c'est la spec qui l'exige.
