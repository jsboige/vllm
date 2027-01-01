"""patch_specs51.py -- insere « Rectifications exigées » et « Tolerances » dans les specs du lot 51
(les specs a blanc du harnais epingle, lot 51 = issue 36541).

Ecriture : insertion avant la ligne « Dependances mesurees : » ; le tableau de tolerance est
lu par le harnais (parse_spec_tolerance_rows) : quatre colonnes, en-tete « Cellule (source) ».
Chaque ligne d'une cellule declaree doit porter le mot « invariant » et ne doit pas mentionner
la sortie de la source (« sortie Python », « Python cellule », « jumeau Python ») : sinon la
porte la lit comme « mixed » et la compare strictement.
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SPECS = Path("D:/vllm/.tmp/cyc0730/lots/specs51")

COMMUN = """\
- **Nombres en notation scientifique** : quand une valeur est formatee a la maniere de la source
  (`{:.3e}`), le carnet Rust l'imprime comme la source : mantisse, la lettre `e`, le signe de
  l'exposant, l'exposant sur deux chiffres (`0.000e+00`, `1.234e-05`). Le `{:e}` de Rust donne
  `0e0` : un helper unique ecrit pour ce format, appele partout.
- **Compteurs dans les notes markdown** : la porte `prose-counts` du depot refuse un nombre
  suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules`. Une note qui cite un
  compteur l'ecrit avec le nom d'abord (« nombre de noeuds : 1408 », « 4 enonces »).
"""

RECT = {}

RECT["Fallacy-01-taxonomy-intro-Python.ipynb.md"] = """\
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

"""

TOL = {}

TOL["Fallacy-01-taxonomy-intro-Python.ipynb.md"] = [
    ("5", "enonce de l'exercice (etiquetage des six exemples)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
    ("7", "lecture de la taxonomie Argumentum (chemin du fichier, noeuds, feuilles, familles)",
     "cellule a contrat d'invariants cote Rust : le chemin du fichier depend de l'environnement d'execution",
     "invariants, pas le commite : la cellule Rust lit le meme fichier, recalcule le nombre de noeuds, "
     "le nombre de feuilles et les cinq familles les plus nombreuses (effectif et ordre de la premiere "
     "rencontre), et affiche sa propre ligne de chemin ; les nombres sont des resultats du carnet"),
    ("10", "enonce de l'exercice (fonction compte_feuilles)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
    ("14", "enonce de l'exercice (choix du corpus pilote)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
]

RECT["Fallacy-03-taxonomy-coverage-gap-Python.ipynb.md"] = """\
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

"""

TOL["Fallacy-03-taxonomy-coverage-gap-Python.ipynb.md"] = [
    ("2", "lecture de la taxonomie Argumentum (chemin du fichier, noeuds, feuilles, familles, rapport)",
     "cellule a contrat d'invariants cote Rust : le chemin du fichier depend de l'environnement d'execution",
     "invariants, pas le commite : la cellule Rust lit le meme fichier, recalcule le nombre de noeuds, "
     "de feuilles et de familles, la liste des familles avec leur effectif et le rapport a une decimale, "
     "et affiche sa propre ligne de chemin ; les nombres sont des resultats du carnet"),
    ("4", "enonce de l'exercice (distribution de profondeur)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
    ("6", "union et intersection des deux listes de classes academiques",
     "cellule a contrat d'invariants cote Rust : la liste de l'intersection est une forme de langage",
     "invariants, pas le commite : la cellule Rust encode les deux listes, recalcule l'union dedupliquee "
     "et l'intersection, et affiche les compteurs et les noms de l'intersection sous sa forme propre ; "
     "l'identite union = 13 + 23 - doublons est verifiee dans le carnet"),
    ("8", "enonce de l'exercice (taxonomie Walton)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
    ("13", "enonce de l'exercice (intersection des noms Argumentum et academiques)",
     "cellule a contrat d'invariants cote Rust : l'exercice reste une consigne, il ne s'execute pas",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; "
     "les consignes et les indices ecrits dans la source sont conserves en commentaire"),
    ("15", "synthese chiffree et date du calcul",
     "cellule a contrat d'invariants cote Rust : la date du calcul est celle de l'execution",
     "invariants, pas le commite : la cellule Rust affiche la date du jour ou elle s'execute et recalcule "
     "le nombre de classes, le nombre de feuilles, de noeuds et de familles, les deux facteurs de finesse "
     "et le nombre de feuilles hors academie avec son pourcentage"),
]

RECT["Lean-38-Capstone-Geometry-Lean-Python.ipynb.md"] = """\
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

"""

TOL["Lean-38-Capstone-Geometry-Lean-Python.ipynb.md"] = [
    ("6", "carres des distances en symbolique (formes algebriques de la source)",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust calcule les trois carres de distance comme des "
     "expressions polynomiales en b et c, montre que les deux differences s'annulent identiquement et "
     "que le quart du carre de l'hypotenuse est la meme expression ; elle affiche ses propres formes"),
    ("9", "difference des carres sur un triangle non rectangle",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust calcule la difference des carres et le produit scalaire, "
     "trouve la meme valeur b*c/3 pour les deux, et enonce que l'hypothese ne s'annule pas ; "
     "elle affiche ses propres formes"),
    ("12", "lecture du lac Lean (chemin du fichier, enonces du module)",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; le chemin du "
     "fichier et les enonces du module (numero de ligne et tete de chacun) sont cites en entier dans la "
     "note markdown qui precede la cellule"),
    ("15", "lecture du lac Lean (preuve du lemme, audit des mots-cles interdits)",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; la preuve du "
     "lemme du parallelogramme rectangle et l'audit des mots-cles interdits (une occurrence de chacun : "
     "zero) avec le verdict sont cites en entier dans la note markdown qui precede la cellule"),
]

RECT["Geometry-05-Pont-Formel-Python.ipynb.md"] = """\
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

"""

TOL["Geometry-05-Pont-Formel-Python.ipynb.md"] = [
    ("3", "lecture du lac Lean (chemin du fichier, enonces du module)",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust ne lit pas le depot",
     "invariants, pas le commite : la cellule Rust garde une sortie vide (zero caractere) ; le chemin du "
     "fichier et les quatre enonces du module (public ou prive, nom, tete complete) sont cites en entier "
     "dans la note markdown qui precede la cellule"),
    ("6", "base de Groebner des hypotheses et restes des trois conclusions",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust calcule sa base de Groebner sur les six inconnues, en "
     "ordre lexicographique, affiche le nombre de polynomes de sa base et le reste de chacune des trois "
     "conclusions ; les trois restes sont nuls, et le nombre de polynomes de la base est un resultat du "
     "carnet"),
    ("9", "cofacteurs du certificat et remultiplication",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust produit les cofacteurs, verifie par remultiplication que "
     "la somme redonne exactement la difference (reste nul, ecart nul) et affiche ses propres formes"),
    ("12", "reste de l'enonce faux et contre-exemple numerique",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust calcule le reste de l'enonce faux (3/4 fois la somme des "
     "carres de xm et ym), la condition de nullite sur les reels, et les valeurs rationnelles exactes du "
     "triangle 3-4-5 (25/4, 25/4, 25/4, 25/16, ecart 75/16) ; elle affiche ses propres formes"),
    ("15", "invariance de l'hypothese sous rotation et sous cisaillement",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust derive les expressions, enonce que l'hypothese est "
     "inchangee par la rotation et changee par le cisaillement, et affiche la forme cisaillee sous sa "
     "propre forme"),
    ("17", "reste avec l'hypothese non transportee et illustration numerique",
     "cellule a contrat d'invariants cote Rust : le jumeau Rust n'a pas de moteur symbolique",
     "invariants, pas le commite : la cellule Rust calcule un reste non nul avec l'hypothese non transportee "
     "et l'illustration numerique du cisaillement a = 1 (A = (3,0), C = (4,4), M = (7/2, 2)) ; elle affiche "
     "ses propres formes"),
    ("20", "tableau de comparaison des deux approches et compte des mots-cles interdits",
     "cellule a contrat d'invariants cote Rust : le compte des mots-cles et le nom du theoreme viennent du lac",
     "invariants, pas le commite : la cellule Rust affiche le tableau de comparaison sous sa propre mise en "
     "page et sa propre ligne de reste (nul) ; le compte des mots-cles interdits dans le module du lac et le "
     "nom du theoreme du lac sont cites dans la note markdown qui precede la cellule, avec leur nombre "
     "d'occurrences"),
]

RECT["GOL-06-Translateur-Life-Python.ipynb.md"] = """\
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

"""

TOL["GOL-06-Translateur-Life-Python.ipynb.md"] = [
    ("2", "ligne d'environnement (version de la bibliotheque, etat du generateur de la source)",
     "cellule a contrat d'invariants cote Rust : l'etat du generateur de la source n'entre dans aucun resultat",
     "invariants, pas le commite : la cellule Rust affiche sa propre ligne d'environnement (Rust, "
     "bibliotheque standard seule) ; aucun numero de version ni etat de generateur n'est repris"),
    ("4", "recherche exhaustive des translateurs (compteurs et grilles affichees)",
     "cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source",
     "invariants, pas le commite : la cellule Rust enumere les memes configurations dans le meme ordre, en "
     "gardant les memes densites, et affiche le nombre de configurations testees, le nombre de translateurs "
     "trouves et les dix premiers sous sa propre forme ; les deux compteurs sont des resultats du carnet"),
    ("7", "comparaison des translateurs trouves avec le glider canonique",
     "cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source",
     "invariants, pas le commite : la cellule Rust compare chaque translateur aux vingt-cinq translations "
     "toriques du glider, enonce qu'aucun ne coincide, et garde le premier translateur trouve comme "
     "certificat ; les grilles sont affichees sous sa propre forme"),
    ("9", "regroupement en classes canoniques et orbite du glider",
     "cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source",
     "invariants, pas le commite : la cellule Rust regroupe les translateurs par cle canonique, affiche le "
     "nombre de classes et l'effectif de chacune (25, 25, 25, 25 et 5), dit lesquelles sont dans l'orbite du "
     "glider, et montre que le representant de la derniere est stable sur huit pas ; les grilles sont "
     "affichees sous sa propre forme"),
    ("12", "verification independante et encodage pret pour Lean",
     "cellule a contrat d'invariants cote Rust : une grille n'est pas un tableau de la bibliotheque de la source",
     "invariants, pas le commite : la cellule Rust verifie par une seconde implementation que l'evolution sur "
     "huit periodes du translateur egale sa translation par (2, -2), affiche la ligne de certificat et "
     "l'encodage pret pour Lean sous sa propre forme"),
]


def patch(nom, rect, rows):
    p = SPECS / nom
    txt = p.read_text(encoding="utf-8")
    # le pilote reconnait la ligne « Cible : `…ipynb` » (SPEC_DRAFT_TARGET_RE) : la spec a blanc
    # ecrit « Cible Rust : `…` », qui n'est pas reconnu -> on ajoute la ligne reconnue.
    import json as _json
    cibles = {e["file"]: e["target"] for e in
              _json.loads((SPECS.parent / "specs51.json").read_text(encoding="utf-8"))}
    cible = cibles[nom.replace(".md", "")]
    if "Cible : `" not in txt:
        ancre = [l for l in txt.splitlines() if l.startswith("- Source Python : ")][0]
        txt = txt.replace(ancre, ancre + "\n- Cible : `%s`" % cible)
    lignes = []
    lignes.append("## Rectifications exigées\n")
    lignes.append(rect.rstrip("\n"))
    lignes.append("")
    lignes.append("## Tolerances\n")
    lignes.append("Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.\n")
    lignes.append("| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |")
    lignes.append("|---|---|---|---|")
    for cell, q, tol, cmp in rows:
        lignes.append(f"| {cell} | {q} | {tol} | {cmp} |")
    lignes.append("")
    bloc = "\n".join(lignes)
    # la ligne des dependances mesurees ferme la spec : les deux sections vont juste avant
    cible = "Dépendances mesurées :"
    idx = txt.index(cible)
    txt = txt[:idx] + bloc + "\n" + txt[idx:]
    txt = txt.replace(bloc + "\n\nDépendances", bloc + "\nDépendances")
    p.write_text(txt, encoding="utf-8", newline="\n")
    print("patche :", nom, "|", len(txt), "car. |", len(rows), "lignes de tolerance")


ok = True
for nom, rect in RECT.items():
    if nom not in TOL:
        print("!! pas de lignes de tolerance pour", nom)
        ok = False
        continue
    patch(nom, rect + COMMUN, TOL[nom])
print("OK" if ok else "PROBLEME")
