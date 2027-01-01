[SPEC-DRAFT] ANALYSE-16-Krzyz-Coefficient-Conjecture : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb`

Spec portage C# -- ANALYSE-16-Krzyz-Coefficient-Conjecture — ANALYSE-16 : la conjecture du coefficient de Krzyż — une preuve revendiquée, un catalogue de reformulations, un lac Lean à lire (état au 16 décembre 2026) (lot C# · vllm n°45)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36404

## Objet

Jumeau C# du carnet ANALYSE-16, lecture sourcée d'une conjecture ouverte : l'extrémal et ses coefficients pour `n = 1, 2, 3`, deux conditions du catalogue de 2013 évaluées sur le modèle, trois lectures d'extraits Lean distinguées par leurs imports, une identité de convention vérifiée numériquement, puis trois exercices. La source contient 27 cellules, dont 8 de code (5, 8, 11, 12, 15, 19, 21, 23), mesurées dans le JSON du carnet : quatre témoins avec sortie (5, 8, 12, 15), une cellule de données figées avec sortie (11) et trois exercices (19, 21, 23) qui n'impriment qu'une ligne chacun et **ne définissent aucune fonction**.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-Python.ipynb` (27 cellules ; 8 de code ; 37 lignes de sortie non vides : 8 en cellule 5, 7 en cellule 8, 2 en cellule 11, 11 en cellule 12, 6 en cellule 15, 1 en chacune des cellules 19, 21 et 23).
- Jumeau Rust, modèle de portage lu cellule par cellule et présent à HEAD `dbaee2537d7416d753c74e4edf5d6aac8af37ae8` du clone lu (blob `91cc054561783640ff385e74e7117830a48c0043`) : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-Rust.ipynb` (27 cellules, mêmes indices de code).
- Cible C# à créer : `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb`.
- Noyau attendu : `.net-csharp` ; garder 27 cellules, les mêmes indices et types que la source.

La source importe `cmath` et `math` (cellule 5), bibliothèque standard seule. Côté C#, le calcul complexe se fait avec `System.Numerics.Complex` et `System.Math`, bibliothèque standard .NET seule. Les lignes `public import Mathlib.…` de la cellule 11 sont du texte Lean cité dans des chaînes : elles ne sont jamais des instructions du programme. Aucune figure, aucun tirage aléatoire, aucune lecture de fichier, aucun appel réseau, aucune mesure du temps, aucune directive de paquet.

**Une cellule du carnet est une soumission distincte du noyau** : chaque cellule de code ouvre donc par les `using` qu'elle emploie — cellule 5 : `System`, `System.Collections.Generic`, `System.Globalization`, `System.Linq`, `System.Numerics`, `System.Text` ; cellule 8 : `System`, `System.Numerics` ; cellule 11 : `System`, `System.Collections.Generic`, `System.Linq`, `System.Text` ; cellule 12 : `System`, `System.Collections.Generic`, `System.Linq` ; cellule 15 : `System`, `System.Linq`, `System.Numerics` ; cellules 19, 21 et 23 : `System`. Une directive `using` est refusée sous `dotnet-script` après du code, erreur CS1529 (mesuré le 1er janvier) ; l'amorce les rassemble donc en tête. Cette liste est celle du brouillon rejoué dans le noyau, huit cellules sans erreur.

**Ordre des opérations.** Conserver celui de la source dans la somme de Cauchy : échantillonner `j` dans l'ordre croissant ; former chaque `f(r·e^{2πij/M})` ; pour chaque `k`, sommer dans l'ordre croissant les produits `valeurs[j]·e^{-2πijk/M}`, diviser la somme par `M`, puis par `r^k`. Ne pas remplacer cette somme par une FFT, une forme fermée, une récurrence ou un regroupement ; pas de `decimal`. Les résidus des deux tables sont au niveau du bruit d'arrondi (voir plus bas), et l'ordre des opérations est la seule chose qui les tient à ce niveau.

**Les sept extraits Lean** sont recopiés au caractère près depuis la cellule 11 de la source, chacun dans un littéral brut `"""` sur trois lignes ou plus (`const string EX_… = """`, le texte, `""";`). Mesuré dans ces textes : aucun guillemet double, aucune tabulation, aucun retour chariot, aucune ligne faite d'espaces seules ; leurs longueurs en points de code sont 765, 615, 976, 364, 599, 632 et 418. `EX_ACTUAL` contient un caractère hors plan BMP (le 𝓝 de `𝓝 (f z)`, U+1D4DD), que `string.Length` compte pour deux : la longueur imprimée est un nombre de points de code, comme `len()` en Python.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# ANALYSE-16 : la conjecture du coefficient de Krzyż — une preuve revendiquée, un catalogue de reformulations, un lac Lean à lire (état au 16 décembre 2026)` | titre / navigation | Reprendre la cellule entière ; dans la ligne **Navigation**, insérer ` · [Jumeau Python](ANALYSE-16-Krzyz-Coefficient-Conjecture-Python.ipynb)` juste avant ` · Issue [#32103](https://github.com/jsboige/CoursIA/issues/32103)` : c'est la forme mesurée sur le jumeau C# fusionné ANALYSE-14b du même dossier. La ligne **Jumeau Rust** reste telle quelle. |
| 1 | `## Objectifs, prérequis et durée` | prérequis | La puce « - Python 3.10+ (bibliothèque standard seule : `cmath`, `math`) ; » devient « - C# sur le noyau `.net-csharp` (bibliothèque standard seule : `System.Numerics.Complex`, `System.Math`) ; ». Rien d'autre ne change. |
| 5 | `# Temoin 1 - l'extremal et ses coefficients, n = 1, 2, 3` | démonstration (calcul) | La culture invariante, puis `static Complex extremal_brut(int n, Complex z)`, `static Complex modele_lean(int n, Complex z)`, `static Complex[] coefficients_taylor(Func<Complex, Complex> f, int K, double r = 0.5, int M = 512)` dans l'ordre des opérations de la source, deux formatages invariants (`F10` ; notation scientifique à deux chiffres, exposant en `e` minuscule, signé, à deux chiffres), la table des trois lignes, les deux lignes de conclusion. |
| 8 | `# Temoin 2 - le modele satisfait les conditions (a) et (b) du catalogue de 2013` | démonstration (tableau) | `static (int n, double a0, double an, double a_n_sur_a0, double ecart_a, double zero_intermediaires) conditions_sur_le_modele(int n)`, la table des trois lignes (`F10`, `F4`), la ligne de la forme brute (`F4`), la ligne de conclusion. |
| 11 | `# Extraits courts et attribues du depot Mira-Cult/math au commit e2caaf6526f91908b5004162b4100c88d655324d` | données figées | `STATUTS`, dictionnaire de trois clés `"(a) conjecture"`, `"(b) catalogue"`, `"(c) preuve revendiquee"`, chacune portant `(date, piece, etat)` ; les sept chaînes `EX_STATEMENT`, `EX_CONCLUSION`, `EX_ACTUAL`, `EX_BRIDGE`, `EX_BENCHMARK`, `EX_PUBLISHED`, `EX_CLASSICAL` en `const string` et littéraux bruts ; les deux lignes de sortie. |
| 12 | `# Temoin 3 - trois lectures de la meme conclusion : structure des extraits` | démonstration (lecture de chaînes) | `static List<string> imports_du_bloc(string extrait)`, les cinq listes, les quinze contrôles de la source (cinq sur les imports, dix sur les textes), onze lignes de sortie ; les listes s'impriment par `string.Join`. |
| 15 | `# Temoin 4 - le pont Published / ClassicalInputs : conventions et signes` | démonstration (identité numérique, lecture de chaînes) | L'identité de convention sur les quatre angles et les deux points de la source, les sept contrôles de noms, six lignes de sortie. |
| 19 | `# Exercice 1 - conditions du catalogue pour un n quelconque` | exercice | Les deux commentaires de la source et `Console.WriteLine("Exercice a completer");` : rien d'autre, la source n'ouvre aucune fonction. |
| 21 | `# Exercice 2 - classer quatre affirmations parmi les trois statuts` | exercice | Les deux commentaires de la source et `Console.WriteLine("Exercice a completer");` : rien d'autre. |
| 23 | `# Exercice 3 - lire les trois lectures dans les extraits` | exercice | Les deux commentaires de la source et `Console.WriteLine("Exercice a completer");` : rien d'autre. |

Les cellules markdown sont reprises, sauf ces adaptations :

- cellule 18 : « retourne un dictionnaire à cinq clés — » devient « retourne un tuple nommé à cinq champs — » ; les cinq noms `a0`, `a_n`, `condition_a`, `condition_b`, `rotation_ok` restent, dans le même ordre.
- cellule 20 : rien à changer ; « l'une des clés de `STATUTS` » convient à un dictionnaire C#.
- cellule 22 : « retourne un dictionnaire à quatre clés booléennes : » devient « retourne un tuple nommé à quatre champs booléens : » ; les quatre noms restent.
- cellules 24 et 25 : les chiffres de résidus cités par la prose ne sont pas reproduits par une autre arithmétique que celle de l'exécution qui a produit la source (mesuré ci-dessous). En cellule 24, « avec un écart à `2/e` de `5.55e-16`, `-1.11e-16` et `5.55e-16` — la précision machine » devient « avec un écart à `2/e` de l'ordre de `1e-16` — la précision machine ». En cellule 25, réponse 1 : « avec un écart à `2/e` de `5.55e-16` (n=1), `-1.11e-16` (n=2) et `5.55e-16` (n=3) — la précision machine » devient « à la précision machine » ; réponse 2 : « et `|a_n − 2a_0| = 8.88e-16`, avec » devient « et `|a_n − 2a_0|` de l'ordre de `1e-16`, avec ». Le reste de ces deux cellules, nombres stables compris, est inchangé.

Aucun identifiant Python (`def`, `pass`, `print`, `range`, `len`) ne subsiste dans une consigne ni dans un commentaire C#. Le jumeau Rust n'est pas dans le périmètre.

Le `README.md` du dossier porte la page en ligne 36 : `| 16 | [ANALYSE-16-Krzyz-Coefficient-Conjecture-Python](ANALYSE-16-Krzyz-Coefficient-Conjecture-Python.ipynb) · [jumeau Rust](ANALYSE-16-Krzyz-Coefficient-Conjecture-Rust.ipynb) (30 min) | …` — lui ajouter, à la suite du lien Rust, ` · [jumeau C#](ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb)` ; une seule ligne touchée, rien déplacé.

## Amorce du spécifieur

Amorce exécutée par `dotnet-script` (SDK .NET 10.0.116), bibliothèque standard seule, culture invariante posée au début et imposée à chaque formatage ; puis découpée en huit cellules et rejouée dans le noyau `.net-csharp` : zéro erreur, les mêmes 37 lignes. Chaque fonction reste dans la cellule dont le texte l'explique.

### Sortie observée — la source (commitée, cellules mises bout à bout)

```text
2/e = 0.7357588823

 n |            a0 |  a_n(extremal_brut) |    |a_n| brut | a_n(modele_lean) | |a_n| - 2/e
-----------------------------------------------------------------------------------------
 1 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |    5.55e-16
 2 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |   -1.11e-16
 3 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |    5.55e-16

rotation d'entree e^{i*pi/n} : extremal_brut(n, e^{i*pi/n} z) == modele_lean(n, z), ecart < 1e-12 (n = 1, 2, 3)
|a_n(extremal_brut)| == 2/e et a0 == 1/e, ecart < 1e-12 (n = 1, 2, 3)
 n |           a0 |           an |    an/a0 |  |an - 2a0| |  max 1<=k<n |ak| | (a)   | (b)
------------------------------------------------------------------------------------------
 1 | 0.3678794412 | 0.7357588823 |   2.0000 |    8.88e-16 |         0.00e+00 |  True |  True
 2 | 0.3678794412 | 0.7357588823 |   2.0000 |    1.11e-16 |         2.61e-17 |  True |  True
 3 | 0.3678794412 | 0.7357588823 |   2.0000 |    3.33e-16 |         2.32e-16 |  True |  True

forme brute (n = 2) : a_n / a0 = -2.0000  (signe oppose)
conditions (a) et (b) verificees sur le modele pour n = 1, 2, 3
extraits figes : 765 + 615 + 976 + 364 + 599 + 632 + 418 caracteres
statuts figes : (a) conjecture, (b) catalogue, (c) preuve revendiquee
Lecture 1 - theoreme complet : Krzyz/Statement.lean + Krzyz/Conclusion.lean#L28
  imports Statement : ['public import Mathlib.Analysis.Calculus.IteratedDeriv.Lemmas', 'public import Mathlib.Analysis.SpecialFunctions.Exp']
  imports Conclusion : ['public import Krzyz.AtomicJets', 'public import Krzyz.ClassicalInputs', 'public import Krzyz.ModelTest']
  domaine strict 0 < ||f|| < 1 ; egalite ssi IsRotation ; closed_bound couvre la borne non-stricte.

Lecture 2 - enonces en series : series/Actual.lean + series/Bridge.lean
  Actual.lean importe 3 modules, tous Mathlib : ['import Mathlib.Analysis.Complex.TaylorSeries', 'import Mathlib.Analysis.Analytic.Uniqueness', 'import Mathlib.Analysis.SpecialFunctions.ExpDeriv']
  Bridge.lean importe ['import Actual', 'import Krzyz.Conclusion'] et porte strict_equiv / sharp_strict / sharp_closed.

Lecture 3 - adaptateur Formal Conjectures : benchmark/KrzyzConjecture.lean
  importe ['public import Krzyz.Conclusion'] ; en-tete Arxiv.«2611.00397».krzyz_conjecture
  borne seule, ||f|| <= 1, pas de cas d'egalite.

Toutes les verifications structurelles sur les extraits sont passees.
Identite de convention verifiee sur 4 angles x 2 points :
  (alpha z + 1)/(alpha z - 1) = -(x + z)/(x - z), alpha = 1/x, |x| = 1
Published.lean : Class (<= 1, non strict), Attainment = (1), Representation = (4) avec (alpha z + 1)/(alpha z - 1).
ClassicalInputs.lean : theorem representation ... : Published.Representation n ;
  rotation par unit_nth_root (w := -1) ; coeff n v = -coeff n f.
Conclusion.lean : classical_attainment et classical_representation portent les deux enonces.
Exercice a completer
Exercice a completer
Exercice a completer
```

### Sortie observée — l'amorce (1er janvier, même ordre)

```text
2/e = 0.7357588823

 n |            a0 |  a_n(extremal_brut) |    |a_n| brut | a_n(modele_lean) | |a_n| - 2/e
-----------------------------------------------------------------------------------------
 1 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |    5.55e-16
 2 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |   -3.33e-16
 3 |  0.3678794412 |       -0.7357588823 |  0.7357588823 |     0.7357588823 |    4.44e-16

rotation d'entree e^{i*pi/n} : extremal_brut(n, e^{i*pi/n} z) == modele_lean(n, z), ecart < 1e-12 (n = 1, 2, 3)
|a_n(extremal_brut)| == 2/e et a0 == 1/e, ecart < 1e-12 (n = 1, 2, 3)
 n |           a0 |           an |    an/a0 |  |an - 2a0| |  max 1<=k<n |ak| | (a)   | (b)
------------------------------------------------------------------------------------------
 1 | 0.3678794412 | 0.7357588823 |   2.0000 |    8.88e-16 |         0.00e+00 |  True |  True
 2 | 0.3678794412 | 0.7357588823 |   2.0000 |    1.11e-16 |         2.61e-17 |  True |  True
 3 | 0.3678794412 | 0.7357588823 |   2.0000 |    3.33e-16 |         1.79e-16 |  True |  True

forme brute (n = 2) : a_n / a0 = -2.0000  (signe oppose)
conditions (a) et (b) verificees sur le modele pour n = 1, 2, 3
extraits figes : 765 + 615 + 976 + 364 + 599 + 632 + 418 caracteres
statuts figes : (a) conjecture, (b) catalogue, (c) preuve revendiquee
Lecture 1 - theoreme complet : Krzyz/Statement.lean + Krzyz/Conclusion.lean#L28
  imports Statement : [public import Mathlib.Analysis.Calculus.IteratedDeriv.Lemmas, public import Mathlib.Analysis.SpecialFunctions.Exp]
  imports Conclusion : [public import Krzyz.AtomicJets, public import Krzyz.ClassicalInputs, public import Krzyz.ModelTest]
  domaine strict 0 < ||f|| < 1 ; egalite ssi IsRotation ; closed_bound couvre la borne non-stricte.

Lecture 2 - enonces en series : series/Actual.lean + series/Bridge.lean
  Actual.lean importe 3 modules, tous Mathlib : [import Mathlib.Analysis.Complex.TaylorSeries, import Mathlib.Analysis.Analytic.Uniqueness, import Mathlib.Analysis.SpecialFunctions.ExpDeriv]
  Bridge.lean importe [import Actual, import Krzyz.Conclusion] et porte strict_equiv / sharp_strict / sharp_closed.

Lecture 3 - adaptateur Formal Conjectures : benchmark/KrzyzConjecture.lean
  importe [public import Krzyz.Conclusion] ; en-tete Arxiv.«2611.00397».krzyz_conjecture
  borne seule, ||f|| <= 1, pas de cas d'egalite.

Toutes les verifications structurelles sur les extraits sont passees.
Identite de convention verifiee sur 4 angles x 2 points :
  (alpha z + 1)/(alpha z - 1) = -(x + z)/(x - z), alpha = 1/x, |x| = 1
Published.lean : Class (<= 1, non strict), Attainment = (1), Representation = (4) avec (alpha z + 1)/(alpha z - 1).
ClassicalInputs.lean : theorem representation ... : Published.Representation n ;
  rotation par unit_nth_root (w := -1) ; coeff n v = -coeff n f.
Conclusion.lean : classical_attainment et classical_representation portent les deux enonces.
Exercice a completer
Exercice a completer
Exercice a completer
```

Sur les 37 lignes : 29 identiques à la source, mot pour mot ; 5 lignes de listes (cellule 12) qui diffèrent par les seules apostrophes de la représentation Python — `['import Actual', …]` s'imprime `[import Actual, …]` ; 3 lignes qui diffèrent par les seuls résidus.

**Les colonnes de résidus sont du bruit d'arrondi, mesuré.** Ce sont la dernière colonne de la cellule 5 et les deux avant les verdicts de la cellule 8. La source elle-même, rejouée sur le siège (Python 3.14.3, Windows), n'y imprime pas les chiffres commités : `0.00e+00`, `0.00e+00`, `1.11e-16` en cellule 5 ; en cellule 8, `0.00e+00` et `0.00e+00`, puis `1.11e-16` et `4.87e-17`, puis `1.11e-16` et `6.53e-17`. L'amorce imprime `5.55e-16`, `-3.33e-16`, `4.44e-16` ; `8.88e-16` et `0.00e+00`, `1.11e-16` et `2.61e-17`, `3.33e-16` et `1.79e-16`. Exiger de ces colonnes un module inférieur à `1e-15` et rien de plus ; toutes les autres colonnes sont identiques à la source, au chiffre près.

**Entrée changée (mesuré)** : `M = 512` ramené à `256` dans la somme de Cauchy — côté C#, cinq lignes bougent ; côté Python, deux — et `r = 0.5` ramené à `0.25` — six lignes côté C#, cinq côté Python. Dans les deux carnets, seules les colonnes de résidus bougent, et les contrôles tiennent encore (code de retour 0).

## Acceptation

- **Équivalence mesurée** : les sorties de la source, cellule par cellule, comparées à l'exécution de l'amorce — 29 lignes sur 37 identiques ; 5 lignes de listes à la forme .NET ; 3 lignes de résidus (exigence ci-dessus). Cellules 19, 21 et 23 : une ligne chacune, identique.
- **Assertions de la source** : toutes sont portées et actives — cellule 5 : la puissance `n` de la rotation vaut `-1`, l'écart des deux formes est sous `1e-12`, le module du coefficient brut est `2/e`, le terme constant est `1/e`, pour chacun des trois `n` ; cellule 8 : le rapport vaut `2` pour chacun des trois `n` ; cellule 12 : les cinq comparaisons d'imports et les dix sur les textes, dont l'absence de `IsRotation` dans le benchmark ; cellule 15 : l'identité pour chacun des huit couples, et les sept noms.
- **Seconde route** : chaque cellule de sortie porte un commentaire `// Exige :` suivi d'un contrôle qui lève `InvalidOperationException` (`System.Diagnostics.Debug.Assert` ne contrôle rien sous `dotnet-script`). Cellule 5 : chaque coefficient imprimé est retrouvé par le développement en série entière — `exp(-1 + 2·z^n/(1 + z^n))` et `exp(-1 - 2·z^n/(1 - z^n))` développés par la récurrence `c_m = (1/m)·Σ j·h_j·c_{m-j}` — sans passer par la somme de Cauchy. Cellule 8 : les deux nombres stables de chaque ligne sont ceux de cette série, et son développement a des coefficients nuls aux ordres 1 à `n - 1`. Cellule 11 : les longueurs sont recomptées par l'encodage UTF-32, quatre octets par point de code. Cellule 12 : le mot-clé `import ` survient dans chaque extrait brut autant de fois que la liste relevée a de lignes, et `public import ` autant de fois que la liste a de lignes publiques. Cellule 15 : le membre de l'équation (4) préserve le birapport et prend en `0`, `-x` et `ix` les valeurs `-1`, `0` et `-i`, qui sont celles du membre de la note — une application de Möbius est déterminée par trois images. Aucun contrôle ne redit la formule qu'il vérifie, aucun ne compare à une constante recopiée de la sortie Python.
- **Contrôle actif** (mesuré le 1er janvier) : huit copies de l'amorce, chacune avec une seule route ou une seule assertion faussée, s'arrêtent sur le contrôle attendu — récurrence de la série faussée : 6 lignes ; rotation à la puissance `n + 1` : 6 lignes ; série de la cellule 8 doublée : 10 lignes ; longueurs lues sur un autre extrait : 17 lignes ; domaine strict devenu non strict : 17 lignes ; comptage des imports décalé de un : 17 lignes ; identité de convention écrite avec une somme : 28 lignes ; second point commun remplacé par `x` : 28 lignes. L'amorce intacte s'exécute sans erreur (code de retour 0, rien sur stderr) et imprime ses 37 lignes.
- **Sorties et idiomes** : garder les nombres de la source et leur présentation (largeurs de colonne, `F10`, `F4`, notation scientifique à exposant réécrit, culture invariante) ; listes et booléens s'affichent comme .NET les écrit, sans classe ni fonction qui imite la représentation Python.
- **Exercices** : cellules 19, 21 et 23 compilables, deux commentaires et une ligne chacune, aucune solution ni indice ajouté, aucune fonction ajoutée.
- **Structure** : 27 cellules, 8 de code, mêmes indices et types ; fonctions dans leur cellule explicative ; pas d'ajout ni retrait de cellule. Aucune annotation nullable dans le code : aucune directive `#nullable`.
- **Prose** : les sept adaptations markdown (cellules 0, 1, 18, 22, 24 et deux en 25) ont été appliquées à un brouillon complet du jumeau et passées à l'organe de claims du dépôt, comme le harnais le fait : zéro signalement nouveau ; le seul signalement, en cellule 20, est hérité de la source.
- **Culture** : poser `DefaultThreadCurrentCulture` et `DefaultThreadCurrentUICulture` sur `InvariantCulture` au début de la cellule 5 ; formatages explicites en culture invariante.
- **Périmètre et alarme** : pas de figure, hasard, lecture de fichier, réseau appelé ni mesure du temps dans les huit cellules de code ; règles d'échelle et de tolérance sans objet.
- **Fiche de paire** : `parity_level: semantic`, `bridge_verdict: SOTA-OK`, engines Python « `cmath` et `math`, bibliothèque standard » et C# « bibliothèque standard .NET seule », `implementation_independence: independent-rewrite`. Dans `known_differences`, nommer les formes .NET des listes et les colonnes de résidus.
- **Liens entrants** : ligne **Navigation** de la cellule 0 du jumeau C# et ligne 36 du `README.md` comme décrits ; sur la page Python, la même ligne **Navigation** reçoit ` · [Jumeau C#](ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb)` au même endroit ; ne pas modifier le jumeau Rust.
- **Empreintes mesurées** : blob source `40ffc421f02c858ac6339a6d666e8e6e729f0c45` ; commit d'introduction `086380f640c64dea9b53ad19cc90f8d42f241dc9` ; arbre de ce commit `31e722e1017909f1ab6daa7210540e55d45ea242`.

---

*Inventaire et sorties établis à partir du JSON du carnet source et du jumeau Rust lus cellule par cellule ; les sept extraits et les dix-sept aiguilles de texte ont été comparés au caractère près à la source ; valeurs d'identification mesurées par Git en lecture seule. La spec n'affirme pas que le jumeau C# a été créé ni que les liens entrants ont déjà été modifiés.*
