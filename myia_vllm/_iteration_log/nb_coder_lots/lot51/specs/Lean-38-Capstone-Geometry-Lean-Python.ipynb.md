[SPEC-DRAFT] Parité Rust : Lean-38-Capstone-Geometry-Lean (distances du milieu de l'hypoténuse, calcul numérique et symbolique, non-droiture, enoncés du lac)
Grain: portage-rust/Geometry -- lane myia-ai-01:vllm

Parent : #36541

## Objet



- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Python.ipynb` (27 cellules, 8 code)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Rust.ipynb`
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `# Marche 1 : un triangle, trois distances, une egalite constatee.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 6 | `# Marche 2 : les memes distances, en symbolique.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 9 | `# Marche 3 : le meme calcul sur un triangle NON rectangle en A -- le calcul sait dire non.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `# Marche 4 : lire les enonces du lake companion (le fichier reel).` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `# Marche 5 : la preuve du premier lemme, et l'audit des axiomes interdits.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 20 | `# Exercice 1 : ecart maximal sur n triangles rectangles aleatoires (graine fixee).` | exercice | stub compilable // TODO etudiant |
| 22 | `# Exercice 2 : condition d'annulation sur un triangle general A=(0,0), B=(b,0), C=(p,q).` | exercice | stub compilable // TODO etudiant |
| 24 | `# Exercice 3 : audit de tous les modules du lake.` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Sans équivalent std (mesuré) : sympy (cellule 6). Le jumeau en fait une réimplémentation fidèle de ce que la source calcule, jamais une substitution par une autre méthode ; la formule réimplémentée est écrite dans le carnet.
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

Les regles ci-dessous sont **imperatives**.

1. **Cellule 3 — meme texte, memes valeurs.** Cette cellule est comparee a egalite stricte :
   les cinq lignes, le meme libelle, la meme mise en page (douze decimales pour les distances,
   six decimales pour l'hypotenuse et sa moitie, l'ecart max en notation scientifique). Les
   distances sont **recalculees** par le carnet Rust (les trois sont egales a 5), jamais
   recopiees. L'ecart max s'imprime avec le helper de notation scientifique : `0.000e+00`.
2. **Cellule 6 — les distances en symbolique.** Le carnet Rust calcule les carres des trois
   distances comme des expressions polynomiales en `b` et `c` (la source utilise `sympy` pour
   cela) ; il affiche ces trois expressions **sous sa forme propre** et montre que les deux
   differences s'annulent identiquement, et que le quart du carre de l'hypotenuse est la meme
   expression. L'algebre polynomiale employee est ecrite dans le carnet.
3. **Cellule 9 — le calcul dit non.** Sur le triangle non rectangle, la difference des carres
   n'est pas nulle : elle vaut le produit `b*c/3`, et le produit scalaire `AB . AC` vaut la meme
   chose. Le carnet Rust affiche ces deux resultats **sous sa forme propre** et enonce que
   l'hypothese ne s'annule pas.
4. **Cellules 12 et 15 — sortie VIDE.** Ces deux cellules lisent le lac Lean sur le disque : le
   carnet Rust **ne lit ni le depot ni le lac**, il cite. Leur sortie est **vide** (zero
   caractere) ; tout ce que la source y affiche est cite **en entier** dans la note markdown
   qui precede la cellule : pour la premiere, le chemin du fichier et les enonces du module avec
   leur numero de ligne et leur tete ; pour la seconde, la preuve du lemme du parallelogramme
   rectangle et l'audit des mots-cles interdits (une occurrence de chacun : zero) avec le
   verdict. La note dit explicitement que ces donnees sont citees et non relues.
5. **Cellules 20, 22 et 24 — meme ligne, meme valeur.** Ces trois cellules sont des exercices :
   le stub Rust affiche la meme ligne que la source, au caractere pres (trait d'union cadratin
   compris), et la meme valeur affichee : l'absence s'affiche comme `None` (le twin affiche
   l'absence d'un resultat, il n'affiche pas 0 a la place). Les consignes et les indices ecrits
   dans la source sont conserves en commentaire ; le stub ne propose ni solution ni indice ajoute.
6. **Aucune constante recopiee.** Aucun nombre lu dans une sortie de la source ne devient un
   `assert!` : l'egalite des trois distances est verifiee par le calcul (chaque distance est
   refaite), jamais par une egalite avec une valeur recopiee.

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
| 6 | carres des distances en symbolique (formes algebriques de la source) | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust calcule les trois carres de distance comme des expressions polynomiales en b et c, montre que les deux differences s'annulent identiquement et que le quart du carre de l'hypotenuse est la meme expression ; elle affiche ses propres formes |
| 9 | difference des carres sur un triangle non rectangle | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust calcule la difference des carres et le produit scalaire, trouve la meme valeur b*c/3 pour les deux, et enonce que l'hypothese ne s'annule pas ; elle affiche ses propres formes |
| 12 | lecture du lac Lean (chemin du fichier, enonces du module) | cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; le chemin du fichier et les enonces du module (numero de ligne et tete de chacun) sont cites en entier dans la note markdown qui precede la cellule |
| 15 | lecture du lac Lean (preuve du lemme, audit des mots-cles interdits) | cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; la preuve du lemme du parallelogramme rectangle et l'audit des mots-cles interdits (une occurrence de chacun : zero) avec le verdict sont cites en entier dans la note markdown qui precede la cellule |

Dépendances mesurées : numpy, os, re, sympy

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `63f04fd36282` (arbre `origin/main` = `dcbd55835b`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
