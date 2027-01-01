[SPEC-DRAFT] Parité Rust : GOL-06-Translateur-Life (recherche exhaustive des translateurs de Life, orbite du glider, certificat d'évolution)
Grain: portage-rust/Automata -- lane myia-ai-01:vllm

Parent : #36541

## Objet



- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Python.ipynb` (23 cellules, 8 code)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Rust.ipynb`
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 2 | `import numpy as np` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 4 | `# Encodeur Life + enumeration exhaustive sur grille bornee (elagage par densite).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 7 | `GLIDER_CANON = np.array([` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 9 | `# Comparaison complete : 4 phases x 8 symetries du carre x 25 translations.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `# Verification independente (loi II : generateur != verificateur).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 17 | `def phase_du_glider(T):` | exercice | stub compilable // TODO etudiant |
| 19 | `def plus_courte_translation(T, n_max=12):` | exercice | stub compilable // TODO etudiant |
| 21 | `def cherche_translateurs(v, n, densite_min=4, densite_max=6):` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — tirages aléatoires dans la cellule 2 ; graines littérales de la source : `default_rng(20260822)` (cellule 2). Une valeur que la source tire au hasard n'est pas une donnée à recopier : la note « Aléa » de ce carnet nomme la voie attendue (générateur reproduit à l'identique, ou propriétés et invariants vérifiés), sans constante copiée d'une sortie Python.
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : jumeaux Rust déjà dans `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/` : `Automata-01-AutomatesFinis-Rust.ipynb`, `Automata-02-ExpressionsRegulieres-Rust.ipynb`, `Automata-03-AutomatesPile-Rust.ipynb`, `Automata-04-MachinesDeTuring-Rust.ipynb`, `Automata-05-TransducteursPonderes-Rust.ipynb`, `GOL-08-Loi-II-Translateur-Life-Rust.ipynb`, `GOL-10-Fractran-Rust.ipynb`, `GOL-11-Vie-dans-la-vie-Rust.ipynb` ; le jumeau en suit les conventions (en-tête, culture, formateurs, navigation).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

Les regles ci-dessous sont **imperatives**.

1. **La source ne tire pas au hasard.** La source cree un generateur dans sa premiere cellule et
   en affiche l'etat ; **aucun calcul de la page ne s'en sert** (la recherche est exhaustive). Le
   carnet Rust n'affiche donc pas d'etat de generateur : sa premiere cellule affiche sa **ligne
   d'environnement** (Rust, bibliotheque standard seule). La note « Alea » du carnet dit que le
   tirage de la source n'entre dans aucun resultat.
2. **Cellule 4 — l'enumeration, dans le meme ordre.** Le carnet Rust enumere les memes
   configurations : un masque de 25 bits, le bit k valant la case (k divise par la hauteur, k
   modulo la hauteur), dans l'ordre croissant des masques ; il ne garde que les grilles dont le
   nombre de cellules vivantes est entre 4 et 6 inclus, et teste le translateur dans le meme
   ordre. Les deux compteurs (configurations testees, translateurs trouves) sont **recalcules**,
   jamais recopies. Les grilles sont affichees **sous la forme du carnet** (une grille n'est pas
   un tableau `numpy`) ; la forme « test #N » est conservee.
3. **Cellule 7 — la comparaison au glider.** Le glider canonique est la grille de cinq cellules
   vivantes donnee par la source ; le carnet Rust compare chaque translateur avec les vingt-cinq
   translations toriques du glider et enonce qu'aucun ne coincide (les densites sont 5 et 5) ; le
   certificat conserve le premier translateur trouve. Les grilles sont affichees sous la forme du
   carnet.
4. **Cellule 9 — les classes canoniques.** Le carnet Rust regroupe les translateurs par cle
   canonique (la plus petite des vingt-cinq translations toriques, lue comme suite de bits) et
   affiche le nombre de classes et l'effectif de chacune (25, 25, 25, 25 et 5), puis, pour la
   classe qui n'est pas dans l'orbite du glider, son representant et son comportement sur huit
   pas (cinq cellules vivantes, grille inchangee, toujours hors orbite). L'orbite du glider est
   reconstruite par le carnet (quatre phases, huit symetries du carre, vingt-cinq translations).
5. **Cellule 12 — la verification independante.** Le carnet Rust ecrit une **seconde**
   implementation du pas de Life, distincte de la premiere, et verifie que l'evolution sur huit
   periodes du translateur est egale a sa translation par (2, -2) : la ligne de certificat est
   affichee avec le meme libelle. L'encodage « pret pour Lean » (liste de listes de bits) est
   affiche **sous la forme du carnet**, avec la forme de theoreme ecrite en Lean.
6. **Cellules 17, 19 et 21 — meme ligne.** Ces trois cellules sont des exercices : le stub Rust
   affiche exactement `Exercice 1 a completer`, `Exercice 2 a completer` et `Exercice 3 a completer`
   (meme texte, meme ponctuation), et rien d'autre. Les consignes et les indices ecrits dans la
   source sont conserves en commentaire ; le stub ne propose ni solution ni indice ajoute.
7. **Aucune constante recopiee.** Aucun nombre lu dans une sortie de la source ne devient un
   `assert!` : les compteurs sont des resultats du carnet, et les proprietes (le translateur
   traduit bien la grille) sont verifiees par le calcul lui-meme.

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
| 2 | ligne d'environnement (version de la bibliotheque, etat du generateur de la source) | cellule a contrat d'invariants cote Rust : l'etat du generateur de la source n'entre dans aucun resultat | invariants, pas le commite : la cellule Rust affiche sa propre ligne d'environnement (Rust, bibliotheque standard seule) ; aucun numero de version ni etat de generateur n'est repris |
| 4 | recherche exhaustive des translateurs (compteurs et grilles affichees) | cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source | invariants, pas le commite : la cellule Rust enumere les memes configurations dans le meme ordre, en gardant les memes densites, et affiche le nombre de configurations testees, le nombre de translateurs trouves et les dix premiers sous sa propre forme ; les deux compteurs sont des resultats du carnet |
| 7 | comparaison des translateurs trouves avec le glider canonique | cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source | invariants, pas le commite : la cellule Rust compare chaque translateur aux vingt-cinq translations toriques du glider, enonce qu'aucun ne coincide, et garde le premier translateur trouve comme certificat ; les grilles sont affichees sous sa propre forme |
| 9 | regroupement en classes canoniques et orbite du glider | cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source | invariants, pas le commite : la cellule Rust regroupe les translateurs par cle canonique, affiche le nombre de classes et l'effectif de chacune (25, 25, 25, 25 et 5), dit lesquelles sont dans l'orbite du glider, et montre que le representant de la derniere est stable sur huit pas ; les grilles sont affichees sous sa propre forme |
| 12 | verification independante et encodage pret pour Lean | cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source | invariants, pas le commite : la cellule Rust verifie par une seconde implementation que l'evolution sur huit periodes du translateur egale sa translation par (2, -2), affiche la ligne de certificat et l'encodage pret pour Lean sous sa propre forme |

Dépendances mesurées : itertools, json, numpy

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `7cfcbcfd9f13` (arbre `origin/main` = `dcbd55835b`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
