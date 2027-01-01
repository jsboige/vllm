[SPEC-DRAFT] Parité Rust : Geometry-03-Wu-Method (pseudo-division, variable principale, ensemble caractéristique, test de Wu, initiales et non-dégénérescences)
Grain: portage-rust/Geometry -- lane myia-ai-01:vllm

Parent : #36514

## Objet

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-Python.ipynb` (39 cellules, 20 code)
- Cible Rust : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-Rust.ipynb` (à créer)
- Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-Rust.ipynb`
- Noyau canonique : `rust` (evcxr) ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent Rust attendu |
|---|---|---|---|
| 3 | `from sympy import symbols, Poly, prem, expand, groebner, factor, Rational, sqrt, solve, nsimplify` | préambule | le jumeau Rust annonce son propre environnement (arithmétique exacte, bibliothèque standard seule) ; la version de la bibliothèque symbolique n'est pas reprise |
| 5 | `# Encodage de T1` | calcul | mêmes deux hypothèses (`2*xm - u1`, `2*ym - u2`) et même conclusion `MA^2 - MB^2` ; mêmes deux lignes : `H = [-u1 + 2*xm, -u2 + 2*ym]` puis `g = -u1**2 + 2*u1*xm` |
| 6 | `# Sanity numerique TOUJOURS avant la machinerie symbolique :` | calcul | même triangle témoin (`u1 = 4`, `u2 = 3`, `xm = 2`, `ym = 3/2`), mêmes évaluations exactes, mêmes deux lignes |
| 8 | `def prem_s(f, g, v):` | calcul | le pseudo-reste est réécrit (polynômes à plusieurs variables, coefficients entiers exacts) ; même démonstration et même ligne `prem_s = 12*y` |
| 9 | `# Cross-check systematique contre sympy.prem (le moteur de reference) :` | calcul | le jumeau Rust n'a pas de moteur de référence : il vérifie l'identité de définition du pseudo-reste sur les cinq mêmes cas et imprime sa propre ligne |
| 11 | `def main_var(f, varlist):` | calcul | variable principale et rang réécrits ; mêmes trois lignes (libellé tronqué à 30 caractères et complété par des espaces, rang sous la forme d'un tuple) |
| 12 | `def basic_set(H, varlist):` | calcul | sélection gloutonne réécrite ; même ligne `basic_set([h1, h2]) -> ['-u1 + 2*xm', '-u2 + 2*ym']` |
| 13 | `def char_set_basic(H, varlist, max_iter=80):` | calcul | itération de Chou réécrite ; mêmes trois lignes (`CS(T1) : 2 polynomes, converges en 0 iterations`, puis un polynôme par ligne avec sa variable principale) |
| 15 | `def wu_prem(g, B, varlist):` | calcul | pseudo-reste successif réécrit ; mêmes deux lignes, la durée entre crochets étant celle du jumeau |
| 18 | `def initials(B, varlist):` | calcul | initiales réécrites ; mêmes deux lignes (`[2, 2]` sous la forme d'une liste, verdict « AUCUNE condition : T1 est inconditionnel ») |
| 20 | `def groebner_sat_verify(H, g, J, gens):` | calcul | cellule citee : le jumeau Rust ne calcule pas de base de Gröbner ; il cite les deux verdicts dans la note markdown qui précède la cellule et n'imprime rien |
| 22 | `# Encodage de T3` | calcul | mêmes sept variables, mêmes trois alignements, même conclusion de Céva ; mêmes deux lignes, la conclusion gardant sa forme factorisée |
| 23 | `# Sanity numerique BIEN POSE : les hypotheses de Ceva sont la CONCURRENCE,` | calcul | même protocole en arithmétique rationnelle exacte : `t3` dérivé de Céva, point `O` résolu par un système linéaire 2×2 ; mêmes trois lignes |
| 24 | `# CS + test de Wu sur T3` | calcul | même chaîne (3 polynômes, 2 itérations) et même reste nul ; lignes de la source, les deux durées étant celles du jumeau, chaque polynôme tronqué à 70 caractères suivi de `...` |
| 26 | `# Non-degenerescences auto-generees par la preuve : les initiales de CS(T3)` | calcul | mêmes initiales non constantes (trois lignes, tronquées à 90 caractères), ligne vide, puis le même paragraphe de trois lignes |
| 27 | `# Verification Groebner saturee de T3, AVEC la non-degenerescence J3 produite par Wu.` | calcul | cellule citee : le jumeau Rust ne calcule pas de base de Gröbner ; il cite le verdict dans la note markdown qui précède la cellule et n'imprime rien |
| 29 | `g1_faux = (xm**2 + ym**2) - 4*((xm - u1)**2 + ym**2)   # MA^2 - 4 MB^2 : faux en general` | calcul | même contre-exemple : reste `-12*u1**2 - 12*u2**2`, verdict « REJETE (reste non nul) », témoin `-75/4` ; la ligne du moteur de Gröbner est une donnée citée (voir Acceptation) |
| 31 | `# Exercice 1 -- le parallelogramme : a completer` | exercice | stub compilable // TODO etudiant |
| 32 | `# Exercice 2 -- le centre de gravite : a completer` | exercice | stub compilable // TODO etudiant |
| 33 | `# Exercice 3 -- la droite des milieux : a completer` | exercice | stub compilable // TODO etudiant |

## Acceptation

- **Le moteur de Wu est réécrit en Rust** : aucun import de calcul formel, aucun fichier lu. Polynômes à plusieurs variables à coefficients entiers exacts (développement, degré en une variable, coefficient dominant qui est un polynôme des autres variables), pseudo-reste, variable principale, rang, sélection gloutonne, itération de Chou (80 tours au plus, échec explicite si pas de convergence), pseudo-reste successif, initiales.
- **L'écriture est celle de la source, au caractère près** : `**` pour la puissance, `*` entre facteurs, termes séparés par ` - ` et ` + ` (`-u1**2 + 2*u1*xm`, `p*q**2*t1**2*t2*t3`), listes entre crochets et séparées par `, `, tuples (`(2, 1)`), rationnels (`3/2`, `14/23`, `-357/580`, `-75/4`). L'ordre des termes à l'impression est celui de la source : le jumeau le lit sur les sorties stockées et le reproduit ; il n'invente pas un ordre plus commode.
- **La forme de chaque écriture est conservée** : `g = -u1**2 + 2*u1*xm` est développé ; `g3 = t1*t3*(1 - t2) - t2*(1 - t1)*(1 - t3)` ne l'est pas (deux produits de facteurs linéaires) ; `H3` est, lui, développé.
- **Les troncatures comptent des caractères** : libellé de 30 caractères (complété par des espaces), polynômes de 70 caractères suivis de `...`, initiales de 90 caractères (sans points de suite). Les noms de variables sont en ASCII : un caractère compte pour un.
- **Les valeurs rationnelles se calculent, elles ne se recopient pas** : `14/23`, `(26/29, 18/29)` et `-357/580` viennent de la résolution exacte (une équation linéaire en `t3` ; un système 2×2 en `o1`, `o2`) ; une seconde voie les contrôle (le point trouvé annule les deux alignements ; la relation de Céva y est satisfaite).
- **Les durées sont celles du jumeau** : `[x.xxxs]` à trois décimales et `[x.xxs]` à deux ; elles ne sont jamais recopiées.
- **La ligne du moteur de Gröbner du contre-exemple est une donnée citée** : le jumeau Rust ne calcule pas de base de Gröbner ; dans la cellule du contre-exemple, la ligne `Groebner confirme : …` est écrite comme une chaîne littérale, précédée d'un commentaire qui dit qu'elle est citée, et la note markdown qui précède la cellule le dit aussi. Le reste, le verdict et le témoin, eux, se calculent.
- Le jumeau Rust **ne prétend jamais comparer à un moteur qu'il n'a pas** : la cellule de contrôle vérifie l'identité de définition du pseudo-reste (`lc^(m-d+1)·f = q·g + r`, degré du reste strictement plus petit), sur les cinq mêmes cas, et imprime sa propre ligne.
- Environnement et contrôles du carnet Rust : n'imprime jamais une version de bibliothèque Python (sympy, numpy, matplotlib…) ni « Imports OK » ; si la source annonce son environnement, annonce celui du carnet Rust, par exemple « Rust, bibliothèque standard seule ; arithmétique exacte ».
- ALÉA (mesuré) — aucun appel de générateur aléatoire dans les cellules de code de la source (motifs `np.random.*`, `random.*`, `rng.*`, `torch.rand*`, `default_rng(`, `RandomState(`).
- Figures (mesuré) : la source ne trace aucune figure (aucune sortie `image/*` dans ses cellules exécutées, ni `plt.` dans le code d'une cellule non exécutée).
- Fratrie (mesuré) : le dossier `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/` n'a pas encore de jumeau Rust ; le carnet suit les conventions des jumeaux Rust les plus récemment fusionnés (en-tête, cellule 0 de « navigation avec les jumeaux », culture, formateurs).
- Jumeau C# sur `origin/main` : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-03-Wu-Method-CSharp.ipynb` — référence d'IDIOMES seulement (en particulier l'ordre des termes à l'impression et l'arithmétique exacte), sans en copier les sorties.
- Les données et références que le jumeau Python AFFICHE et que le carnet Rust reprend telles quelles restent des données CITÉES, marquées comme telles : jamais les présenter comme recalculées ici, et jamais désignées par un numéro de cellule de la source.
- Aucun nombre lu dans une sortie Python ne devient un `assert!` : vérifie une propriété vraie pour toute entrée ou une valeur retrouvée par une seconde voie (recomptage, formule fermée). Un écart se teste avec `.abs()`, jamais une expression contre elle-même. Changer une taille ou un ordre de variables ne doit jamais faire paniquer une cellule.
- Le carnet ne parle pas de sa vérification : ni « registre de conformité », ni numéro de cellule de la source, ni commentaire « comme en Python ». Aucun identifiant Python absent du code (par exemple `Poly`, `expand`, `subs`, `groebner`) n'est cité dans la prose ; les noms de concepts sont en français.
- Les exercices de la source deviennent des stubs compilables et exécutables sans erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les consignes et les indices écrits dans la source sont conservés.
- Les cellules d'exercice de la source s'impriment (« Exercice a completer ») : le stub Rust imprime le meme texte, accents et ponctuation compris ; il ne propose ni solution ni indice ajoute.
- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, ni calcul formel, ni accès au compendium privé.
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
  de plus — alors que la cellule source affiche des données : ici la place de la vérification par
  base de Gröbner, que le jumeau Rust ne fait pas ; ces données sont citées dans la note qui précède.
- **La note markdown qui précède la cellule silencieuse porte les données.** Tout ce que
  la source AFFICHE dans une cellule silencieuse est cité — **en entier** — dans la note
  markdown immédiatement précédente : les deux verdicts et la ligne d'accord pour la
  première, le verdict saturé pour la seconde. Une note qui dit « la cellule suivante
  affiche ces valeurs » sans les citer **ne vaut pas**.
- **Interdit dans tout le carnet** (prose, code, sorties) : présenter ces données comme
  recalculées ou observées ici ; écrire que « deux moteurs indépendants concluent »
  alors qu'un seul tourne dans ce carnet.
- **Ne jamais désigner une cellule source par son numéro** dans la prose du carnet.
- **Ne jamais copy-coller une constante de la sortie Python dans une cellule de code** :
  une valeur citée va dans la note markdown ou dans une chaîne littérale déclarée
  citée ; une valeur recalculée se déduit par une seconde voie ou une propriété
  mathématique.

- **Cellules silencieuses : 20 et 27.** Toutes deux calculent une base de Gröbner
  (saturation de Rabinowitsch) ; le jumeau Rust **ne calcule pas de base de Gröbner**.
  Leurs sorties doivent être **vides**, et les verdicts qu'elles affichent sont **cités
  en entier** dans les notes markdown qui les précèdent, marqués « données citées ».

## Tolerances

Toute cellule sans ligne dans ce tableau est comparée à égalité stricte, ligne à ligne.

| Cellule (source) | Grandeur comparée | Tolérance | Comparé à |
|---|---|---|---|
| 3 | banniere d'environnement (version de la bibliotheque symbolique) | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas de bibliothèque symbolique | invariants, pas le commité : le jumeau Rust imprime sa propre ligne d'environnement (arithmétique exacte, bibliothèque standard seule) ; aucun numéro de version n'est recopié |
| 9 | comparaison au moteur de reference (`sympy.prem`) | cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas de moteur de référence | invariants, pas le commité : le jumeau Rust vérifie l'identité de définition du pseudo-reste sur les cinq mêmes cas et imprime sa propre ligne de verdict |
| 15, 24 | durees de calcul entre crochets | presence seule : les decimales des durees ne sont pas comparees | presence seule : la duree est celle du jumeau Rust, le format (`[x.xxxs]`, `[x.xxs]`) est exige |
| 20 | verification par base de Groebner (saturation de Rabinowitsch) et accord des deux moteurs | cellule à contrat d'invariants côté Rust : le jumeau Rust ne calcule pas de base de Gröbner | invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; les deux verdicts sont cité dans la note markdown qui précède la cellule |
| 27 | verification saturee par base de Groebner | cellule à contrat d'invariants côté Rust : le jumeau Rust ne calcule pas de base de Gröbner | invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ; le verdict est cité dans la note markdown qui précède la cellule |
Dépendances mesurées : sympy, time

---
*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source (arbre `origin/main` = `d84b31a80b1c`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents Rust a affiner par le producteur.*
