[SPEC-DRAFT] Parité Rust : Droit-03-Maintien-Verite-ATMS (ATMS : hypothèses, justifications, environnements, retrait d'une pièce, contradiction explicite, explication d'une preuve)
Grain: portage-rust/Droit -- lane myia-ai-01:vllm

Parent : #36513

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Python.ipynb` (29 cellules, 10 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Droit/Droit-03-Maintien-Verite-ATMS-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `# Imports et localisation de l'organe natif : l'ATMS de la serie ArgumentAnalysis.` | préambule | cellule citée : le jumeau Rust ne lit pas le dépôt, il cite l'organe (`_atms_core.py`, série ArgumentAnalysis) dans la note markdown qui précède la cellule et n'imprime rien |
| 5 | `PIECES = {` | calcul | même dossier fictif ART-2026-014, mêmes pièces, mêmes conclusions, même construction de l'ATMS ; les sorties imprimées sont celles de la source |
| 8 | `# Scene 1 : le retrait de la piece P1 (le bordereau signe).` | calcul | même scène : retrait de `P1`, mêmes étiquettes avant et après, même ligne de cohérence |
| 11 | `# Scene 2, etape 1 : la contradiction entre P1 et P4.` | calcul | même scène, même contradiction déclarée, mêmes étiquettes avant et après, mêmes lignes « coherent » |
| 13 | `# Scene 2, resolution A : le protocole de preuve contradictoire (P5) tranche en faveur de la livraison.` | calcul | même ajout de `P5` sur la MÊME instance, mêmes étiquettes |
| 15 | `# Scene 2, resolution B : le transporteur retire sa contestation (la piece P4 sort du dossier).` | calcul | même dossier sans `P4`, mêmes étiquettes |
| 18 | `# Scene 3 : deux lectures inconparables de la signature.` | calcul | même scène, mêmes étiquettes, même explication de la preuve (`in_nodes` / `out_nodes`) |
| 22 | `# Exercice 1 : le support commun d'une conclusion.` | exercice | stub compilable // TODO etudiant |
| 24 | `# Exercice 2 : une piece de plus, et dire ce qui tombe.` | exercice | stub compilable // TODO etudiant |
| 26 | `# Exercice 3 : le modele peut-il choisir entre deux lectures ?` | exercice | stub compilable // TODO etudiant |

## Acceptation

- **L'ATMS est réécrite en Rust** : le jumeau n'importe rien du dépôt et ne lit aucun fichier. Il implémente lui-même ce que fait l'organe `argumentation_lib/_atms_core.py` : les hypothèses, les noeuds, les justifications (nœuds « in », nœuds « out »), l'ensemble des **environnements** d'un noeud (les ensembles d'hypothèses qui le soutiennent), l'invalidation d'un environnement, la cohérence d'un environnement, l'explication d'un noeud (la justification qui le porte). Le behavior observed est celui de la source : mêmes étiquettes, mêmes ensembles, mêmes verdicts.
- **Les valeurs imprimées sont celles de la source**, au texte près : `[['P1']]`, `[['P2', 'P3']]`, `['P1', 'P2', 'P3', 'P4', 'P6']`, `[['P1'], ['P5']]`, `{'in_nodes': ['signature_authentique'], 'out_nodes': ['signature_contestee']}`. Un `record` Rust qui affiche `{ in_nodes: [...], out_nodes: [...] }` est accepté **à condition que les mêmes associations clé/valeur soient lisibles** ; une classe utilitaire qui formate des tuples Python est refusée. L'ordre des hypothèses et des environnements est celui de la source (trié).
- Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Un écart se teste avec `.abs()`, jamais une expression contre elle-même.
- Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». Aucun identifiant Python absent du code (par exemple `ATMS`, `CONTRADICTION_SYMBOL`, `add_justification`) n'est cité dans la prose ; les noms de concepts sont en français.
- Le symbole de contradiction `⊥` est celui de la source ; il peut être défini dans le jumeau (une constante), mais il n'est pas imprimé par une cellule citée.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (par exemple « Exercice 1 a completer ») : le stub Rust imprime le meme texte, accents et ponctuation compris, et la meme valeur affichée (`None`) ; il ne propose ni solution ni indice ajoute.
- Un stub qui ne rend rien rend `None`, jamais `0` ni une valeur par défaut qui se lit comme un résultat.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, ni accès au dépôt.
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
  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide** — zéro caractère, pas une ligne
  de plus — alors que la cellule source affiche des données : elles sont citées dans la note qui précède.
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

- **Cellule silencieuse : 3.** Elle localise l'organe natif `argumentation_lib/_atms_core.py`
  dans le dépôt ; le jumeau Rust **n'importe rien** de ce dépôt. Sa sortie doit être **vide**,
  et l'organe doit être **cité** dans la note markdown qui la précède (chemin du fichier et
  rôle), marqué « organe cité ».

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 3 | localisation de l'organe natif `argumentation_lib/_atms_core.py` dans le dépôt | cellule à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt | invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; l'organe (`_atms_core.py`) est cité dans la note markdown qui précède la cellule |
Dépendances mesurées : sys, pathlib, fractions (organe `_atms_core.py` de la serie ArgumentAnalysis)

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `a4c90c124741` (arbre `origin/main` = `0102d12fc562`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
