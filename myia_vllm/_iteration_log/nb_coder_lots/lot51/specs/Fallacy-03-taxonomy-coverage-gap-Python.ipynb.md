[SPEC-DRAFT] Parité Rust : Fallacy-03-taxonomy-coverage-gap (union des classes académiques, familles de la taxonomie, écart de couverture, profondeur des feuilles)
Grain: portage-rust/FallacyDetection -- lane myia-ai-01:vllm

Parent : #36541

## Objet



- Source Python : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Python.ipynb` (17 cellules, 7 code)
- Cible : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb`
- Cible Rust : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `import csv` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 4 | `# Exercice 1 — Distribution de profondeur` | exercice | stub compilable // TODO etudiant |
| 6 | `# --- Logic / LogicClimate (Jin et al. 2022) : 13 types ---` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 8 | `# Exercice 2 — Taxonomie Walton (Walton 1995, extrait 16 entrees)` | exercice | stub compilable // TODO etudiant |
| 10 | `# --- 3. Mesure de l'ecart ---` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 13 | `# Exercice 3 — Intersection Argumentum (noms EN) et academique` | exercice | stub compilable // TODO etudiant |
| 15 | `# --- 4. Synthese chiffree pour le cadrage ---` | calcul | mêmes entrées, mêmes calculs, sorties affichées |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/GenAI/FallacyDetection/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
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

1. **Cellule 2 — la lecture du CSV, recalculee.** Le jumeau Rust lit **le meme fichier** que la
   source, cherche parmi les memes ancres ; la premiere ligne nomme le fichier trouve dans
   l'environnement d'execution, sous la forme propre au carnet Rust. Les lignes suivantes sont
   **recalculees** : le nombre de noeuds, le nombre de feuilles, le nombre de familles, la liste
   des familles avec leur effectif (ordre decroissant d'effectif, et a effectif egal l'ordre de la
   premiere rencontre dans le fichier), le rapport feuilles/noeuds a une decimale, et le nombre de
   noeuds internes (noeuds moins feuilles).
2. **Cellule 2 — le critere de feuille, exactement celui de la source.** Un chemin est une
   feuille si aucun **autre** chemin ne commence par `chemin + "."` ; le chemin racine `"0"` est
   exclu du comptage.
3. **Cellule 2 — le lecteur CSV, en Rust standard.** Aucune crate : le lecteur est ecrit dans le
   carnet. Il traite le BOM UTF-8, les champs entre guillemets, les virgules a l'interieur d'un
   champ et les guillemets doubles (`""` vaut un seul guillemet). L'en-tete donne les colonnes
   `path` et `Famille` ; un champ `path` absent ou vide ne compte pas comme feuille ; une famille
   vide est ignoree.
4. **Cellule 6 — les deux listes sont celles de la source.** Les treize noms de la premiere liste
   et les vingt-trois noms de la seconde sont **recopies** dans le carnet Rust (ce sont des
   donnees de la source, pas des resultats) ; l'union dedupliquee et l'intersection sont
   **recalculees** par le carnet. Le carnet affiche les trois compteurs (13, 23, puis l'union et
   l'intersection) et les noms de l'intersection **sous sa forme propre** : une liste de chaines
   Rust n'est pas une liste Python, et le carnet n'imite pas la mise en page d'une liste d'un
   autre langage. L'identite « union = 13 + 23 - doublons » est verifiee dans le carnet.
5. **Cellule 10 — meme texte, memes valeurs.** Cette cellule est comparee a egalite stricte :
   meme libelle, meme mise en page (les pourcentages a une decimale, le nombre de feuilles non
   couvertes, l'ecart en nombre de fois, l'ordre de grandeur). Les valeurs (27, 894, 1408, 867,
   3.0 %, 1.9 %, 97.0 %, 33 fois) sont **recalculees** par le carnet a partir de la liste
   dedupliquee et du nombre de feuilles relu dans ce carnet, jamais recopiees.
6. **Cellule 15 — la date est celle du jour.** La ligne de date nomme le jour ou le carnet est
   execute, sous la forme ISO ; ce n'est pas une valeur recopiee. Les autres lignes sont
   recalculees : le nombre de classes, le nombre de feuilles, de noeuds et de familles, les deux
   facteurs de finesse (arrondis a l'entier le plus proche) et le nombre de feuilles hors
   academie avec son pourcentage a une decimale.
7. **Cellules 4, 8 et 13 — sortie VIDE.** Ces trois cellules sont des exercices : la source n'y
   affiche rien. Le stub Rust n'y affiche **rien non plus** (zero caractere). Les consignes et les
   indices ecrits dans la source sont conserves en commentaire de la cellule.
8. **Aucune constante recopiee.** Aucun nombre lu dans une sortie de la source ne devient un
   `assert!` : les comptes sont verifies par une seconde voie, jamais par une egalite avec une
   valeur recopiee.

- **Nombres en notation scientifique** : quand une valeur est formatee a la maniere de la source
  (`{:.3e}`), le carnet Rust l'imprime comme la source : mantisse, la lettre `e`, le signe de
  l'exposant, l'exposant sur deux chiffres (`0.000e+00`, `1.234e-05`). Le `{:e}` de Rust donne
  `0e0` : un helper unique ecrit pour ce format, appele partout.
- **Compteurs dans les notes markdown** : la porte `prose-counts` du depot refuse un nombre
  suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules`. Une note qui cite un
  compteur l'ecrit avec le nom d'abord (« nombre de noeuds : 1408 », « 4 enonces »).

## Rectifications exigées (01/01, deuxième passage — constat du critique, 21:48:06Z)

Les règles ci-dessous sont **impératives** ; elles reprennent la constatation du critique sur le carnet livré.
Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 2 — le recomptage des nœuds internes traite le `path` absent ou vide.** La source compte
   `internals = total_nodes − len(leaves)` : une ligne dont le champ `path` est **absent ou vide** n'est **pas** une
   feuille (le filtre de la source exige un `path` non vide), et elle est donc **comptée comme interne** par cette
   formule. Le carnet applique **exactement** ce critère. Son **second recomptage** (une route indépendante qui
   reclasse chaque nœud) classe de même un nœud de `path` vide ou absent parmi les **internes**, et il ne fait
   **aucun accès indexé** sur un champ absent (le cas « en-tête + une ligne au `path` vide » ne doit **paniquer** ni
   lever d'erreur) ; sur ce cas de figure, les deux routes **concordent** : `noeuds total = 1`, `feuilles = 0`,
   `internes = 1`.
2. **Cellule 2 — la feuille est définie comme dans la source.** Un nœud est une feuille si son `path` est non vide,
   différent de `0`, et si **aucun autre** `path` ne commence par `path + "."`. Le carnet applique ce critère
   littéralement ; le cas du `path` vide n'est pas traité comme une feuille, et il n'est pas traité non plus comme
   un préfixe de quoi que ce soit.

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 2 | lecture de la taxonomie Argumentum (chemin du fichier, noeuds, feuilles, familles, rapport) | cellule a contrat d'invariants cote Rust : le chemin du fichier depend de l'environnement d'execution | invariants, pas le commite : la cellule Rust lit le meme fichier, recalcule le nombre de noeuds, de feuilles et de familles, la liste des familles avec leur effectif et le rapport a une decimale, et affiche sa propre ligne de chemin ; les nombres sont des resultats du carnet |
| 4 | enonce de l'exercice (distribution de profondeur) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |
| 6 | union et intersection des deux listes de classes academiques | cellule a contrat d'invariants cote Rust : la liste de l'intersection est une forme de langage | invariants, pas le commite : la cellule Rust encode les deux listes, recalcule l'union dedupliquee et l'intersection, et affiche les compteurs et les noms de l'intersection sous sa forme propre ; l'identite union = 13 + 23 - doublons est verifiee dans le carnet |
| 8 | enonce de l'exercice (taxonomie Walton) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |
| 13 | enonce de l'exercice (intersection des noms Argumentum et academiques) | cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; les consignes et les indices ecrits dans la source sont conserves en commentaire |
| 15 | synthese chiffree et date du calcul | cellule a contrat d'invariants cote Rust : la date du calcul est celle de l'execution | invariants, pas le commite : la cellule Rust affiche la date du jour ou elle s'execute et recalcule le nombre de classes, le nombre de feuilles, de noeuds et de familles, les deux facteurs de finesse et le nombre de feuilles hors academie avec son pourcentage |

Dépendances mesurées : collections, csv, datetime, pathlib

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `e588aef8eb8d` (arbre `origin/main` = `dcbd55835b`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
