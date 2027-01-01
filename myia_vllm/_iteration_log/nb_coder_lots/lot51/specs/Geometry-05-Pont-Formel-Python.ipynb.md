[SPEC-DRAFT] Parité Rust : Geometry-05-Pont-Formel (base de Gröbner, certificat de l'égalité des distances, énoncé faux, rotation et cisaillement)
Grain: portage-rust/Geometry -- lane myia-ai-01:vllm

Parent : #36541

## Objet



- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Python.ipynb` (30 cellules, 10 code)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Rust.ipynb`
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Rust.ipynb` (à créer)
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `import os` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 6 | `import sympy as sp` | préambule | `use`, `fn`, `struct` et `const` équivalents en tête du jumeau (ils persistent sous evcxr) |
| 9 | `cofacteurs, reste_final = base.reduce(sp.expand(MA2 - MB2))` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 12 | `FAUX = MA2 - MB2 / 4` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 15 | `# 1. Rotation : la forme de l'hypothese est-elle invariante en coordonnees tournees ?` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 17 | `# 3. On rejoue le fil rouge sur les coordonnees cisailles, en gardant l'hypothese` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 20 | `# Audit des axiomes interdits : compte TEXTUEL, indicateur seulement.` | calcul | mêmes entrées, mêmes calculs, sorties affichées |
| 23 | `# Exercice 1 — Le certificat de la conclusion symetrique.` | exercice | stub compilable // TODO etudiant |
| 24 | `# Exercice 2 — Lire le lac, compter ses enonces.` | exercice | stub compilable // TODO etudiant |
| 25 | `# Exercice 3 — Mesurer ce que porte le jeu d'hypotheses.` | exercice | stub compilable // TODO etudiant |

## Acceptation

- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (numpy, matplotlib, networkx, pulp…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; graine 7 ». Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Changer une graine, taille ou budget ne doit jamais faire paniquer une cellule (valeurs strictement positives : une taille ou un budget nul n'est pas un cas à traiter) ; un écart se teste avec `.abs()`, jamais une expression contre elle-même. Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». La fidélité au jumeau tient en au plus UNE phrase de conclusion.
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Sans équivalent std (mesuré) : sympy (cellules 6, 12). Le jumeau en fait une réimplémentation fidèle de ce que la source calcule, jamais une substitution par une autre méthode ; la formule réimplémentée est écrite dans le carnet.
- Fratrie (mesuré) : premier Rust de sa série dans `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/` ; aucun jumeau Rust voisin dont suivre les conventions, les conventions générales s'appliquent.
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-CSharp.ipynb` — référence d'IDIOMES seulement (le travail d'adaptation du premier portage), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, solveur ni accès au compendium privé.
- Lien entrant `| [jumeau Rust](…)` ajouté aux cellules de navigation du Python ; ligne du README de série mise à jour.
- Côté `rust:` de l'entrée `twin_pairs.d/` (avec `known_differences`) et `rust_conformance.d/<slug>.yaml`, une mesure par cellule comparée.
- Exécution intégrale sous le kernelspec `rust`, zéro erreur, aucun `execution_count` nul, aucune cellule terminée par une expression de type unité ; `git diff --check` propre ; `check_rust_notebook_contract.py` et `check_rust_conformance.py` passent.
- Le grain est clos sur une PR vérifiée, pas sur une tentative.

## Rectifications exigées

Les regles ci-dessous sont **imperatives**.

1. **L'algebre polynomiale est ecrite dans le carnet.** La source utilise `sympy` (base de
   Groebner, reduction, factorisation, resolution) ; le jumeau Rust n'a pas de moteur
   symbolique : il **reimplemente** en Rust standard l'algebre polynomiale multivariate sur les
   rationnels (monomes, coefficients rationnels reduits, ordre lexicographique), l'algorithme de
   Buchberger et la division. L'implementation est ecrite dans le carnet, avec la formule
  employee ; ce n'est pas une substitution par une autre methode.
2. **Cellule 3 — sortie VIDE.** Cette cellule lit le lac Lean sur le disque : le carnet Rust ne
   lit ni le depot ni le lac, il cite. Sa sortie est **vide** (zero caractere) ; le chemin du
   fichier et les quatre enonces du module (public ou prive, nom, tete complete) sont cites **en
   entier** dans la note markdown qui precede la cellule.
3. **Cellule 6 — la base de Groebner.** Le carnet Rust calcule une base de Groebner des trois
   hypotheses (perpendicularite, deux equations de milieu) sur les six inconnues, en ordre
   lexicographique, et affiche le nombre de polynomes de SA base, puis le reste de la division de
   chacune des trois conclusions (MA² = MB², MA² = MC², rayon : MB² = AC²/4). Les trois restes
   sont **nuls** : c'est le resultat du carnet, verifie par la division elle-meme.
4. **Cellule 9 — le certificat.** Le carnet Rust produit les cofacteurs du certificat, et
   verifie par remultiplication que la somme des cofacteurs multiplies par les polynomes de la
   base redonne exactement la difference, avec un reste nul et un ecart nul. Il affiche son
   propre listing des cofacteurs (forme du langage) et son propre verdict.
5. **Cellule 12 — l'enonce faux.** Le reste de l'enonce faux (MA² = MB²/4) vaut 3/4 fois la
   somme des carres de xm et ym ; il ne s'annule qu'en xm = ym = 0 sur les reels. Sur le triangle
   3-4-5 (B a l'origine, A = (3,0), C = (0,4), M = (3/2, 2)), les valeurs sont 25/4 pour chacun
   des trois carres de distance, 25/16 pour le quart du carre de MB, et l'ecart de l'enonce
   faux vaut 75/16. Les valeurs sont **recalculees** en arithmetique rationnelle exacte, jamais
   recopiees ; le carnet affiche ses propres formes.
6. **Cellule 15 — rotation et cisaillement.** L'hypothese de perpendicularite est **inchangee**
   par une rotation (verdict vrai) et **changee** par un cisaillement (verdict faux) ; la forme
   cisaillee est xa*xc + ya*yc + a*(xa*yc + xc*ya) + a²*ya*yc. Le carnet Rust derive les
   expressions (derivee partielle des fonctions trigonometriques comprise) et affiche ses
   propres formes.
7. **Cellule 17 — l'hypothese non transportee.** En rejouant le fil rouge sur les coordonnees
   cisailles sans transporter l'hypothese, le reste n'est **pas** nul. L'illustration numerique
   (cisaillement a = 1, triangle 3-4-5) donne A = (3,0), C = (4,4) et M = (7/2, 2), l'ancienne
   hypothese valant zero. Le carnet Rust affiche ses propres formes.
8. **Cellule 20 — le tableau des deux approches.** Le carnet Rust affiche le tableau de comparaison
   (l'approche par base de Groebner et le noyau Lean) **sous sa propre mise en page**, et sa
   propre ligne de reste pour le fil rouge (nul). Le compte des mots-cles interdits dans le
   module du lac et le nom du theoreme du lac sont des donnees **citees** dans la note markdown
   qui precede la cellule, avec leur nombre d'occurrences ; le carnet ne les recompte pas et ne
   les presente pas comme recalcules.
9. **Cellules 23, 24 et 25 — meme ligne.** Ces trois cellules sont des exercices : le stub Rust
   affiche exactement `Exercice a completer` (meme texte, meme ponctuation), et rien d'autre. Les
   consignes et les indices ecrits dans la source sont conserves en commentaire ; le stub ne
   propose ni solution ni indice ajoute.
10. **Aucune constante recopiee.** Aucun nombre lu dans une sortie de la source ne devient un
    `assert!` : les verites algebriques sont verifiees par le calcul (division, remultiplication),
    jamais par une egalite avec une valeur recopiee.

- **Nombres en notation scientifique** : quand une valeur est formatee a la maniere de la source
  (`{:.3e}`), le carnet Rust l'imprime comme la source : mantisse, la lettre `e`, le signe de
  l'exposant, l'exposant sur deux chiffres (`0.000e+00`, `1.234e-05`). Le `{:e}` de Rust donne
  `0e0` : un helper unique ecrit pour ce format, appele partout.
- **Compteurs dans les notes markdown** : la porte `prose-counts` du depot refuse un nombre
  suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules`. Une note qui cite un
  compteur l'ecrit avec le nom d'abord (« nombre de noeuds : 1408 », « 4 enonces »).

## Rectifications exigées (01/01, deuxième passage — constats du critique, 21:51:14Z)

Les règles ci-dessous sont **impératives** ; elles reprennent, une par une, les constatations du critique sur le
carnet livré. Les indices sont ceux du carnet source, à partir de 0.

1. **Cellule 15 — la rotation est une vraie rotation, et le verdict est calculé.** Un angle θ est déclaré comme
   paramètre réel ; le carnet calcule `c = cos θ` et `s = sin θ` (`f64::cos`, `f64::sin`), **affiche** la valeur de
   `c² + s²` et vérifie qu'elle vaut 1 à 1e-12 près ; l'hypothèse tournée est **reconstruite** en substituant
   `(xa, ya)` et `(xc, yc)` par `c·x − s·y` et `s·x + c·y`. Le verdict « hypothèse inchangée » est **calculé** : il
   résulte de l'évaluation de `perp_tourne − perp` pour l'angle choisi, et il n'est **jamais** un littéral `true`
   imprimé. L'identité algébrique `perp_tourne − perp = (c² + s² − 1)·perp` peut être utilisée comme **seconde
   route**, mais seulement **après** avoir établi `c² + s² = 1` pour l'angle retenu. Les **dérivées partielles**
   de l'hypothèse par rapport à `xm` et `ym` dans la frame tournée sont calculées — la règle de la chaîne y fait
   intervenir `−s` et `c` — et affichées sous la forme du carnet.
2. **Cellule 12 — la forme du reste est obtenue par une seconde route, pas par une constante recopiée.** La forme
   `(3/4)·(xm² + ym²)` n'entre dans le carnet **que comme un résultat** : le coefficient de `xm²`, celui de `ym²`,
   celui de `xm·ym` et le terme constant sont **extraits du calcul du reste** (lecture des coefficients du
   polynôme que le carnet a lui-même produit), et la valeur `3/4` est obtenue en **évaluant le reste en (1, 0) et en
   (0, 1)** — c'est cette évaluation qui fournit le rationnel, jamais une constante lue dans une sortie de la
   source (rectification 10).
3. **Cellule 12 — les racines sont recalculées, pas recopiées.** Le carnet **recalcule** les deux racines de
   `xm² + ym² = 0` (il en déduit `xm = ±i·ym`), construit son propre type complexe si nécessaire, et **vérifie**
   que le reste s'annule en ces deux points (évaluation à 0). Le libellé imprimé est celui du carnet, sous sa
   **propre forme** ; aucune chaîne de la source n'est recopiée dans le code.
4. **Cellule 9 — la note et la sortie concordent.** La note markdown de la cellule 10 affirme que le certificat
   « tient en trois cofacteurs » et qu'ils sont `xa − xc`, `ya − yc` et `1` ; la sortie réellement livrée par la
   cellule 9 en compte **quatre** (le premier terme est `(−1)·(xa·xc + ya·yc)`). L'écart est **tranché** : soit la
   note est réécrite pour décrire le certificat réellement livré (nombre de cofacteurs et forme), soit le
   certificat est recomposé pour tenir en trois cofacteurs. Dans les deux cas, **la note et la sortie concordent**,
   et la concordance est vérifiée dans le carnet (le nombre de cofacteurs affiché est comparé à celui annoncé par
   la note).
5. **Cellule 18 — la note de l'illustration est mise à jour.** La note affirme que « la sortie de l'illustration
   reste symbolique en a » et qu'il faut substituer `a = 1` ; après l'édition de la cellule 17, qui sort déjà des
   valeurs numériques pour `a = 1` (A = (3,0), C = (4,4), M = (7/2, 2), MB² = 65/4, MA² = 17/4), cette phrase est
   **fausse**. Elle est réécrite pour décrire ce que la cellule 17 affiche réellement, ou la cellule 17 est rendue
   symbolique en `a` — dans les deux cas, **la note et la sortie concordent**.
6. **Règle générale — une note décrit la sortie du carnet.** Toute note markdown qui décrit la sortie d'une cellule
   décrit **la sortie que le carnet livre** ; lorsque la sortie livrée diffère de celle de la source, l'écart est
   tranché explicitement (note réécrite ou cellule rendue conforme), jamais laissé en suspens.

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 3 | lecture du lac Lean (chemin du fichier, enonces du module) | cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot | invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; le chemin du fichier et les quatre enonces du module (public ou prive, nom, tete complete) sont cites en entier dans la note markdown qui precede la cellule |
| 6 | base de Groebner des hypotheses et restes des trois conclusions | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust calcule sa base de Groebner sur les six inconnues, en ordre lexicographique, affiche le nombre de polynomes de sa base et le reste de chacune des trois conclusions ; les trois restes sont nuls, et le nombre de polynomes de la base est un resultat du carnet |
| 9 | cofacteurs du certificat et remultiplication | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust produit les cofacteurs, verifie par remultiplication que la somme redonne exactement la difference (reste nul, ecart nul) et affiche ses propres formes |
| 12 | reste de l'enonce faux et contre-exemple numerique | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust calcule le reste de l'enonce faux (3/4 fois la somme des carres de xm et ym), la condition de nullite sur les reels, et les valeurs rationnelles exactes du triangle 3-4-5 (25/4, 25/4, 25/4, 25/16, ecart 75/16) ; elle affiche ses propres formes |
| 15 | invariance de l'hypothese sous rotation et sous cisaillement | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust derive les expressions, enonce que l'hypothese est inchangee par la rotation et changee par le cisaillement, et affiche la forme cisaillee sous sa propre forme |
| 17 | reste avec l'hypothese non transportee et illustration numerique | cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique | invariants, pas le commite : la cellule Rust calcule un reste non nul avec l'hypothese non transportee et l'illustration numerique du cisaillement a = 1 (A = (3,0), C = (4,4), M = (7/2, 2)) ; elle affiche ses propres formes |
| 20 | tableau de comparaison des deux approches et compte des mots-cles interdits | cellule a contrat d'invariants cote Rust : le compte des mots-cles et le nom du theoreme viennent du lac | invariants, pas le commite : la cellule Rust affiche le tableau de comparaison sous sa propre mise en page et sa propre ligne de reste (nul) ; le compte des mots-cles interdits dans le module du lac et le nom du theoreme du lac sont cites dans la note markdown qui precede la cellule, avec leur nombre d'occurrences |

Dépendances mesurées : os, re, sympy

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source `5f9888f90370` (arbre `origin/main` = `dcbd55835b`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
