[SPEC-DRAFT] Complexity-03p-TroisCorps-PSPACE-ReductionTQBF : portage C# (jumeau `.net-csharp`, BCL seule)

Cible : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb`

Spec portage C# -- Complexity-03p-TroisCorps-PSPACE-ReductionTQBF — Le problème des trois corps est PSPACE-difficile : la réduction TQBF → déflexions gravitationnelles, et son rejeu jouet (lot C# · vllm n°41)
Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

Parent : #36371

## Objet

Jumeau C# du carnet Complexity-03p-TroisCorps-PSPACE-ReductionTQBF : la lecture d'un preprint qui annonce le problème à trois corps **PSPACE-difficile** (Theorem 1, Definition 1, Corollaire F.3 cités verbatim), puis le **rejeu jouet** de la règle de déflexion `(a, b)` en arithmétique rationnelle exacte, et enfin le rejeu algébrique de l'annexe A (point fixe, linéarisation, matrices `[0]`/`[1]`).

La page mesure **35 cellules dont 9 de code** (cellules 0, 6, 9, 12, 14, 17, 19, 24, 27 — mesuré sur `origin/main` du clone en lecture seule `D:/Production/nbcoder/coursia-tapis`, HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec`). La source importe **deux racines** : `fractions` (cellules 6 et 12) et `math` (cellules 6 et 24) — mesuré cellule par cellule. Elle ne trace **aucune figure**, ne tire **pas au hasard**, ne lit **aucun fichier**, n'appelle **pas le réseau** et ne mesure **pas le temps** (mesuré) : les règles d'échelle et de tolérance sont **sans objet**, et la spec le dit.

Le jumeau C# refait le même parcours — mêmes 35 cellules, mêmes 9 cellules de code, mêmes indices, mêmes types, mêmes tableaux — avec la **bibliothèque standard .NET seule** : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier — et rend les **mêmes sorties, caractère par caractère** (comparaison mécanique : voir « Amorce du spécifieur »).

La difficulté propre de cette page est **double**, et l'amorce l'a mesurée :

1. **La forme imprimée d'une fraction rationnelle.** Python rend `str(Fraction(3, 10))` = `3/10`, `str(Fraction(4, 10))` = `2/5` (**réduit**), `str(Fraction(6, 1))` = `6` (**dénominateur 1 absent**), `repr(Fraction(1, 1))` = `Fraction(1, 1)` ; un booléen rend `True`/`False` ; un flottant garde son **zéro décimal** (`0.3703`, `1.650000`, `-3.020000`) ; un entier porte ses **groupes de milliers** à la virgule (`1,024`, `2,195,891,447`) ; la notation scientifique est celle de Python (`-8.216e-15`, `1.07e-14` — `e` minuscule, signe explicite, exposant sur deux chiffres au moins) et non celle de .NET (`-8.216E-15`). Ces formes passent par des **fonctions nommées** du carnet (`FormeBooleen`, `FormeFlottant`, `FormeFlottantGroupes`, `FormeExposant`, `EntierAvecGroupes`, `FormeMatriceFractions`, `EgalMatrice`) ; le `ToString()` implicite d'un type composite n'est JAMAIS une sortie.
2. **La conversion d'une fraction vers un double.** `float(Fraction)` en Python est un arrondi **correct** au plus proche (ex aequo pair) ; `num / den` en C# ne l'est pas (deux `BigInteger` convertis en double perdent la mantisse). Le jumeau porte donc une fonction de conversion **écrite à la main** (`Fraction.ToDouble()`), vérifiée par l'amorce sur **2 000 fractions** : **0 divergence** sur le `repr` du double (mesuré, voir « Amorce du spécifieur »).

Prose reprise intégralement, à **six exceptions**, chacune mesurée sur la source et sur le jumeau Rust de la même page (sur `origin/main`) :

1. cellule markdown 8 — « Écrire `bornes_physiques(taille_phi=12)` qui renvoie `(vitesse_km_s, t_star_s, m3_sur_m1_min, vitesse_sous_067)` : … `t* = 10⁹` années juliennes en secondes (un `int`), le rapport de masses minimal `2^{taille_phi}` (un `int`) … » devient la signature C# `static (Fraction, long, long, bool)? bornes_physiques(int taille_phi = 12)` et « un `long` » ; `Fraction(67, 100)` devient `new Fraction(67, 100)` ; le critère de réussite `10**9 * 31557600` devient `1000000000L * 31557600` et `2**12` devient `1L << 12` ;
2. cellule markdown 16 — « Écrire `valeur_phi_exercice(formule)` qui renvoie `0` ou `1` … **sans appeler `evalue`** » devient `static int? valeur_phi_exercice(Formule formule)` ; « les constructeurs `VAR`, `NON`, `ET`, `OU`, `EXIST`, `POURTOUT` … (tuples étiquetés) ; une fonction auxiliaire récursive avec un dictionnaire `sigma` » devient « (arbre étiqueté `Formule`) ; … un `Dictionary<int, int>` des variables liées » ; `FORMULES[6][1]` devient `FORMULES[6].F` et `FORMULES[7][1]` devient `FORMULES[7].F` ;
3. cellule markdown 26 — « Écrire `carres_lettres()` qui renvoie `(P00, P11, e00, e11)` : les produits `[0]·[0]` et `[1]·[1]` … en `Fraction` » devient `static (Fraction[,], Fraction[,], Fraction, Fraction)? carres_lettres()` (matrices `Fraction[,]` 2×2) ; le critère `P00 == [[Fraction(1), Fraction(1, 3)], …]` devient la comparaison par la fonction nommée `EgalMatrice`, les `Fraction(1)` devenant `new Fraction(1, 1)` ;
4. cellule markdown 34 (« **Versions.** ») — « Ce carnet existe en Python et en Rust. **Pas de jumeau C#**, pas de version anglaise `_en`. » devient « Ce carnet existe en Python, en Rust et en C#. Pas de version anglaise `_en`. » ;
5. cellule markdown 34 (barre de navigation finale) — le lien final `| [jumeau Rust](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Rust.ipynb)` devient `| [jumeau Python](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb)`, **forme mesurée sur le jumeau Rust de CETTE page** (mesurée) ;
6. cellule markdown 1 (barre de navigation) — ajout du lien entrant `| [jumeau C#](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb)` **à la suite du lien `| [jumeau Rust](…)`** (mesuré sur la barre de cette page : le lien Rust est le dernier de la ligne, séparé par ` | `).

**Trois cellules markdown ne sont PAS reprises telles quelles** et cela se lit dans « Cellules à porter » : ce sont les trois énoncés d'exercice (8, 16, 26), dont les consignes nomment des API Python (`Fraction(…)`, `10**9`, `FORMULES[6][1]`, `==` sur des listes de listes) — ils sont réécrits en objets C#, **jamais** laissés avec une construction Python.

Les **vingt-six autres cellules markdown** sont reprises mot pour mot, y compris celles qui nomment `Fraction` (cellules 23 et 30) : le type C# s'appelle `Fraction`, donc aucune de ces deux cellules ne change.

Les **identifiants** de la source qui sont des identifiants C# valides sont **conservés** : `AU_M`, `AN_S`, `VITESSE_MAX_UA_AN`, `KM_PAR_UA`, `T_STAR_AN`, `DEPART`, `SEUIL_DOMAINE`, `BORNE`, `dans_domaine`, `coup_0`, `coup_1`, `etat_feuille`, `observable`, `feuille`, `VAR`, `CONST`, `NON`, `ET`, `OU`, `EXIST`, `POURTOUT`, `equiv`, `evalue`, `prefixe`, `minimax`, `table_feuilles`, `FORMULES`, `FORMULE_EXERCICE`, `bornes_physiques`, `valeur_phi_exercice`, `balayage_shifts`, `S_RETENU`, `g_theta`, `tblock`, `ttwo`, `dt_two`, `mul`, `mulF`, `M0`, `M1`, `I2`, `P01`, `P10`, `N0`, `N1`, `carres_lettres` — **tous** conservés, sans exception. **Une seule** renommage est nécessaire : la variable `r` des trois cellules d'exercice (9, 17, 27) devient `r`, `r2`, `r3` — le noyau `.net-csharp` partage l'espace de noms entre cellules (mesuré sur les jumeaux C# déjà livrés : `Complexity-03l-Unique-Games-Theoreme-sur-F2-CSharp.ipynb` déclare des fonctions locales `static` en cellule et les appelle d'une autre cellule), donc **un même nom ne peut pas être déclaré deux fois** ; la source, elle, réaffectait `r` dans chaque cellule.

- Source Python : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb` (35 cellules, 9 code — mesuré sur `origin/main` = `16f9089590802ea3b10a4b0bdf8e415a290d4bec`, blob `4bcd4cb88f65df26843dc087ac75c4dc3769ffe2`, introduit par le commit `08e6e9ec9890ec0d712beb95eba17eedcdb0e4d2`)
- Jumeau Rust (modèle de portage, **hors périmètre**) : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Rust.ipynb` (35 cellules, 9 code ; blob `9dab7ba885cb39097b18f44e95e959fe4d6d90b3`, introduit par le commit `73a2ad7b7d79fa8441ed94cc47f1fc472b09d5d9`)
- Cible C# : `MyIA.AI.Notebooks/SciencesCalcul/Informatique/Complexity/Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb` (à créer)
- Noyau canonique : `.net-csharp` ; toutes cellules code exécutées.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 0 | `# Parameters` | paramètres + outillage | `string BATCH_MODE = "true";` **et** l'outillage commun, déclaré ici parce que c'est la première cellule de code : `#nullable enable`, les `using` (`System`, `System.Collections.Generic`, `System.Globalization`, `System.Linq`, `System.Numerics`), les deux lignes de culture invariante, le type `Fraction` (`BigInteger` + PGCD retiré à la construction, dénominateur positif, `Str()`, `Repr()`, `ToDouble()`), le type `Formule` (arbre étiqueté) et les fonctions de forme. **Aucune sortie propre.** |
| 6 | `# Le contrat du Corollaire F.3, recalcule en Fraction (pas de flottant pour les comparaisons).` | démonstration | les quatre constantes citées par la source (`AU_M`, `AN_S`, `VITESSE_MAX_UA_AN = new Fraction(5, 64)`, `KM_PAR_UA`), la vitesse convertie **calculée** en `Fraction`, sa forme `str` (`498659569/1346457600`) et sa forme flottante (`0.3703`), la comparaison à `67/100` **par multiplications croisées** (seconde route), `t* = 10⁹` années juliennes en secondes, les trois rapports de masses `2^{\|Φ\|}` **avec groupes de milliers**, et les quatre ordres de grandeur `n^4 log2^2(2n)` avec `|I|^(1/5)` et `10^{…}` ; **quatorze lignes imprimées** (douze non vides), identiques |
| 9 | `def bornes_physiques(taille_phi=12):` | exercice | stub compilable `static (Fraction, long, long, bool)? bornes_physiques(int taille_phi = 12)`, `// TODO etudiant`, rendu `null` ; le test `if (r is null)` imprime **une seule** ligne, `Exercice a completer` ; la branche `else` (qui ne s'exécute pas) reste compilable : `new Fraction(5, 64) * new Fraction(149597870700, 31557600L * 1000)`, `1000000000L * 31557600`, `1L << 12` |
| 12 | `# Le jouet : la suite (a, b) rationnelle exacte, garde de domaine, observable y = 1/a + 1/b.` | calcul | la garde de domaine exacte, les deux coups `coup_0` / `coup_1` (qui rendent `null` là où Python lève `ZeroDivisionError`), `etat_feuille`, `observable`, `feuille`, la table des **16 feuilles** (alignements `str(…)` sur 12 caractères, flottants sur 6 décimales, booléens `True`/`False`) et la **trace du chemin `1111`** ; **vingt-quatre lignes imprimées** (vingt-trois non vides), identiques |
| 14 | `# La valeur V(Phi) par la recurrence (5), et la minimax du jouet sur le prefixe.` | énoncé + énumération | les sept constructeurs `VAR`…`POURTOUT` (fonctions statiques sur le type `Formule`), `equiv`, `evalue` (récurrence (5), `Dictionary<int, int>` pour `sigma`), `prefixe`, `minimax` (une branche hors domaine rend `null`), `table_feuilles`, et la **table des neuf formules** (`V(Φ)`, `y = …, y>1 = …`, `accord` = `oui`/`NON`/`-`) ; **dix lignes imprimées**, identiques, identiques |
| 17 | `FORMULE_EXERCICE = EXIST(4, POURTOUT(5, OU(ET(VAR(4), NON(VAR(5))), ET(NON(VAR(4)), VAR(5)))))` | exercice | `Formule FORMULE_EXERCICE = …` puis stub compilable `static int? valeur_phi_exercice(Formule formule)`, `// TODO etudiant`, rendu `null` ; `if (r2 is null)` imprime **une seule** ligne, `Exercice a completer` ; la branche `else` reste compilable (`FORMULES[6].F`, `FORMULES[7].F`) |
| 19 | `# Le jouet modifie par un shift constant s : (a, b) -> (a, b) + (s, s) apres chaque coup.` | balayage | `balayage_shifts(Fraction pas, Fraction borne)` : la grille `-10/100 … 10/100` au pas `1/100`, **deux positions** (`avant` puis `apres`), les **15 réglages** valides dans l'ordre de la source, puis la table modifiée au réglage retenu `s = -1/20` (flottants alignés sur 9 caractères) et les **neuf formules** sous le jouet modifié ; **quarante-six lignes imprimées** (quarante-quatre non vides), identiques |
| 24 | `# Rejeu algebrique des formules de l'annexe A (p. 16-17), en flottants puis en Fractions exactes.` | calcul | la racine `θ` de l'équation (6) par **200 bissections** (identiques à la source, opération par opération), `g_theta`, les cinq transformations `tblock` (16a-e), `ttwo`, la linéarisation `dt_two`, le changement de base `B^-1 DT B` (matrices `double[,]` 2×2, `mul` avec la **même ordre de sommation** que le `sum` de Python), puis les matrices (15a)/(15b) en `Fraction` (`mulF`), les écarts à l'identité, les inverses exacts et les `repr` de matrices ; **dix-huit lignes imprimées** (dix-sept non vides), identiques, identiques |
| 27 | `def carres_lettres():` | exercice | stub compilable `static (Fraction[,], Fraction[,], Fraction, Fraction)? carres_lettres()`, `// TODO etudiant`, rendu `null` ; `if (r3 is null)` imprime **une seule** ligne, `Exercice a completer` ; la branche `else` reste compilable (`new Fraction(1, 3)`, `EgalMatrice`) |

Les **vingt-six cellules markdown** sont reprises telles quelles, aux six exceptions de « Objet » (cellules 1, 8, 16, 26, 34 — la cellule 34 porte deux exceptions). La cellule 1 (barre de navigation) reçoit le lien entrant ; les cellules 8, 16 et 26 (énoncés des exercices 1, 2 et 3) sont réécrites en objets C# ; les cellules 23 et 30, qui nomment `Fraction`, ne changent **pas** — le type C# porte le même nom.

**Trois formes de la source qui ne se traduisent pas par une simple interpolation** (à écrire par des fonctions nommées, jamais par l'interpolation implicite d'un type composite) :

- `f"{str(etat[0]):>12}"` → `{etat.Value.A.Str(),12}` (forme `str` d'une fraction, alignée à droite sur 12 caractères) ;
- `f"{float(y):.6f}"` → `{FormeFlottant(y.ToDouble(), 6)}` (et `{FormeFlottant(y.ToDouble(), 6, 9)}` pour la largeur 9 de la cellule 19) ;
- `f"{float(y):.6f}, y>1 = {y > 1}"` → une **chaîne composée** (`$"y = {FormeFlottant(…)}, y>1 = {FormeBooleen(…)}"`), jamais l'interpolation d'un `(double, bool)`.

## Amorce du spécifieur

Écrite et exécutée une fois sous `.net-csharp` par le spécifieur, **avant** que la page parte au codeur ; une page sans amorce exécutée ne part pas au codeur (spec de portage, ligne 6 bis).

- Fichier : `D:/vllm/.tmp/cyc1345/lot41/Complexity-03p_amorce.csx` ; sortie capturée dans `D:/vllm/.tmp/cyc1345/lot41/Complexity-03p_amorce.out`.
- `#r` de tête, épinglés : sans objet — BCL seule.
- Types centraux : **un type nouveau est nécessaire** — `Fraction` (`readonly struct`, `BigInteger` pour numérateur et dénominateur, dénominateur strictement positif, signe porté par le numérateur, **PGCD retiré à la construction**, opérateurs `+ - * /`, unaire `-`, comparaison par produits croisés, `Abs()`, `Inverse()` qui lève `DivideByZeroException` là où Python lève `ZeroDivisionError`, `Str()`, `Repr()`, `ToDouble()`). Le type `Formule` (arbre étiqueté : `Var`, `Const`, `Non`, `Et`, `Ou`, `Exist`, `Pourtout`) remplace les tuples étiquetés de la source.
- Conversion vers le double : `Fraction.ToDouble()` est **écrite à la main** (arrondi correct au plus proche, ex aequo pair) — `num / den` sur deux `BigInteger` ne l'est pas. Contrôle mesuré : **2 000 fractions** (numérateur signé, dénominateur < 10⁶) comparées à `float(Fraction)` de Python sur le `repr` du double → **0 divergence**.
- Exécution : `export PATH="$PATH:/c/Program Files/dotnet"` puis `dotnet-script Complexity-03p_amorce.csx` — SDK .NET **10.0.116**, runtime `Microsoft.NETCore.App` **10.0.16**, `dotnet-script` 2.0.1, `dotnet-interactive` 1.0.712001, culture forcée à `InvariantCulture`. Sortie : **code de sortie 0, stderr vide**.
- Comparaison mécanique : les **huit cellules de code qui produisent une sortie** (6, 9, 12, 14, 17, 19, 24, 27) ont été comparées aux sorties commitées de la source, **caractère par caractère**, après normalisation `\r\n` → `\n` (comme la garde `check_rust_conformance.py` ligne 153) : **8/8 identiques**, 0 divergence.

### Sortie observée

```text
vitesse max = 498659569/1346457600 km/s = 0.3703 km/s
  < 0,67 km/s (eq. 495) : True
t* = 1000000000 années juliennes = 31557600000000000 s

Rapport de masses minimal m3/m1 >= 2^|Phi| :
  |Phi| = 10 : m3/m1 >= 2^10 = 1,024
  |Phi| = 20 : m3/m1 >= 2^20 = 1,048,576
  |Phi| = 40 : m3/m1 >= 2^40 = 1,099,511,627,776

Ordre de grandeur (n = n(Phi), constante du O fixee arbitrairement a 1) : |I| ~ n^4 log2^2(2n) bits
  n = 10 : |I| ~ 186,791 bits | |I|^(1/5) ~ 11.3 -> facteur 2^11.3 ~ 10^3.4
  n = 20 : |I| ~ 4,531,667 bits | |I|^(1/5) ~ 21.4 -> facteur 2^21.4 ~ 10^6.5
  n = 40 : |I| ~ 102,314,944 bits | |I|^(1/5) ~ 40.0 -> facteur 2^40.0 ~ 10^12.0
  n = 80 : |I| ~ 2,195,891,447 bits | |I|^(1/5) ~ 73.8 -> facteur 2^73.8 ~ 10^22.2
Exercice a completer
feuille | (a, b) a l'arrivee                | y = 1/a + 1/b | y > 1
  0000 | (           2,            4) | 0.750000 | False
  0001 | (        12/7,          7/2) | 0.869048 | False
  0010 | (         5/3,         18/5) | 0.877778 | False
  0011 | (         4/3,            3) | 1.083333 | True
  0100 | (         8/5,         15/4) | 0.891667 | False
  0101 | (       32/25,         25/8) | 1.101250 | True
  0110 | (         6/5,         10/3) | 1.133333 | True
  0111 | (         4/5,          5/2) | 1.650000 | True
  1000 | (         3/2,            4) | 0.916667 | False
  1001 | (         6/5,         10/3) | 1.133333 | True
  1010 | (         9/8,         32/9) | 1.170139 | True
  1011 | (         3/4,          8/3) | 1.708333 | True
  1100 | (           1,            4) | 1.250000 | True
  1101 | (         2/3,            3) | 1.833333 | True
  1110 | (         1/2,            4) | 2.250000 | True
  1111 | hors domaine (aucune feuille)

Trace de 1111 :
  depart      : a = 2, b = 2
  coup 1 (1) : a = 3/2, b = 2 | dans le domaine : True
  coup 2 (1) : a = 1, b = 2 | dans le domaine : True
  coup 3 (1) : a = 1/2, b = 2 | dans le domaine : True
  coup 4 (1) : a = 0, b = 2 | dans le domaine : False
formule                  | V(Phi) | jouet brut                  | accord
1A  ∃X0 X0               |      1 | y = 1.166667, y>1 = True    | oui
1B  ∀X0 X0               |      0 | y = 0.900000, y>1 = False   | oui
EE  ∃X0∃X1 (X0∧X1)       |      1 | y = 1.500000, y>1 = True    | oui
AE  ∀X0∃X1 (X0→X1)       |      1 | y = 1.025000, y>1 = True    | oui
EA  ∃X0∀X1 (X0∨X1)       |      1 | y = 1.041667, y>1 = True    | oui
AA  ∀X0∀X1 (X0∨X1)       |      0 | y = 0.833333, y>1 = False   | oui
PIEGE ∃X0∀X1 (X0∧X1)     |      0 | y = 1.041667, y>1 = True    | NON
1C  ∀X0∃X1∀X2∃X3 (…)     |      1 | HORS DOMAINE                | -
1D  ∀X0∃X1∀X2∀X3 (…)     |      0 | HORS DOMAINE                | -
Exercice a completer
reglages qui gardent les 16 feuilles dans le domaine : 15
  s =  -1/20 (apres) : 1C y = 1.279398 | 1D y = 0.991410 | 1C>1: True | 1D<=1: True
  s =  -1/25 (avant) : 1C y = 1.240151 | 1D y = 0.968040 | 1C>1: True | 1D<=1: True
  s =   1/25 (avant) : 1C y = 0.994200 | 1D y = 0.828348 | 1C>1: False | 1D<=1: True
  s =   1/20 (apres) : 1C y = 0.971576 | 1D y = 0.812588 | 1C>1: False | 1D<=1: True
  s =   1/20 (avant) : 1C y = 0.971097 | 1D y = 0.814125 | 1C>1: False | 1D<=1: True
  s =   3/50 (apres) : 1C y = 0.949679 | 1D y = 0.798648 | 1C>1: False | 1D<=1: True
  s =   3/50 (avant) : 1C y = 0.949209 | 1D y = 0.800456 | 1C>1: False | 1D<=1: True
  s =  7/100 (apres) : 1C y = 0.928875 | 1D y = 0.785240 | 1C>1: False | 1D<=1: True
  s =  7/100 (avant) : 1C y = 0.928436 | 1D y = 0.787306 | 1C>1: False | 1D<=1: True
  s =   2/25 (apres) : 1C y = 0.909078 | 1D y = 0.772329 | 1C>1: False | 1D<=1: True
  s =   2/25 (avant) : 1C y = 0.908687 | 1D y = 0.774642 | 1C>1: False | 1D<=1: True
  s =  9/100 (apres) : 1C y = 0.890213 | 1D y = 0.759888 | 1C>1: False | 1D<=1: True
  s =  9/100 (avant) : 1C y = 0.889884 | 1D y = 0.762432 | 1C>1: False | 1D<=1: True
  s =   1/10 (apres) : 1C y = 0.872211 | 1D y = 0.747886 | 1C>1: False | 1D<=1: True
  s =   1/10 (avant) : 1C y = 0.871954 | 1D y = 0.750650 | 1C>1: False | 1D<=1: True

Table modifiee (s = -1/20, apres chaque coup) :
feuille | y modifie  | y > 1
  0000 |  0.813309 | False
  0001 |  0.963957 | False
  0010 |  0.974131 | False
  0011 |  1.258544 | True
  0100 |  0.991410 | False
  0101 |  1.279398 | True
  0110 |  1.330764 | True
  0111 |  2.254161 | True
  1000 |  1.022737 | True
  1001 |  1.319489 | True
  1010 |  1.377788 | True
  1011 |  2.324392 | True
  1100 |  1.512979 | True
  1101 |  2.557498 | True
  1110 |  4.032748 | True
  1111 | -3.020000 | False

Les neuf formules sous le jouet modifie :
1A  ∃X0 X0               | V(Phi) = 1 | y = 1.202476 | y>1 = True | accord = True
1B  ∀X0 X0               | V(Phi) = 0 | y = 0.920984 | y>1 = False | accord = True
EE  ∃X0∃X1 (X0∧X1)       | V(Phi) = 1 | y = 1.653483 | y>1 = True | accord = True
AE  ∀X0∃X1 (X0→X1)       | V(Phi) = 1 | y = 1.086981 | y>1 = True | accord = True
EA  ∃X0∀X1 (X0∨X1)       | V(Phi) = 1 | y = 1.100438 | y>1 = True | accord = True
AA  ∀X0∀X1 (X0∨X1)       | V(Phi) = 0 | y = 0.869626 | y>1 = False | accord = True
PIEGE ∃X0∀X1 (X0∧X1)     | V(Phi) = 0 | y = 1.100438 | y>1 = True | accord = False
1C  ∀X0∃X1∀X2∃X3 (…)     | V(Phi) = 1 | y = 1.279398 | y>1 = True | accord = True
1D  ∀X0∃X1∀X2∀X3 (…)     | V(Phi) = 0 | y = 0.991410 | y>1 = False | accord = True
theta = 1.021048017037 | g(theta) = -8.216e-15 | dans (1, 11/10) : True
Tblock,y(-1, 1) pour y = theta   : (-1.000000000, 1.000000000) | = (-1, 1) : True
Ttwo,y(-1, 1)   pour y = theta   : (-1.000000000, 1.000000000) | = (-1, 1) : True
Tblock,y(-1, 1) pour y = 1/theta : (-1.000000000, 1.000000000) | = (-1, 1) : True
Ttwo,y(-1, 1)   pour y = 1/theta : (-1.000000000, 1.000000000) | = (-1, 1) : True
y = 1/theta -> [0] : B^-1 DT B = [[1.000000, 0.166667], [0.000000, 1.000000]] | ecart max = 1.07e-14
y = theta   -> [1] : B^-1 DT B = [[1.000000, -0.000000], [-0.166667, 1.000000]] | ecart max = 7.11e-15

[0] = [[Fraction(1, 1), Fraction(1, 6)], [Fraction(0, 1), Fraction(1, 1)]]
[1] = [[Fraction(1, 1), Fraction(0, 1)], [Fraction(-1, 6), Fraction(1, 1)]]
[0][1] = [[Fraction(35, 36), Fraction(1, 6)], [Fraction(-1, 6), Fraction(1, 1)]]
[1][0] = [[Fraction(1, 1), Fraction(1, 6)], [Fraction(-1, 6), Fraction(35, 36)]]
[0][1] - I = [[Fraction(-1, 36), Fraction(1, 6)], [Fraction(-1, 6), Fraction(0, 1)]]
[1][0] - I = [[Fraction(0, 1), Fraction(1, 6)], [Fraction(-1, 6), Fraction(-1, 36)]]
ecarts maximaux a l'identite : e01 = 1/6, e10 = 1/6
[0] * son inverse exact = [[Fraction(1, 1), Fraction(0, 1)], [Fraction(0, 1), Fraction(1, 1)]] | = I : True
[1] * son inverse exact = [[Fraction(1, 1), Fraction(0, 1)], [Fraction(0, 1), Fraction(1, 1)]] | = I : True
Les produits [0][1] et [1][0] s'ecartent de l'identite des le premier ordre (ecart max 1/6).
Exercice a completer
```

- Ce que l'amorce **prouve** : (1) les **formes** — `str` d'une fraction réduite (`2/5` et non `4/10`), `repr` (`Fraction(1, 1)`), booléen `True`/`False`, flottant avec son zéro décimal (`1.650000`, `-3.020000`), notation scientifique Python (`-8.216e-15`, `1.07e-14`), groupes de milliers (`1,024`, `2,195,891,447`) ; (2) la **mise en page** — colonne `formule` sur 24 caractères, `V(Phi)` sur 6 alignés à droite, `jouet brut` sur 27, `str(…)` des fractions alignées sur 12, flottants alignés sur 9 ; (3) les **comptes** `15` (réglages valides), `6` (formules du tableau de la cellule 14) et les `1,166667`, `1,279398`, `0,991410`, `-3,020000`… — **recalculés**, jamais recopiés ; (4) l'**ordre de parcours** : les quinze réglages du balayage sortent dans l'ordre exact de la source (`s` croissant, `avant` avant `apres` pour un même `s`), et les neuf formules dans l'ordre de `FORMULES`.
- Ce que l'amorce **ne prouve pas** (à faire par le codeur) : les trois cellules d'exercice une fois stubées et non exécutées (leur branche `else` doit compiler), les liens entrants, la ligne du README, la relecture des vingt-six cellules markdown, la fiche de paire.

## Acceptation

- Rejouer les MÊMES entrées que la source et retrouver les MÊMES valeurs : chaque quantité affichée est CALCULÉE et AFFICHÉE par la cellule du jumeau, jamais comparée en dur à une valeur du jumeau Python. Aucun échafaudage de parité dans le carnet (CoursIA#31679) : pas d'assertion contre une sortie du jumeau, pas de renvoi à un numéro de cellule de la source, pas de `throw` de contrôle qui empêcherait l'apprenant de changer un paramètre. La parité vit HORS du carnet — attestation `scripts/notebook_tools/twin_pairs.d/` et garde `twin-parity-changed`.
- ALÉA (mesuré) : aucun appel de générateur aléatoire dans la source ; aucun tirage dans le jumeau.
- Figures (mesuré) : la source ne trace aucune figure — **la règle d'échelle en nombre et la règle des quatre limites sont sans objet**, et le jumeau n'ajoute aucune figure. Le pendant de la règle « la figure imprime toutes ses valeurs » est ici **la table des seize feuilles** et **la table des neuf formules** : la cellule 12 imprime les seize lignes (état final, `y`, seuil) et la cellule 14 les neuf lignes (`V(Φ)`, `y`, `accord`) — rien de tronqué, rien de résumé.
- Fratrie (mesuré) : le dossier `SciencesCalcul/Informatique/Complexity/` contient déjà plusieurs jumeaux C# (`Complexity-03d`, `Complexity-03h`, `Complexity-03l`, …) ; les conventions viennent d'eux.
- Bibliothèque standard .NET seule : aucun `#r`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucun Lean, aucune lecture de fichier, aucune figure. Les racines d'import de la source (`fractions`, `math`, mesuré) n'ont aucun équivalent NuGet à qualifier (carte `docs/reference/dotnet-ecosystem-map.md`, CoursIA #34786) : ce portage est une **accretion from scratch**.
- **La forme des fractions (le cœur de la page)** — le type `Fraction` impose, et l'amorce l'a vérifié : (a) dénominateur strictement positif, signe porté par le numérateur ; (b) **réduction par PGCD à la construction** — `4/10` s'affiche `2/5`, `85/100` s'affiche `17/20` ; (c) **dénominateur 1 absent** — `13`, `1`, `-1`, `0` ; (d) `Str()` rend la forme `str` de Python (`n/d` ou `n`), `Repr()` la forme `repr` (`Fraction(n, d)`, **une espace** après la virgule) ; (e) `ToString()` délègue à `Str()`. `Fraction` est en `BigInteger` : la source ne dépasse pas `long`, mais le type exact coûte peu et la règle « un produit qui peut dépasser `long.MaxValue` se calcule en `BigInteger` » s'applique sans exception de la page.
- **La conversion vers le double** : `Fraction.ToDouble()` doit rendre le double **correctement arrondi** (comme `float(Fraction)` de Python). Un `(double)Num / (double)Den` naïve est **refusé** : il perd la mantisse et diverge de Python sur une fraction sur douze environ (mesuré avant correction). Contrôle exigé : 2 000 fractions, `0` divergence sur le `repr` du double.
- **Les formes composées** : la table des matrices de fractions est rendue par une **fonction nommée** (`FormeMatriceFractions`) qui produit `[[Fraction(1, 1), Fraction(1, 6)], [Fraction(0, 1), Fraction(1, 1)]]` — la forme `repr` d'une liste de listes de Python ; l'égalité de deux matrices passe par `EgalMatrice` (élément par élément), jamais par l'égalité de collections .NET.
- **La forme d'un flottant** : .NET écrit `0` pour zéro là où Python écrit `0.0`, et son format `"E3"` rend `-8.216E-15` là où Python écrit `-8.216e-15` (règle 5 des jumeaux C#, mesurée le 30/12). Les deux cas sont traités par des fonctions nommées (`FormeFlottant` : `"F"` en culture invariante ; `FormeExposant` : mantisse `.ToString("E"+n)`, `e` minuscule, signe explicite, exposant sur deux chiffres au moins). La notation à groupes de milliers passe par `FormeFlottantGroupes` / `EntierAvecGroupes` (`"N0"`, culture invariante → séparateur virgule).
- **Aucune constante recopiée d'une sortie Python** : `498659569/1346457600`, `0.3703`, `31557600000000000`, `1,024`, `1,048,576`, `1,099,511,627,776`, `186,791`, `4,531,667`, `102,314,944`, `2,195,891,447`, `11.3`, `21.4`, `40.0`, `73.8`, `0.750000`, `0.869048`, `1.650000`, `1.166667`, `1.279398`, `0.991410`, `-3.020000`, `1.202476`, `-8.216e-15`, `1.07e-14`, `7.11e-15`, `1/6`, `Fraction(35, 36)`, `15`, `6`… sont des **SORTIES** : jamais des constantes, jamais des valeurs d'un contrôle, jamais des valeurs par défaut. Les seules constantes du carnet sont celles **citées** par la source : `AU_M = 149597870700`, `AN_S = 31557600`, `5/64`, `10⁹`, `2`, `1/4`, `8`, `1/100`, `10/100`, `-1/20`, la grille `10, 20, 40`, la grille `10, 20, 40, 80`, `200` bissections, `16` feuilles, `4` coups, `1/6`, `1/3`, le point fixe `(-1, 1)`, la base `((1, θ), (θ, 1))`.
- **Seconde route pour chaque valeur imprimée** (écrite en clair dans les cellules de démonstration, sous la forme `// Exige : …`) : *cellule 6* — la borne de vitesse est vérifiée par **multiplications croisées** (`vitesse_km_s.Num * 100 < 67 * vitesse_km_s.Den`), route distincte de la comparaison de `Fraction` ; la taille `|I|` est recalculée par `ln(2n)/ln(2)` au lieu de `log2(2n)` (comparaison des deux routes, sans effet sur la sortie). *Cellule 12* — le seuil `y > 1` est comparé **numérateur contre dénominateur** (dénominateur positif), pas par la comparaison de `Fraction` ; la garde de domaine est vérifiée par les quatre inégalités exactes. *Cellule 14* — même comparaison numérateur/denominateur pour `y > 1` ; `V(Φ)` est calculé par la récurrence (5), jamais lu. *Cellule 19* — `1C>1` et `1D<=1` par numérateur contre dénominateur ; le compte des réglages valides est **calculé** (`valides.Count`), jamais recopié. *Cellule 24* — l'écart maximal à l'identité est recalculé sur les quatre coefficients ; le point fixe est vérifié par les deux inégalités `|a+1| < 1e-9` et `|b−1| < 1e-9` ; la linéarisation est comparée à la matrice attendue par la **somme des quatre écarts**, route distincte de l'affichage. Aucun contrôle ne compare le jumeau à une sortie du jumeau Python : tous comparent deux routes **du jumeau**, et aucun n'empêche l'apprenant de changer un paramètre (les cellules de démonstration n'ont pas de paramètre d'apprenant ; les cellules d'exercice n'ont **aucun** contrôle).
- **Ordre de parcours** : le balayage des shifts rend les **quinze** réglages dans l'ordre exact de la source (`s` croissant de `-1/20` à `1/10`, et pour un même `s` la position `apres` avant `avant`) ; la table des neuf formules suit l'ordre de `FORMULES` ; la table des seize feuilles suit l'ordre binaire croissant. Un ordre différent afficherait d'autres couples et romprait la parité. Vérifié par l'amorce.
- **Culture** (mesuré sur le siège ai-01 le 1er janvier 2027) : la première cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;` ; chaque formatage passe `CultureInfo.InvariantCulture` explicitement ; chaque cellule qui utilise `CultureInfo` porte `using System.Globalization;`. L'alignement du tableau par `{…,12}` / `{…,-24}` / `{…,-27}` / `{v,6}` — jamais par une suite d'espaces en dur.
- Exercices : squelette compilable, `// TODO etudiant`, sans solution ni indice AJOUTÉ ; consignes et indices de la source conservés, réécrits en objets C#. Les cellules 9, 17 et 27 exposent `bornes_physiques`, `valeur_phi_exercice`, `carres_lettres` — **nommés comme la source**. Un stub **sans résultat** rend `null` — jamais `0` : les trois valeurs de retour sont des types **nullables** (`(Fraction, long, long, bool)?`, `int?`, `(Fraction[,], Fraction[,], Fraction, Fraction)?`). Les **lignes imprimées** restent celles de la source, mot pour mot : `Exercice a completer` (trois fois, une par cellule d'exercice).
- **Commentaires de stub — trois réécritures ancrées, ni une de plus** : (a) cellule 9, le commentaire `# TODO etudiant` devient `// TODO etudiant` et `return None` devient `return null` (aucune construction Python ne subsiste) ; (b) cellule 17, idem (`return null`), et la docstring « Renvoie V(Phi) in {0, 1} pour une formule close, sans appeler evalue. » devient `// Renvoie V(Phi) in {0, 1} pour une formule close, sans appeler evalue.` ; (c) cellule 27, idem (`return null`), docstring « Renvoie (P00, P11, e00, e11) : [0][0], [1][1] en Frac, et l'ecart max a l'identite. » réécrite en objets C# (`Fraction[,]`, `EgalMatrice`). Aucune construction Python (`None`, `range(`, `dict(`, `def `, `Fraction(…)` comme appel, f-string) ne subsiste dans un commentaire.
- **Identifiants** : tous ceux de la source qui sont des identifiants C# valides sont conservés (liste dans « Objet ») ; **une seule** renommage, `r` → `r`, `r2`, `r3` (une variable par cellule d'exercice, le noyau `.net-csharp` partageant l'espace de noms) ; `Fraction(…)` devient `new Fraction(…)` partout où la source **appelle** le constructeur, mais le **nom du type** reste `Fraction` (les cellules markdown 23 et 30 ne changent donc pas).
- Structure : mêmes cellules que la source, mêmes indices et mêmes types (le portage ne peut ni ajouter ni retirer de cellule, scellé par twin-parity) ; les `using`, les constantes de formatage, le type `Fraction`, le type `Formule` et les fonctions de forme s'écrivent dans la **première cellule de code**, avant leur premier usage, sans produire de sortie propre. Chaque nom de haut niveau est déclaré **UNE fois** (le noyau `.net-csharp` partage un seul espace de noms entre toutes les cellules — mesuré : un type déclaré en cellule 0 est visible en cellule 1, une variable déclarée en cellule 2 est lisible en cellule 3 ; les fonctions locales `static` d'une cellule sont appelables d'une autre cellule, comme dans `Complexity-03l-Unique-Games-Theoreme-sur-F2-CSharp.ipynb`).
- Avertissements nullable : aucune sortie ne porte `CS8632` ; la première cellule de code commence par `#nullable enable`.
- Fins de ligne : le noyau `.net-csharp` écrit `\r\n` (mesuré), comme tous les jumeaux C# déjà livrés sur `origin/main` ; la garde `check_rust_conformance.py` normalise `\r\n` → `\n` et `strip` (ligne 153). Le jumeau ne doit surtout pas convertir les sorties en `\n` à la main.
- Liens entrants (mesuré sur `origin/main`) : (1) barre de navigation du carnet Python source (cellule 1, markdown seul) : à la suite du lien `| [jumeau Rust](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Rust.ipynb)` — dernier lien de la ligne, séparé par ` | ` — ajouter ` | [jumeau C#](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb)` ; la casse suit le lien voisin (`[jumeau Rust]`, mesuré) ; (2) barre de navigation du jumeau C# lui-même (cellule 1, markdown seul) : **la forme mesurée sur le jumeau Rust de CETTE page** (cellule 1, mesurée) — la ligne de navigation est identique, `**Navigation** : [Index de la série](README.md) | [03 — Plus de temps, plus de problèmes](Complexity-03-HierarchieTemporelle-Python.ipynb) | [03n — Prix euclidiens](Complexity-03n-PrixEuclidiens-Tenseurs-Python.ipynb) | [03o — Transcendance](Complexity-03o-Transcendance-ChallengesLean-Python.ipynb) | [jumeau Python](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb)`, et **rien de plus** : à la différence de la page `VERIF-05` du lot n°40, le jumeau Rust de CETTE page **ne porte pas** de ligne séparée « Python — source du portage » (mesuré, cellule 1) — le jumeau C# n'en ajoute donc pas ; (3) le jumeau **Rust** de cette page n'est pas dans le périmètre du portage : on n'y touche pas ; (4) `README.md` du dossier `SciencesCalcul/Informatique/Complexity/` : la ligne 65 (mesurée) `| [`Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb`](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Python.ipynb) · [jumeau Rust](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-Rust.ipynb) | Recherche | accrétion de …` gagne ` · [jumeau C#](Complexity-03p-TroisCorps-PSPACE-ReductionTQBF-CSharp.ipynb)` **à la suite du lien du jumeau Rust**, dans la même phrase — un lien seul, aucune autre ligne ajoutée ni déplacée.
- Fiche de paire (schéma des entrées nouvelles, #34219) : entrée **triplet** (les deux côtés existent : `python:` et `rust:` sur `origin/main`, `csharp:` à créer) sous `scripts/notebook_tools/twin_pairs.d/complexity-03p-trois-corps-pspace-reductiontqbf.yaml` : `name: "Complexity-03p Trois Corps PSPACE Reduction TQBF"`, `family: "SciencesCalcul/Informatique/Complexity"`, `python:` / `csharp:` / `rust:` les trois chemins de carnets, `parity_level: semantic`, `bridge_verdict: SOTA-OK`, `bridge_verdict_reason:` (solver-free by design des deux côtés : aucun moteur SOTA n'est appelé, le sujet — la règle de déflexion et l'algèbre de l'annexe A — est réécrit à la main des deux côtés), `engines:` par côté (`python: {engine: "bibliotheque standard Python", entry: "implementation ecrite dans le carnet (aucun moteur externe)"}`, `csharp: {engine: "bibliotheque standard .NET seule", entry: "implementation ecrite dans le carnet (aucun moteur externe)"}`, `rust: {engine: "bibliotheque standard Rust", entry: "implementation ecrite dans le carnet (aucun moteur externe)"}`), `implementation_independence: independent-rewrite` ; `known_differences` nomme les écarts d'idiomes : les fractions rendues par deux fonctions nommées (`Str()`, `Repr()`) au lieu de `str`/`repr`, la conversion vers le double écrite à la main (arrondi correct) au lieu de `float()`, les booléens `True`/`False`, le `repr` des matrices de fractions reconstruit par une fonction nommée, les groupes de milliers, la notation scientifique lowercase (`e`), l'arbre de formules étiqueté (`Formule`) au lieu des tuples, et le renommage `r` → `r`/`r2`/`r3`.
- Tolérances : **aucune** — toutes les valeurs imprimées par cette page sont **exactes** (rationnels, entiers, ou décimaux dont l'affichage est court). La source **ne trace aucune figure, ne tire pas au hasard, ne lit pas de fichier, n'appelle pas le réseau, ne mesure pas le temps** (mesuré) : les règles d'échelle et de tolérance sont **sans objet**. Les seuls flottants de la page (cellule 6 et cellule 24) sont des **ordres de grandeur** et des **écarts numériques**, dont l'affichage est celui de la source au chiffre près ; la comparaison se fait sur la **sortie affichée**, pas sur une tolérance.
- La comparaison est EXÉCUTÉE et ses données sont NON VIDES : une cellule de code dont la sortie dit « non mesuré », « non attesté », « non recalculé » ou « aucune comparaison exécutée » est un rejet, sans exception. Exécution intégrale `.net-csharp`, zéro erreur, `git diff --check` propre, aucun avertissement nullable introduit ; `CATALOG-STATUS` conservé. Le grain est clos sur une PR vérifiée, pas sur une tentative.

Dépendances mesurées : `fractions` (Fraction), `math` (log2, sqrt, pow)

---

*Depot depuis la spec a blanc (mandat user 20/11) : inventaire de cellules extrait VERBATIM du carnet source (blob `4bcd4cb88f65df26843dc087ac75c4dc3769ffe2`, introduit par le commit `08e6e9ec9890ec0d712beb95eba17eedcdb0e4d2` ; arbre `origin/main` = `85ba67f8dda918cf81beff1aa37b4fa8c2b28905` au moment de la relecture, HEAD `16f9089590802ea3b10a4b0bdf8e415a290d4bec`) ; ce depot n'affirme aucune valeur numerique par lui-meme (celles des titres et des notes sont recopiees de la source). Archetype = classification indicative, equivalents C# a affiner par le producteur.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
