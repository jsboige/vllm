[SPEC-DRAFT] Parité Rust : Geometry-04-DD-AR (canonisation des faits, règles de déduction DD, fermeture par chaînage avant, chaîne de preuve, base de Gröbner AR)
Grain: portage-rust/Geometry -- lane myia-ai-01:vllm

Parent : #36513

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-04-DD-AR-Python.ipynb` (31 cellules, 11 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-04-DD-AR-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-04-DD-AR-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `from itertools import combinations` | préambule | même canonisation des faits (`cong`, `coll`, `perp`, `para`, `midp`) et même rendu lisible ; même test des quatre écritures symétriques |
| 5 | `def rule_midp_def(base):` | calcul | les cinq règles élémentaires, la même démonstration du témoin `perp_para` (quatre positions sur quatre) |
| 7 | `def closure(facts, rules, max_rounds=20):` | préambule | même chaînage avant jusqu'au point fixe (20 tours au plus), même chaîne de preuve |
| 10 | `hypotheses = [` | calcul | même hypothèse du fil rouge (angle droit en A, M milieu de [BC]), même fermeture, même liste triée des faits |
| 12 | `cibles = {` | calcul | mêmes trois cibles, mêmes verdicts (« DERIVE par DD » / « ABSENT de DD ») |
| 15 | `import sympy as sp` | calcul | cellule citee : le jumeau Rust ne fait pas d'algebre symbolique ; il cite la base de Gröbner des hypotheses dans la note markdown qui precede la cellule et n'imprime rien |
| 17 | `def ar_prove(cible):` | calcul | cellule citee : le jumeau Rust ne fait pas de reduction polynomiale ; il cite les deux enonces prouves dans la note markdown qui precede la cellule et n'imprime rien |
| 20 | `# Enonce faux : MA^2 = MB^2 / 16  (soit MA = MB/4)` | calcul | cellule citee : le jumeau Rust ne fait pas de reduction polynomiale ; il cite le residu et le verdict AR dans la note markdown qui precede la cellule et n'imprime rien |
| 24 | `# Exercice 1 — Elargir le corpus.` | exercice | stub compilable // TODO etudiant |
| 25 | `# Exercice 2 — Lire une preuve DD.` | exercice | stub compilable // TODO etudiant |
| 26 | `# Exercice 3 — Refuter par AR.` | exercice | stub compilable // TODO etudiant |

## Acceptation

- **Le moteur DD est réécrit en Rust** : aucun import, aucun fichier lu. Les faits sont des suites de chaînes (le nom du fait puis ses arguments), la canonisation et le rendu lisible sont réécrits, les cinq règles élémentaires le sont aussi (milieu → égalité des deux moitiés, milieu → alignement, transitivité des longueurs, deux perpendiculaires à une même droite → parallèles, remplacement d'un point par un point aligné), ainsi que la fermeture par chaînage avant (au plus 20 tours) et la remontée de la chaîne de preuve.
- **Les sorties sont celles de la source, au texte près** : `{'|AM| = |BM|'}`, `1 seul fait canonique : True`, `corpus : 5 regles elementaires`, `temoin perp_para : 4 positions sur 4`, `moteur DD pret : closure() + proof_chain()`, `fermeture atteinte en 2 tours : 4 faits`, les lignes `  [midp_coll ] B, C, M alignes` (nom de regle entre crochets, alignement de la colonne), `MA = MB  : ABSENT de DD`, `MB = MC  : DERIVE par DD`.
- **L'ordre de tri est celui de la source** : les faits sont triés comme des tuples Python (comparaison élément par élément, chaînes comparées par code point) ; l'ordre d'insertion du dictionnaire n'est jamais utilisé pour l'affichage. La sortie `{'|AM| = |BM|'}` est un ensemble : l'ordre n'y porte pas d'information, mais il ne doit pas y en avoir deux différents non plus.
- La démonstration du témoin `perp_para` doit couvrir **les quatre positions** de la droite commune (`M`, `N` en première ou en seconde position dans chaque fait) : c'est le point que la source mesure, pas une reformulation.
- Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Un écart se teste avec `.abs()`, jamais une expression contre elle-même.
- Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». Aucun identifiant Python absent du code (par exemple `canon`, `pretty`, `closure`, `proof_chain`, `base`, `rule_cong_trans`) n'est cité dans la prose ; les noms de concepts sont en français.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (« Exercice a completer ») : le stub Rust imprime le meme texte, accents et ponctuation compris ; il ne propose ni solution ni indice ajoute.
- Un stub qui ne rend rien rend `None`, jamais `0`.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, ni solveur symbolique, ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

La cause la plus fréquente de refus sur ces pages, **mesurée** sur le lot 48 le
01/01 (deux verdicts du critique lus), est qu'une cellule que cette spec déclare
silencieuse **imprime quand même**. Les règles suivantes sont **impératives**.

- **Cellule silencieuse = sortie VIDE.** Une cellule listée ci-dessous ne contient
  **aucune** instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni
  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide, à l'identique** de la
  cellule source dont elle reprend la place — zéro caractère, pas une ligne de plus.
- **La note markdown qui précède la cellule silencieuse porte les données.** Tout ce que
  la source AFFICHE dans une cellule silencieuse est cité — **en entier** — dans la note
  markdown immédiatement précédente : tous les nombres, l'empreinte, la liste complète des
  éléments, la formule. Une note qui dit « la cellule suivante affiche ces valeurs » sans
  les citer **ne vaut pas** : la citation doit être complète et lisible dans la note.
- **Interdit dans tout le carnet** (prose, code, sorties) : présenter ces données comme
  lues, recalculées ou observées ici ; toute mention d'une lecture du dépôt ou d'un
  organe tiers. Le carnet Rust **lit le dépôt** ; il **cite**.
- **Ne jamais désigner une cellule source par son numéro** dans la prose du carnet.
- **Ne jamais copy-coller une constante de la sortie Python dans une cellule de code** :
  une valeur citée va dans la note markdown ; une valeur recalculée se déduit par une
  seconde voie ou une propriété mathématique.

- **Cellules silencieuses : 15, 17 et 20.** Elles font appel à `sympy` (base de Gröbner,
  réduction polynomiale) ; le jumeau Rust **ne fait pas d'algèbre symbolique**. Leurs
  sorties doivent être **vides**, et les données qu'elles affichent (la base de Gröbner, les
  deux énoncés prouvés, le résidu et son verdict) doivent être **citées en entier** dans les
  notes markdown qui les précèdent, marquées « données citées ».

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 15 | base de Gröbner des hypotheses (`sympy.groebner`, 3 polynomes) | cellule non comparable cote Rust : le jumeau Rust ne fait pas d'algebre symbolique | non comparee : le jumeau Rust cite la base de Gröbner dans la note markdown qui precede la cellule et n imprime rien |
| 17 | verdicts de reduction des deux enonces (`PROUVE par AR (residu nul)`) | cellule non comparable cote Rust : le jumeau Rust ne fait pas de reduction polynomiale | non comparee : le jumeau Rust cite les deux enonces prouves dans la note markdown qui precede la cellule et n imprime rien |
| 20 | residu de `MA^2 - MB^2/16` et verdict AR (`RESIDU NON NUL -> enonce REJETE`) | cellule non comparable cote Rust : le jumeau Rust ne fait pas de reduction polynomiale | non comparee : le jumeau Rust cite le residu et le verdict dans la note markdown qui precede la cellule et n imprime rien |
Dépendances mesurées : itertools, sympy

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source (arbre `origin/main` = `0102d12fc562`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
