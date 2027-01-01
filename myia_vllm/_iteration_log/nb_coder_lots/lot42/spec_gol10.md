[SPEC-DRAFT] GOL-10-Fractran : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-CSharp.ipynb`

Spec portage C# -- GOL-10-Fractran — GOL-10 — FRACTRAN : calculer avec des fractions (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# du carnet GOL-10-Fractran : exécuter FRACTRAN, décoder ses états en registres premiers, vérifier addition, multiplication, Fibonacci et Collatz, puis compiler des règles de machines de Minsky. La section 5 bis distingue la borne positive asymptotique de la mesure à échelle finie. La source contient 36 cellules, dont 13 cellules de code (mesuré cellule par cellule), et dépend de `dataclasses`, `fractions`, `math` et `typing` ; aucun appel de réseau, lecture de fichier, tirage aléatoire, tracé ou mesure de temps n'est exécuté par ses cellules (mesuré cellule par cellule). Les références bibliographiques et URL sont du texte, pas des accès réseau. En conséquence, échelle et tolérance de figure sont sans objet. Le portage reprend les mêmes cellules et exemples, avec bibliothèque standard .NET seule.

La difficulté centrale est la taille des états : FRACTRAN produit des entiers jusqu'à 2^163 dans la démonstration de la tour, et les transitions doivent rester exactes. Utiliser `BigInteger` pour les états, les produits et les exposants calculés ; ne pas borner ni saturer. `Fraction` est un nouveau `record` réduit par PGCD à la construction, dénominateur positif. Les nombres et verdicts restent ceux de Python ; les formes composites restent des formes .NET, sans formateur imitant les listes ou tuples Python : les suites sont jointes dans la cellule avec `string.Join(", ", valeurs)` et ne sont pas entourées de crochets. Les nombres gardent la présentation de la source, dont séparateurs de largeur et `F4`/`F2` en culture invariante. La fonction C# `NotationScientifique` réécrit explicitement l'exposant scientifique (la source écrit `e+48`, .NET écrit `E+048`) ; aucun nom ou formateur Python n'est conservé.

La cellule 0 du Python reçoit, à la suite de `**Jumeau Rust** → [GOL-10-Fractran-Rust](GOL-10-Fractran-Rust.ipynb) — le même carnet, porté en Rust.`, le lien ` · **Jumeau C#** → [GOL-10-Fractran-CSharp](GOL-10-Fractran-CSharp.ipynb) — le même carnet, porté en C#.`. Dans la cellule 0 du jumeau C#, reprendre la forme mesurée sur le jumeau Rust : navigation complète identique, remplacer le prérequis Rust par C#, puis garder la ligne `Python — source du portage : [GOL-10 — FRACTRAN](GOL-10-Fractran-Python.ipynb)` et ajouter une ligne `C# — jumeau : [GOL-10-Fractran-CSharp](GOL-10-Fractran-CSharp.ipynb)`. Le jumeau Rust est hors périmètre et ne doit pas être modifié. Dans le README du dossier, la ligne GOL-10 (ligne 110 mesurée) gagne ` · [jumeau C#](GOL-10-Fractran-CSharp.ipynb)` après le lien Rust, sans déplacer ni ajouter de ligne.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 2 | `from __future__ import annotations` | moteur | `Fraction`, `FractranResult`, `parse_fractran`, `run_fractran`, `exact_log_base`, `format_registers`; trois lignes, nombres et états conservés ; séquences affichées sans crochets par `string.Join`. |
| 5 | `addition_program = parse_fractran("2/3, 2/5")` | démonstration | Trace complète d'addition, état, fraction et registres à chaque pas ; 9 lignes, valeurs numériques et verdict conservés. |
| 8 | `doubling_program = None  # TODO etudiant : remplacer par un tuple contenant une seule Fraction` | exercice | Stub compilable `List<Fraction>? doubling_program = null`, `// TODO etudiant`, sans solution ; imprime le message source. |
| 10 | `multiplication_program = parse_fractran("182/55, 17/11, 95/119, 1/17, 11/13, 17/19, 11/3, 1/5")` | démonstration | Les trois couples `(a,b)` sont calculés par FRACTRAN ; en-tête et trois lignes, valeurs et verdict conservés. |
| 13 | `triple_addition_program = None  # TODO etudiant : tuple de trois Fraction` | exercice | Stub compilable `List<Fraction>? triple_addition_program = null`, `// TODO etudiant`, sans solution ; imprime le message source. |
| 15 | `fibonacci_program = parse_fractran(` | démonstration + référence | Programme Conway calculé, suite de référence et 10 états finaux ; nombres et verdicts des 11 lignes conservés. |
| 18 | `collatz_program = parse_fractran(` | démonstration | Trois suites extraites puis cas x=27 ; nombres et verdicts conservés, éléments de suite joints sans crochets ; la suite directe de Collatz est la seconde route. |
| 21 | `collatz_nine_reference = None  # TODO etudiant : liste des termes de la suite pour x=9` | exercice | Stub `List<int>? collatz_nine_reference = null`, `// TODO etudiant`, sans solution ; imprime le message source. |
| 24 | `import math` | calcul numérique | `BigInteger` pour 2^163, conversion flottante pour l'approximation et `NotationScientifique` pour la notation ; recomptage indépendant par produit répété, valeurs et ligne vide conservés. |
| 26 | `# --- Le minorant theorique  floor(N / 2^2^2^163)  vaut 0 pour tout N concret ---` | calcul | Calcul de l'échelle logarithmique ; seconde route avec `BigInteger.Log(BigInteger.Pow(10, exp)) < p163 * Math.Log(2)` pour chaque exposant ; nombres et verdicts conservés. |
| 28 | `# --- En revanche, on PEUT MESURER une proportion a une echelle concrete ---` | mesure déterministe | Parcours exhaustif et comptage ; contrôle indépendant compare, pour chaque entier, le test borné à la longueur de `collatz_reference`. |
| 30 | `# --- Controle negatif : la mesure depend du bornage temporel ---` | comparaison | Pour chaque valeur, compare `collatz_atteint_un` à `collatz_reference(value).Count - 1 <= max_pas`, puis recompte par cette seconde route. |
| 33 | `PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29)` | compilation | Chaque règle de Minsky est présentée séparément ; contrôles actifs par exception entre fractions compilées et fractions parsées. |

Cellules markdown : conserver le découpage et les indices de la source. Reprendre le jumeau Rust pour la ligne source en cellule 0 ; dans la cellule 20, réécrire les exemples d'appel en objets C# (`extract_powers_of_two`, `run_fractran`, `Pow`) et dans la cellule 21 transformer `None` en `null`. Les stubs gardent les identifiants C# valides `doubling_program`, `triple_addition_program`, `collatz_nine_reference`. Aucune construction Python (`None`, `dict(`, `def `, `range(`) ne subsiste dans un commentaire C#.

## Amorce du spécifieur

Écrite et exécutée avec `dotnet-script` avant transmission au codeur ; BCL seule, sans `#r`, NuGet, Python.NET, réseau, lecture de fichier, aléa, figure ni chronométrage. La culture est fixée au début aux deux propriétés `CultureInfo.InvariantCulture`, et chaque formatage numérique passe explicitement cette culture. Les fonctions de démonstration sont déclarées dans la première cellule de code du carnet, sans sortie propre ; les fonctions restent dans la cellule dont le texte les explique. Toute annotation de type référence nullable commence par `#nullable enable`.

Sortie observée (verbatim, relancée avec `dotnet-script` ; sortie capturée dans `D:/vllm/.tmp/cyc1345/lot42/GOL-10_amorce.out`) :

```text
Interpréteur FRACTRAN prêt.
Première fraction applicable à 2 dans (3/2,) : 2, 3
Première fraction applicable à 5 dans (3/2,) : 5
Entrée : 3^2 * 5^3 = 1125
 0 |  1125 | état initial | 3^2 * 5^3
 1 |   750 | 2/3          | 2^1 * 3^1 * 5^3
 2 |   500 | 2/3          | 2^2 * 5^3
 3 |   200 | 2/5          | 2^3 * 5^2
 4 |    80 | 2/5          | 2^4 * 5^1
 5 |    32 | 2/5          | 2^5
Arrêt : True, étapes : 5, état final : 32
2^5 = 32, donc a + b = 5
Exercice a completer
  a  b | étapes | état final           | attendu
  2   2 |     24 |                   16 | 16
  3  13 |    178 |         549755813888 | 549755813888
  4   5 |     97 |              1048576 | 1048576
Exercice a completer
  x | fib(x) | étapes | état final
  1 |      1 |      2 | 2
  2 |      1 |     18 | 2
  3 |      2 |     40 | 4
  4 |      3 |     73 | 8
  5 |      5 |    123 | 32
  6 |      8 |    201 | 256
  7 |     13 |    324 | 8192
  8 |     21 |    520 | 2097152
  9 |     34 |    834 | 17179869184
 10 |     55 |   1339 | 36028797018963968
x=3 : étapes=191, suite=3, 10, 5, 16, 8, 4, 2, 1
x=6 : étapes=214, suite=6, 3, 10, 5, 16, 8, 4, 2, 1
x=7 : étapes=1180, suite=7, 22, 11, 34, 17, 52, 26, 13, 40, 20, 10, 5, 16, 8, 4, 2, 1
x=27 : étapes=425865, termes=112, maximum=9232, dernier=1
Exercice a completer
2^163 = 11692013098647223345629478661730264157247460343808
     (50 chiffres : calculable)

2^(2^163)  a ~ 3.52e+48 chiffres  -> non stockable
2^2^2^163  a ~ 10^3.52e+48 chiffres  -> inexpressible
log10(2^2^2^163) ~ 10^48.5
  N = 10^  6 :  floor(N / 2^2^2^163) = 0
  N = 10^ 12 :  floor(N / 2^2^2^163) = 0
  N = 10^100 :  floor(N / 2^2^2^163) = 0
  -> 0 a TOUTE echelle calculable : la borne est asymptotique, pas une mesure.
Mesure concrete : 10000/10000 = 1.0000 des n < 10000 atteignent 1
  annonce a cette echelle : 0 ;  mesure : 1.00
  max_pas =    20 :  263/10000 = 0.0263 atteignent 1 a temps
  max_pas =   200 :  9953/10000 = 0.9953 atteignent 1 a temps
  max_pas = 10000 :  10000/10000 = 1.0000 atteignent 1 a temps
  -> la proportion monte avec max_pas : borne temps-finie,
     ni demonstration de l'annonce, ni preuve de convergence universelle.
Addition compilée : 2/3, 2/5
Multiplication compilée : 182/55, 17/11, 95/119, 1/17, 11/13, 17/19, 11/3, 1/5
Addition identique à la source : True
Multiplication identique à la source : True
```

La source a 54 lignes imprimées non vides : 49 lignes sont textuellement identiques, et les 5 lignes de listes/suites ont les mêmes nombres et verdicts, mais sont jointes sans crochets dans la sortie C#. Les valeurs sont calculées, pas recopiées comme constantes de sortie. Changer une entrée `a`/`b` de l'addition doit déplacer l'état initial et final ; chaque seconde route est calculée indépendamment et tout contrôle échoué lève une exception, sans comparer à une sortie Python. Les cellules de démonstration portent 11 commentaires `// Exige : …` (deux pour la cellule Collatz, dont un pour x=27).

## Acceptation

- Structure : mêmes 36 cellules, indices et types que la source ; aucun ajout ni retrait. Déclarer types, `using` et formatage dans la première cellule de code, sans sortie propre. Conserver les identifiants valides de la source ; traduire les autres et lister précisément les traductions dans le carnet.
- `Fraction` réduit par PGCD, dénominateur strictement positif ; états, produits et calculs potentiellement supérieurs à `long.MaxValue` en `BigInteger`. `run_fractran` prend la première fraction applicable, suit l'ordre source, et distingue arrêt de budget épuisé.
- Les cellules d'exercice 8, 13 et 21 sont compilables, portent `// TODO etudiant`, ne donnent aucune solution ni indice ajouté, renvoient `null` et reproduisent leur message source. Aucun littéral Python dans commentaire C#.
- Les valeurs des sorties sont recalculées ; chaque démonstration inclut sa seconde route explicite `// Exige : …`, sans valeur-source en dur, sans comparaison du jumeau avec Python et sans assertion interdisant le changement de paramètres.
- Formes : booléens par `ToString()` .NET (`True`/`False`), collections/tuples selon leur forme .NET ; ne pas fabriquer de formateur de formes Python. Les nombres suivent la présentation source. L'exposant scientifique réécrit explicitement le format Python à deux décimales et signe avec deux chiffres, tel que `3.52e+48`.
- Culture invariante au début et explicitement à chaque formatage ; toute cellule annotant un type référence avec `?` commence par `#nullable enable` ; aucune sortie ne porte `CS8632`.
- Mesure : aucun hasard, accès fichier/réseau, figure ou temps dans la source ; règles d'échelle et de tolérance sans objet. Le parcours de Collatz reste borné comme la source et ne devient pas une preuve de convergence universelle.
- Liens entrants : ajouter le lien C# à la fin de la navigation du Python, reprendre la forme mesurée du Rust dans le C#, ne pas toucher au Rust, et ajouter le lien à la ligne GOL-10 du README après le lien Rust.
- Fiche de paire : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, moteurs par côté (C# : `bibliothèque standard .NET seule`), `implementation_independence: independent-rewrite`; `known_differences` nomme les formes idiomatiques .NET et l'exposant scientifique réécrit.
- Base mesurée : source blob `d444dc60c2ad8d75fe0d3e9795c332d43069a4b6`, introduit par `c78153df389f18bd1629938a3e9a29dacb19a613`, arbre de ce commit `bc92f6088c862197b0929e09ed7e7c0fd9dedfd0`; jumeau Rust lu à HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec` (clone lecture seule). Aucune modification du dépôt source.

---

*Inventaire établi depuis les cellules du carnet Python et du jumeau Rust lus cellule par cellule ; le blob, le commit d'introduction et l'arbre sont mesurés par Git. Les sorties de l'amorce ont été exécutées sous `dotnet-script` avant rédaction de cette spec.*
