[SPEC-DRAFT] Parité Rust : Fallacy-01-taxonomy-intro (six exemples étiquetés, lecture de la taxonomie Argumentum, comptage des feuilles, table comparative)
Grain: portage-rust/FallacyDetection -- lane myia-ai-01:vllm

Parent : #36541

## Objet



- Source Python : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Python.ipynb` (17 cellules, 6 code)
- Cible : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb`
- Cible Rust : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `# Six exemples courts, avec l'etiquette attendue (formel vs informel + type).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 5 | `# Exercice 1 — Etiqueter les six exemples` | exercice | stub compilable // TODO etudiant |
| 7 | `import csv` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 10 | `# Exercice 2 — Fonction compte_feuilles(chemins)` | exercice | stub compilable // TODO etudiant |
| 12 | `# Table comparative chiffree (constantes du markdown ci-dessus ; cf. 02/03 pour les mesures).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 14 | `# Exercice 3 — Choix du corpus pilote (Phase 3 fine-tuning)` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/GenAI/FallacyDetection/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

Les regles ci-dessous sont **imperatives** ; elles priment sur la clause generale sur les
exercices, car cette page n'affiche **aucune** ligne d'exercice.

1. **Cellule 2 — six lignes, layout exact.** Le carnet Rust affiche les six exemples dans
   l'ordre de la source, avec le meme remplissage : `E1 [formel  ] affirmation du consequent    :: <texte>`
   (categorie alignee a gauche sur 8 caracteres, type aligne a gauche sur 28 caracteres, deux
   espaces, `::`, une espace, puis le texte **tronque a 60 caracteres** — une coupure au
   caractere, pas au mot). La troncature se fait sur les caracteres, jamais sur les octets.
2. **Cellules 5, 10 et 14 — sortie VIDE.** Ces trois cellules sont des exercices : la source
   n'y affiche rien. Le stub Rust n'y affiche **rien non plus** (zero caractere) : ni « Exercice
   a completer », ni valeur, ni message. Les consignes et les indices ecrits dans la source sont
   conserves en commentaire de la cellule, et le reste de l'ecran laisse la cellule muette.
3. **Cellule 7 — la lecture du CSV.** Le jumeau Rust lit **le meme fichier** que la source, cherche
   parmi les memes ancres (racine du depot, dossier de la serie) ; la premiere ligne nomme le
   fichier trouve dans l'environnement d'execution, sous la forme propre au carnet Rust. Les
   lignes suivantes sont **recalculees**, jamais recopiées : le nombre de noeuds, le nombre de
   feuilles, et les cinq familles les plus nombreuses avec leur effectif.
4. **Cellule 7 — le critere de feuille, exactement celui de la source.** Un chemin est une
   feuille si aucun **autre** chemin ne commence par `chemin + "."` ; le chemin racine `"0"` est
   exclu du comptage. L'ordre des familles a effectif egal est celui de la **premiere rencontre**
   dans le fichier (le tri sur les effectifs est stable) : a effectif egal, la famille vue
   d'abord dans le fichier passe devant.
5. **Cellule 7 — le lecteur CSV, en Rust standard.** Aucune crate : le lecteur est ecrit dans le
   carnet. Il traite le BOM UTF-8 en tete de fichier, les champs entre guillemets, les virgules
   a l'interieur d'un champ, les guillemets doubles (`""` vaut un seul guillemet), et les fins de
   ligne. L'en-tete donne les colonnes `path` et `Famille` ; un champ `path` absent ou vide ne
   compte pas comme feuille. Un nom de famille qui ne se trouve que sur une feuille entre au
   compteur ; une famille vide est ignoree.
6. **Cellule 12 — la table, recalculee.** Les trois nombres fixes de la table (13, 23 et 5) sont
   ceux de la source ; le quatrieme est **le nombre de feuilles relu dans ce carnet**, jamais un
   nombre recopie. L'arrondi du rapport est celui de la source (entier le plus proche) : 1, 2, 0
   et 69 pour les quatre lignes, dans cet ordre.
7. **Aucune constante recopiee.** Aucun nombre lu dans une sortie de la source ne devient un
   `assert!` : les comptes sont verifies par une seconde voie (par exemple le nombre de
   feuilles recalcule par un parcours different de l'arbre des chemins), jamais par une
   egalite avec une valeur recopiee.

- **Nombres en notation scientifique** : quand une valeur est formatee a la maniere de la source
  (`{:.3e}`), le carnet Rust l'imprime comme la source : mantisse, la lettre `e`, le signe de
  l'exposant, l'exposant sur deux chiffres (`0.000e+00`, `1.234e-05`). Le `{:e}` de Rust donne
  `0e0` : un helper unique ecrit pour ce format, appele partout.
- **Compteurs dans les notes markdown** : la porte `prose-counts` du depot refuse un nombre
  suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules`. Une note qui cite un
  compteur l'ecrit avec le nom d'abord (« nombre de noeuds : 1408 », « 4 enonces »).

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 5 | enonce de l'exercice (etiquetage des six exemples) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |
| 7 | lecture de la taxonomie Argumentum (chemin du fichier, noeuds, feuilles, familles) | cellule a contrat d'invariants cote Rust : le chemin du fichier depend de l'environnement d'execution | invariants, pas le commite : la cellule Rust lit le meme fichier, recalcule le nombre de noeuds, le nombre de feuilles et les cinq familles les plus nombreuses (effectif et ordre de la premiere rencontre), et affiche sa propre ligne de chemin ; les nombres sont des resultats du carnet |
| 10 | enonce de l'exercice (fonction compte_feuilles) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |
| 14 | enonce de l'exercice (choix du corpus pilote) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |

Dépendances mesurées : collections, csv, pathlib

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `b96280aaf83e` (arbre `origin/main` = `dcbd55835b`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
