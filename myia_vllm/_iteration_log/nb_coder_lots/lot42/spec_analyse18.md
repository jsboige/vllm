[SPEC-DRAFT] ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb`

Spec portage C# -- ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean — ANALYSE-18 : Schwarz en dimension 3 — une positivité formalisée, quatre étapes à corriger (lot C# · vllm n°42)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36382

## Objet

Jumeau C# du carnet ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean : calculer exactement les témoins rationnels de la somme tronquée des polynômes de Legendre, comparer la courbure à l'antipode avec un ratio adjacent, comparer le rayon théorique au seuil, exhiber un minimum intérieur inférieur à la valeur antipodale et approcher numériquement un point critique intérieur. Le carnet Python importe `fractions.Fraction` et `math.acos`, `math.log` (cellule 4) ; il ne trace aucune figure, ne tire pas au hasard, ne lit aucun fichier, n'appelle pas le réseau et ne mesure pas le temps (cellules de code 4, 6, 9, 12, 15, 23, 25, 27). Le jumeau C# reste en bibliothèque standard .NET seule : aucun `#r`, paquet NuGet, pont Python.NET, réseau ou lecture de fichier.

La difficulté de portage est le rationnel arbitraire et son passage aux flottants du balayage/dichotomie. `Fraction` utilise `BigInteger`, normalise le signe du dénominateur et retire le PGCD à la construction. `ToDouble()` forme une estimation puis compare exactement les distances rationnelles entre celle-ci et ses deux flottants voisins ; le choix au milieu suit le bit de parité. Les affichages numériques sont calculés ; les flottants à douze et dix décimales passent par `F12`/`F10` invariant, et le résidu scientifique conserve la mantisse à trois décimales avec l'exposant C# explicitement fixé.

La prose reprend celle de la source, avec les ajustements d'idiome requis : cellule 1, prérequis « C# élémentaire » et bibliothèque standard .NET ; cellule 4, le commentaire `# Bonnet's recurrence…` devient commentaire C# ; cellule 15, toute mention du jumeau Python et de `fractions.Fraction` est reformulée en termes du type `Fraction` du carnet ; cellule 22, les appels Python deviennent `Fraction.Of(...)`, `TruncatedKernel(...)`, `Dictionary<string, object>` et les stubs rendent `null`; cellule 28, « cellules Python » devient « cellules C# ». Les identifiants C# valides `legendre_values`, `truncated_kernel`, `antipodal_second_derivative`, `antipodal_ratio`, `ratio_bound`, `theoretical_radius`, `legendre_derivative_values`, `kernel_derivative_t`, `verifier_ecart`, `comparer_valeurs` et `temoin_dans_le_rayon` sont conservés. Les noms auxiliaires `LimitDenominator`, `KernelDerivativeT` et `Fraction` sont en PascalCase selon l'idiome C# ; `r`/`n` et les témoins sont conservés.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-Python.ipynb` (29 cellules, 8 code).
- Jumeau Rust (modèle de portage, hors périmètre) : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-Rust.ipynb` (29 cellules, 8 code).
- Cible C# : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb` (à créer).
- Noyau canonique : `.net-csharp` ; exécuter toutes les cellules de code.

## Cellules à porter

| Index source | Première ligne verbatim | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# ANALYSE-18 : Schwarz en dimension 3 — une positivité formalisée, quatre étapes à corriger` | navigation / titre | Cellule entière de la source, plus la ligne de jumeau C# à la suite de la ligne mesurée `**Jumeau Rust** → …` : `**Jumeau C#** → [ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp](ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb) — le même carnet, porté en C#.` |
| 4 | `from fractions import Fraction` | type central + démonstration | `Fraction` en `BigInteger`; `LegendreValues`, `TruncatedKernel`, `AntipodalSecondDerivative`, `AntipodalRatio`; valeurs exactes de `P_0` à `P_5` et de `K_5(1/4,-1)`, calculées. `P_k` est recalculé par la formule polynomiale explicite puis comparé à la récurrence. Deux lignes imprimées. La première adopte la forme .NET : `string.Join(", ", ps)` sur les `ToString()` de `Fraction`, sans crochets ni `Fraction(…)` reconstruits ; ses valeurs exactes correspondent à la source, pas sa mise en page. |
| 6 | `# Compare whole-sum antipodal curvature with the first adjacent-term ratio.` | démonstration | Courbure `K''(π)` et ratio `a_2/a_1`; seconde route par récurrence dérivée évaluée en `t=-1`, puis contrôle du signe et de l'ordre. Deux lignes imprimées. |
| 9 | `# B_1 is exact; the radius contains a logarithm and is evaluated numerically.` | calcul + comparaison | `RatioBound`, `TheoreticalRadius`; seuil exact, trois rayons et écart, tous calculés. Assertions vérifient la fraction et les relations d'ordre par une route séparée. Cinq lignes imprimées. |
| 12 | `# Exact rational inputs compare the interior point directly with the antipode.` | démonstration exacte | Les deux valeurs de `TruncatedKernel`, courbure antipodale, seconde route fermée `P_k(-1)=(-1)^k`; contrôles internes exacts. Trois lignes imprimées. |
| 15 | `// Differentiate Bonnet's recurrence instead of using finite differences.` | calcul numérique | Dérivée de Bonnet en rationnels, encadrement balayé puis dichotomie, arccos et résidu. `LimitDenominator` reproduit l'approximation rationnelle à dénominateur borné ; les sorties F10 et exponentielle sont formatées invariant. Deux lignes imprimées. |
| 23 | `def verifier_ecart(n):` | exercice | Squelette compilable `verifier_ecart(int n)` avec `// TODO etudiant`, résultat `null`; conserver la ligne imprimée de l'énoncé. |
| 25 | `def comparer_valeurs():` | exercice | Squelette compilable `comparer_valeurs()` avec `// TODO etudiant`, résultat `null`; conserver la ligne imprimée de l'énoncé. |
| 27 | `def temoin_dans_le_rayon():` | exercice | Squelette compilable `temoin_dans_le_rayon()` avec `// TODO etudiant`, résultat `null`; conserver la ligne imprimée de l'énoncé. |

Cellules markdown : conserver les indices et types d'origine. Adapter les cellules 1, 4, 15, 22 et 28 comme décrit dans « Objet » ; ne pas recopier une consigne d'API Python dans la cible. Les cellules 23, 25 et 27 demeurent des exercices sans solution ni indice ajouté. Les types et `using` sont déclarés dans la première cellule de code (cellule 4), sans sortie propre ; une fonction reste dans la cellule dont le texte l'explique. Toute cellule qui emploie une annotation nullable commence par `#nullable enable`.

## Amorce du spécifieur

Amorce exécutée par `dotnet-script` avant toute offre au codeur ; BCL seule, culture `InvariantCulture` pour le thread et l'UI, formatages avec culture explicite. Elle démontre les cellules de calcul et reproduit les trois lignes imprimées par les stubs (`null`, jamais `0`). Les résultats numériques ne sont pas introduits comme constantes de sortie.

La source comporte exactement 17 lignes de sortie (2 + 2 + 5 + 3 + 2 + 1 + 1 + 1) dans ses cellules 4, 6, 9, 12, 15, 23, 25 et 27. Après l'ajustement de forme .NET dans la première ligne, l'amorce retrouve les nombres et verdicts des 17 lignes sur 17, dans le même ordre ; les autres lignes sont textuellement identiques. Exécution réelle le 01/01/2027 avec `dotnet-script` et SDK .NET 10.0.116. La conversion rationnel → `double` a été confrontée sur 500 fractions déterministes à une référence indépendante : recherche binaire du flottant inférieur puis comparaison exacte des distances aux deux voisins, avec égalité départagée par le bit pair ; les 500 motifs binaires concordent. Les cinq cellules de démonstration comportent chacune un `// Exige :` avec une route secondaire calculée et comparée. Sortie observée :

```text
P_0(1/4),...,P_5(1/4) = 1, 1/4, -13/32, -43/128, 323/2048, 2783/8192
K_5(1/4, -1) = 489/1024
N=5, r=1/4 : K''(π) = 285/1024  > 0
a_2/a_1 = 5/4  > 1
B_1 = 1/5
r_5 = 0.171697783404
r_6 = 0.245983620110
r_7 = 0.306852819440
r_7 - B_1 = 0.106852819440
K_7(19/20, 4/5) = -27635647720177/5000000000000
K_7(19/20, -1) = -11139121/2048000
K''_7(19/20, π) = 5513987853/32000000  > 0
cos(ψ) ≈ -0.8008096168; ψ ≈ 2.4994421225 rad
dK_5/dt ≈ 4.708e-15; P'_1(cos ψ) = 1
Exercice 1 : implémenter verifier_ecart(N), puis tester N=7 et N=20.
Exercice 2 : comparer exactement le témoin intérieur à l'antipode.
Exercice 3 : reprendre le temoin de la section 4 avec 0 <= r <= r_7, puis verifier la stricte positivite.
```

Les règles de figure et de tolérance sont sans objet : aucune figure, aucun aléa, fichier, réseau ou mesure de temps dans la source. Les valeurs de dérivées et noyaux sont exactes ; les valeurs de rayon et le point critique sont des approximations numériques, à présenter à la même précision que la source, sans prétendre en faire une preuve générale.

Ce que l'amorce ne prouve pas : la reprise des 21 cellules markdown, les liens entrants, la ligne du README et l'intégration au noyau `.net-csharp` du carnet complet.

## Acceptation

- Rejouer les mêmes entrées que la source et retrouver les mêmes valeurs, chaque quantité affichée étant calculée dans sa cellule, jamais reprise comme constante de sortie ou comparée en dur à Python. Les contrôles `// Exige : …` comparent deux routes du jumeau et n'empêchent pas de changer un paramètre ; aucun échafaudage de parité dans le carnet.
- ALÉA : aucun générateur aléatoire ni tirage dans la source ou le jumeau.
- Figures : aucune figure dans la source ou le jumeau ; échelle et tolérance sans objet.
- BCL seule : aucune référence `#r`, aucun paquet NuGet, pont Python.NET, réseau, lecture de fichier ou accès Lean dans l'amorce et le portage des calculs.
- `Fraction` : `BigInteger`, dénominateur positif, PGCD retiré à la construction ; addition, soustraction, multiplication, division, comparaison et puissances restent exactes. Conversion vers `double` : arrondi au plus proche, ex æquo pair, réalisé à la main avec distances exactes et flottants voisins. Mesure exécutée : 500 fractions déterministes dans `[-2, 2]`, chacune confrontée à une recherche binaire indépendante du flottant inférieur et à la comparaison exacte des deux distances ; 500/500 représentations binaires concordent.
- Cellule 4 : `LegendreValues` applique la récurrence de Bonnet ; `TruncatedKernel` somme ses termes. `// Exige :` la formule polynomiale explicite (factorielle et puissances de `t`) recalcule chaque `P_k` et est comparée à la récurrence ; aucun nombre de sortie en dur. La ligne des `P_k` emploie intentionnellement les formes `ToString()` .NET jointes, pas une imitation du `repr` Python.
- Cellule 6 : recalculer la courbure par la récurrence dérivée et la comparer à la formule fermée ; le ratio est également contrôlé comme quotient des deux termes adjacents. Les deux sorties gardent leurs signes et espaces.
- Cellule 9 : `B_1` demeure une fraction exacte ; `r_5`, `r_6`, `r_7` et leur différence sont recalculés avec `Math.Log`. `// Exige :` la route `1 / AntipodalRatio(1, 1)` recalcule la borne et doit égaler `RatioBound(1)` ; les relations d'ordre comparent ensuite les rayons calculés avec `b.ToDouble()`. Aucun littéral de sortie `1/5` ne sert de contrôle. `F12` invariant ; l'exposant éventuel suit la forme C# et est réécrit seulement si la page en imprime un.
- Cellule 12 : calcul exact des deux noyaux ; seconde route de l'antipode par `P_k(-1)=(-1)^k`; contrôler `valeur_interieure < valeur_antipodale` et la courbure positive, sans contrôle contre une sortie Python.
- Cellule 15 : balayage et dichotomie déterministes, calcul de `dK/dt` en rationnels à chaque abscisse rationalisée ; `Math.Acos`, résidu et bornes intérieures calculés. `// Exige :` au point obtenu, les dérivées de Bonnet et l'identité `P'_k(t)=k(tP_k(t)-P_{k-1}(t))/(t²-1)` donnent deux résidus identiques. Formater F10 et l'exposant avec culture invariante ; l'arrondi formaté doit retrouver les deux lignes de la sortie observée.
- Exercices : les cellules 23, 25 et 27 contiennent des stubs compilables `// TODO etudiant`, rendent `null` et gardent leurs lignes imprimées. Les exercices n'ont ni solution ni test bloquant. Les explications markdown parlent d'objets C# (`Fraction`, `TruncatedKernel`, `Dictionary`, `null`), jamais de `None`, `range(`, `def `, `dict(`, ni de littéraux Python dans les commentaires.
- Formes imprimées : nombres et verdicts suivent les valeurs de la source, mais composites et booléens utilisent les formes ordinaires .NET ; aucune fonction utilitaire ne reconstruit `repr` Python. Les nombres formatés explicitement par la source conservent leur précision et leur signe.
- Identifiants : conserver les noms sources valides en C# (voir « Objet ») ; traduire seulement les autres et préciser chaque traduction dans le notebook/spec.
- Structure : mêmes 29 cellules, mêmes indices, mêmes types ; aucun ajout ou retrait. Les types/`using` vivent dans la première cellule de code ; une fonction reste dans sa cellule explicative. Zéro avertissement `CS8632`. Chaque squelette qui annote un type référence avec `?` commence explicitement par `#nullable enable` : cellules 23, 25 et 27 ; l'amorce en donne le modèle en tête de fichier.
- Liens : cellule 0 Python, ajouter le lien C# après le lien `[Jumeau Rust]` déjà mesuré. Cellule 0 du jumeau C# reprend la barre du Rust de cette page (navigation, ligne `**Jumeau Python**` sous la forme mesurée), sans modifier le Rust. Dans `README.md`, seule la ligne de parcours `| 18 |` gagne ` · [jumeau C#](ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb)` à la suite du lien Rust, dans la même ligne.
- Fiche de paire : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, `engines:` par côté (C# : `bibliothèque standard .NET seule`), `implementation_independence: independent-rewrite`; `known_differences` nomme les formes idiomatiques .NET et tout exposant scientifique réécrit.
- Le jumeau Rust est hors périmètre et ne doit pas être modifié. Rejouer intégralement le noyau `.net-csharp`, vérifier les sorties et les cellules de code, aucune comparaison « non mesurée » ; la comparaison de parité reste hors du carnet.

Dépendances mesurées : `fractions` (`Fraction`), `math` (`acos`, `log`).

---

*Base mesurée : blob source `e1255a356ff782abfa26e635ffa6b8cc5b1491cb`, introduit par le commit `086380f640c64dea9b53ad19cc90f8d42f241dc9` ; arbre du commit d'introduction `31e722e1017909f1ab6daa7210540e55d45ea242`. Les empreintes proviennent de `git rev-parse HEAD:<chemin>`, `git log --diff-filter=A` et `git rev-parse <commit>^{tree}` sur le clone en lecture seule `D:/Production/nbcoder/coursia-tapis`.*