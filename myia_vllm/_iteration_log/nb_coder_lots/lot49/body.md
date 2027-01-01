[Origami Rust] Lot « Rust · vllm n°49 » — deux jumeaux Rust (noyau `rust`)

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire — Droit-03 — Maintien de la vérité par ATMS : hypothèses, justifications, environnements, retrait d'une pièce, contradiction explicite, explication d'une preuve

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Python.ipynb`

- spec en commentaire — Geometry-04 — Le moteur de preuve DD-AR : hypothèses, ajout d'un fait, recherche de but, élimination, ordre topologique, décision de provabilité

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-04-DD-AR-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-04-DD-AR-Python.ipynb`

**Ce que portent les deux specs**

- Le contrat de texte de la porte `rust-conformance` : la sortie de chaque cellule Rust est comparée à la sortie stockée de la cellule Python de même rang, caractère par caractère ; le tableau `Tolerances` de chaque spec déclare les seules cellules qui en sont exemptées, avec la grandeur comparée et la raison.
- Bibliothèque standard seule pour les deux pages (aucune crate, aucune cellule `:dep`, aucun pont Python) ; aucun appel réseau, aucun solveur externe, aucun moteur tierce.
- **Droit-03** : l'ATMS de la série ArgumentAnalysis est **réécrite en Rust** (hypothèses, nœuds « in » / « out », environnements, invalidation, cohérence, explication d'un nœud) ; le jumeau n'importe rien du dépôt et ne lit aucun fichier. Cellule 3 (localisation de l'organe natif) déclarée non comparable : le jumeau cite l'organe dans la note markdown et n'imprime rien.
- **Geometry-04** : le moteur de preuve DD-AR est **réécrit en Rust** (hypothèses, faits, ajout d'un fait, recherche de but, élimination, ordre topologique, provabilité). Les cellules 15, 17 et 20, qui font appel à `sympy` (base de Gröbner, réduction polynomiale), sont déclarées non comparables : le jumeau cite les données dans la note markdown qui les précède et n'imprime rien.
- **Règle de silence (portée par les deux specs, avant publication)** : la cause la plus fréquente de refus sur ces pages a été **mesurée** sur le lot 48 le 01/01 (GROTH-10 à 16:48:34Z, GROTH-12 à 16:44:35Z) : une cellule que la spec déclare silencieuse imprimait quand même (« lac : present », « 25 declarations lues sur disque »). Les deux specs posent donc en **impératif** : cellule silencieuse = sortie vide (aucun `println!`, `print!`, `eprintln!`, `dbg!`), données citées en entier dans la note markdown qui précède, interdiction de présenter une donnée citée comme lue ou recalculée, et interdiction de recopier une constante de la sortie Python dans une cellule de code.
- **Règle de notation scientifique** (mesurée sur le lot 47) : une valeur que la source formate en `{:.6e}` s'imprime comme Python — mantisse, la lettre `e`, le signe, l'exposant sur deux chiffres (`2.997925e+08`) ; le `{:e}` de Rust donne `2.997925e8`. Un helper unique, appelé partout.
- **D'où viennent les cibles** : census sur `origin/main` = `0102d12fc562` (1 666 pages Python) — 1 088 pages sans jumeau Rust, dont **10** sans aléa, 913 sans aucun jumeau, dont **5** strictement propres ; après le filtre « jumeau C# présent, jumeau Rust absent », le vivier Rust se réduit à **7 pages** ; le balayage de collisions (PR ouvertes) en écarte 4 (Z3-04, Z3-05, Planners-06, Planners-09 : déjà citées par l'issue #32845), et il en reste **quatre** sans collision — Droit-03, Geometry-04, PyDS-05, Geometry-04b. Ce lot prend les deux premières ; les deux autres sont réservées pour le lot suivant.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
