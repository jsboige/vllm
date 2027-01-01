[Origami Rust] Lot « Rust · vllm n°51 » — cinq jumeaux Rust (noyau `rust`)

**Cibles** (une spec par carnet, en commentaire `[SPEC-DRAFT]` de cette issue ; une ligne de file par carnet) :

- spec en commentaire — Fallacy-01 — taxonomie des sophismes : six exemples étiquetés, lecture du CSV Argumentum, comptage des feuilles, table comparative

  Cible : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Python.ipynb`

- spec en commentaire — Fallacy-03 — écart de couverture entre la taxonomie Argumentum et les classes académiques (Logic-13, MAFALDA-L2), distribution des familles, profondeur des feuilles

  Cible : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Python.ipynb`

- spec en commentaire — Lean-38 — capstone géométrie : distances du milieu de l'hypoténuse (numérique puis symbolique), non-droiture, enoncés du lac Lean

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Python.ipynb`

- spec en commentaire — Geometry-05 — le pont formel : base de Gröbner et certificat de l'égalité des distances, énoncé faux et contre-exemple

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Python.ipynb`

- spec en commentaire — GOL-06 — translateur de Life : recherche exhaustive des translateurs sur grille 5×5, orbite du glider, certificat d'évolution

  Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Rust.ipynb`
  Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Python.ipynb`

**Ce que portent les cinq specs**

- Le contrat de texte de la porte `rust-conformance` : la sortie de chaque cellule Rust est comparée à la sortie stockée de la cellule Python de même rang, caractère par caractère ; le tableau `Tolerances` de chaque spec déclare les seules cellules qui en sont exemptées, avec la grandeur comparée et la raison.
- Bibliothèque standard seule pour les cinq pages (aucune crate, aucune cellule `:dep`, aucun pont Python) ; aucun appel réseau, aucun solveur externe, aucun moteur tierce.
- **Fallacy-01 et Fallacy-03** : le CSV de taxonomie du dépôt est lu par le jumeau Rust (comme par la source et par le jumeau C#) ; le lecteur CSV est écrit en Rust standard, sans crate, et gère le BOM UTF-8, les champs entre guillemets, les virgules et les guillemets doublés ; le critère de feuille (« aucun autre `path` ne commence par `P.` ») et l'ordre des égalités (tri stable, ordre de première rencontre) sont ceux de la source. La ligne qui nomme le chemin du CSV et la ligne de date de Fallacy-03 dépendent de l'environnement d'exécution : elles sont déclarées en contrat d'invariants.
- **Lean-38** : les deux cellules qui lisent le lac Lean (emplacement du fichier, énoncés, preuve) sont déclarées en contrat d'invariants ; le jumeau cite les énoncés dans la note markdown qui les précède et n'imprime rien de ce qu'il n'a pas lu. Les distances et les formes symboliques sont recalculées par le jumeau.
- **Geometry-05** : les cellules de base de Gröbner, de certificat, d'énoncé faux et de cisaillement sont déclarées en contrat d'invariants (formes algébriques, factorisations et ordres d'affichage de la source ne sont pas des sorties à recopier) ; le jumeau implémente en Rust standard l'algèbre polynomial multivariate sur les rationnels, l'algorithme de Buchberger et la division. La cellule qui lit le lac Lean est déclarée en contrat d'invariants également.
- **GOL-06** : l'énumération exhaustive, le décompte des configurations testées, le nombre de translateurs et le regroupement en classes sont recalculés par le jumeau, dans le même ordre d'énumération que la source ; les tableaux de cellules sont imprimés dans la forme du langage (le tableau `numpy` de la source n'est pas une sortie à recopier).
- **Règle de silence (portée par les cinq specs)** : une cellule déclarée en contrat d'invariants garde la sortie qu'elle a à avoir, et une cellule que la spec déclare silencieuse n'imprime **rien** (zéro caractère) ; les données qu'elle affiche sont citées en entier dans la note markdown qui la précède.
- **Règle de notation scientifique** (mesurée sur le lot 47) : une valeur que la source formate en `{:.3e}` s'imprime comme Python — mantisse, la lettre `e`, le signe, l'exposant sur deux chiffres (`0.000e+00`) ; le `{:e}` de Rust donne `0e0`. Un helper unique, appelé partout.
- **D'où viennent les cibles** : census sur `origin/main` = `dcbd55835b64` (1 089 pages Python) ; le vivier « jumeau C# présent, jumeau Rust absent » compte **180** pages, dont six sans aucune racine tierce. Trois balayages de collisions (PR ouvertes et issues de lot) écartent les cibles déjà citées ; les cinq retenues sont libres de collision au moment de la publication.
- **Pas de figure, pas d'aléa** (mesuré) : aucune de ces cinq sources ne trace de figure ; les tirages aléatoires éventuels sont déclarés et traités par la voie décrite par la spec.

**Déroulé** : le tapis nb_coder construit et vérifie chaque carnet depuis cette issue de lot, puis les jumeaux approuvés sont livrés en une PR par série (`hold_pr` : le harnais pousse la branche, la lane ouvre la PR), qui écrit `Refs #<lot>`. La réservation est posée une fois, sur cette issue, et nomme chaque cible ; `[DELIVERED]` à l'atterrissage de la PR.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
