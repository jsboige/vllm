[SPEC-DRAFT] GameTheory-04l-Complexite-PPAD : portage C# (jumeau .net-csharp, BCL seule)

Cible : `MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-CSharp.ipynb`

Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

## Objet

Jumeau C# du carnet `GameTheory-04l-Complexite-PPAD` (PPAD, END-OF-LINE, factorisation) : l'équilibre mixte 2×2 en forme fermée et le vérificateur d'équilibre de Nash du pierre-papier-ciseaux (contrôle positif et contrôle négatif), la croissance du nombre de paires de supports à énumérer, et un petit graphe END-OF-LINE dont on vérifie les degrés, la parité des points finaux et le rejet d'un graphe illégal.

**Mesure de la source** (dump `D:/vllm/.tmp/cslot52/GameTheory-04l-Complexite-PPAD-Python.txt`, dix cellules) : **10 cellules, dont 6 markdown (0, 1, 3, 5, 7, 9) et 4 code (2, 4, 6, 8)**. Les 4 cellules de code portent des sorties commitées (18 lignes au total, 2 + 10 + 4 + 2).

**Racines importées, cellule par cellule** : une seule, en **cellule 2** — `from fractions import Fraction as F` (racine `fractions`). Les cellules 4, 6 et 8 **n'importent rien** ; `fractions` est le seul import de la page. Aucune figure n'est tracée, aucun appel de générateur aléatoire, aucune lecture de fichier, aucun appel réseau, aucune mesure du temps (mesuré, cellule par cellule) — **aucune tolérance de ce chef n'est nécessaire**.

**Difficulté propre de la page** : l'arithmétique est **exacte** (rationnels), pas approchée — les gains du contrôle négatif se comparent par égalité de rationnels, jamais à une tolérance de flottant. La difficulté est donc double : (1) un **type rationnel exact** à écrire en BCL seule (réduction au pgcd, dénominateur positif, signe) ; (2) deux **mises en page Python** à ne pas réimprimer — la représentation de liste (`[0, 4]`, cellule 6) et la représentation `repr` des `Fraction` (`[Fraction(-1, 2), Fraction(1, 2)]`, cellule 8). Le reste est de l'arithmétique entière et du parcours de listes.

**Cellules markdown modifiées (2 sur 6), index et raison** :

- **Cellule 0** (barre de navigation + prérequis) — deux raisons, toutes deux déclarées : (a) le lien vers le jumeau C# est ajouté à la suite du lien vers le jumeau Rust, séparé par ` | `, comme le prescrit la règle de navigation de ce lot ; (b) la ligne « **Prérequis** » nomme la racine d'import Python `fractions.Fraction`, qui n'existe pas côté .NET — elle est réécrite en objets C#. La barre réelle de la page a été mesurée (cellule 0 du carnet source) ; la ligne devient :
  `**Navigation** : [<< 04k-Equilibre-Correle](GameTheory-04k-Equilibre-Correle-Python.ipynb) | [Index](README.md) | [05-ZeroSum-Minimax >>](GameTheory-05-ZeroSum-Minimax-Python.ipynb) | [jumeau Rust](GameTheory-04l-Complexite-PPAD-Rust.ipynb) | [jumeau C#](GameTheory-04l-Complexite-PPAD-CSharp.ipynb)`
  et la ligne de prérequis devient :
  `**Prérequis** : GT-04 (équilibre de Nash, Lemke–Howson) et GT-13 (CFR) suffisent ; aucune bibliothèque au-delà de la bibliothèque standard .NET n'est utilisée (le type \`Fraction\` est défini dans ce carnet, sur \`System.Numerics.BigInteger\`).`
- **Cellule 9** (section « Exercices » + conclusion) — les trois exercices sont **en markdown** et nomment des constructions Python (`equilibre_mixte_2x2`, `verifier_equilibre`, `succ`, `[p, 1 - p]`, `A = [[3, 0], [0, 2]]`) : ils sont réécrits en objets C#. Une **seule** phrase de conclusion sur la fidélité au jumeau est ajoutée (« Ce jumeau C# rejoue le même fil pédagogique que son jumeau Python. »), dans le paragraphe « Conclusion ». Le texte de prose de la cellule est repris mot pour mot ailleurs.

**Cellule 7 — mesuré, rien à réécrire** : la cellule 7 est la section « § 4. Lecture de preprint : les deux énoncés de Zampetakis ». Elle **ne contient pas** la mention « Ce carnet existe en Python et en Rust. Pas de jumeau C#. » : cette page **n'a pas de cellule « Versions »** et l'expression « Pas de jumeau C# » n'apparaît **nulle part** dans les dix cellules de la source (mesuré sur le carnet complet, pas sur le seul extrait). La règle de réécriture de cette mention est donc **sans cible** : la cellule 7 est reprise **mot pour mot**, comme les cellules 1, 3 et 5.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 2 | `from fractions import Fraction as F` | calcul exact (rationnels) | le type `Fraction` (structure, `BigInteger` numérateur et dénominateur, réduit au pgcd, dénominateur strictement positif) et la fonction `equilibre_mixte_2x2(long[,] A, long[,] B)` qui rend `(Fraction p, Fraction q)` ; `1 - p` devient `Fraction.One - p` ; la fraction s'écrit `1/2` par son `ToString()` (numérateur seul si le dénominateur vaut 1) ; les deux lignes de la source, identiques |
| 4 | `print(f"{'n':>3}  {'supports par joueur':>20}  {'paires a tester':>18}")` | tableau de croissance | largeurs d'alignement **3 / 20 / 18** et **deux espaces** entre les colonnes (`{n,3}  {supports,20}  {supports*supports,18}`) ; l'en-tête et les **neuf** lignes de `n = 2..10`, identiques |
| 6 | `def analyser(succ):` | graphe (degrés, parité) | `analyser(int[] succ)` qui rend `(List<int> sources, List<int> puits, bool legal)` ; `-1` = sommet sans arc sortant ; la chaîne est suivie avec `List<int>` et `string.Join(" -> ", …)` ; **les collections sont rendues à la .NET** (`string.Join(", ", sources)`), **pas** sous la forme de liste Python |
| 8 | `def gains_ligne(A, q):` | gains exacts + vérificateur | `gains_ligne(long[,] A, Fraction[] q)`, `gains_colonne(long[,] B, Fraction[] p)` et `verifier_equilibre(long[,] A, long[,] B, Fraction[] p, Fraction[] q)` qui rend `(bool ok, string raison)` ; l'indifférence se teste par **égalité exacte** de `Fraction` ; la liste des gains du support est **rendue à la .NET** dans le message d'erreur ; les deux lignes de la source, la seconde avec la mise en page déclarée en tolérance |

**Identifiants conservés** (ce sont des identifiants C# valides) : `equilibre_mixte_2x2`, `analyser`, `gains_ligne`, `gains_colonne`, `verifier_equilibre`, `A_rps`, `A_mp`, `B_mp`, `succ`, `p`, `q`. `B_rps` est le nom donné côté C# à la matrice opposée (`[[0, 1, -1], [-1, 0, 1], [1, -1, 0]]`), écrite en clair dans la source Python ; la source ne la nomme pas, le jumeau la nomme pour la lisibilité.

**Nuance d'indexation** : `gains_colonne` itère sur les **colonnes** (`B.GetLength(1)`) ; le Python source écrit `range(len(B))`, c'est-à-dire le nombre de **lignes** — les deux ne coïncident que sur une matrice carrée, ce qui est le cas de toutes les matrices de la page. Le jumeau prend l'indexation correcte ; **aucune valeur imprimée n'est affected** (mesuré : les deux lignes de la cellule 8 sont identiques à la source).

## Sortie observée

Amorce : `D:/vllm/.tmp/cslot52/GameTheory-04l-Complexite-PPAD_amorce.csx`, sortie `D:/vllm/.tmp/cslot52/GameTheory-04l-Complexite-PPAD_amorce.out`. Interpréteur `C:/Users/MYIA/.dotnet/tools/dotnet-script.exe` (SDK .NET 10) — **code de sortie 0, sortie d'erreur vide** (mesuré le 01/01/2027 sur le siège ai-01, culture forcée à l'invariance). La comparaison ligne à ligne est faite après normalisation `\r\n` → `\n` : **18 lignes comparées, 16 identiques, 2 écarts** — les deux écarts sont les mises en page déclarées en tolérance (§ Tolerances) ; **aucun écart de valeur**.

Cellule 2 :
```
Matching Pennies : Ligne joue 1/2 / 1/2, Colonne joue 1/2 / 1/2
Pierre-papier-ciseaux : équilibre (1/3, 1/3, 1/3) pour les deux joueurs
```

Cellule 4 :
```
  n   supports par joueur     paires a tester
  2                     3                   9
  3                     7                  49
  4                    15                 225
  5                    31                 961
  6                    63                3969
  7                   127               16129
  8                   255               65025
  9                   511              261121
 10                  1023             1046529
```

Cellule 6 :
```
Graphe légal : True ; sources : 0, 4 ; puits : 2, 5
Parité : nombre de sources (2) == nombre de puits (2)
Depuis la source 0 : 0 -> 1 -> 2 (puits atteint)
Graphe illégal (deux entrants) rejeté : True
```

Cellule 8 :
```
Contrôle positif (1/3, 1/3, 1/3) : VERIFIE — indifference dans les supports, aucune deviation profitable
Contrôle négatif (1/2, 1/2, 0) : REJETE — Ligne : actions du support non indifferentes (-1/2, 1/2)
```

**Secondes routes** inscrites dans l'amorce, en clair, sous la forme `// Exige : …` :

- *cellule 2* — `p` et `q` sont recalculés par un regroupement différent des mêmes termes (dénominateur réécrit `(e-f)-(g-h)` et `(a-b)-(c-d)`), et le profil obtenu est vérifié par la **condition d'indifférence elle-même** : les deux gains de Colonne (resp. de Ligne) sont égaux, calculés sur les gains, pas sur la formule.
- *cellule 4* — le nombre de supports non vides est **recompté par énumération** des sous-ensembles (masques de bits) et le nombre de paires par la **somme, sur chaque support, du nombre de supports non vides** ; les deux doivent coïncider avec `2^n - 1` et `(2^n - 1)^2`.
- *cellule 6* — sources et puits sont **recomptés par une seconde route** (liste des prédécesseurs construite sommet par sommet) ; la chaîne est vérifiée arc par arc (`succ[chaîne[i-1]] == chaîne[i]`), elle part d'une source et aboutit à un puits ; le rejet du graphe illégal est vérifié par le **décompte direct** des deux arcs entrants sur le sommet 2.
- *cellule 8* — les gains du contrôle positif sont recalculés par une **seconde route** (stratégie uniforme : le gain d'une action vaut la moyenne de sa ligne, soit 0) ; ceux du contrôle négatif sont recalculés **action par action** (`A[i,0]/2 + A[i,1]/2`) et valent `-1/2` et `1/2` : distincts, donc le rejet est justifié par l'indifférence du support, et le motif du message est vérifié.

## Règles de portage

1. **Les nombres et les verdicts sont ceux du Python, pas la mise en page** (règle du 31/12). Un booléen, un tuple, un `record`, une collection s'affichent **comme .NET les écrit**, et **aucune classe utilitaire ne sert à imiter les formes Python**. Aucune classe `Formes` / `FormeListe` / `FormeFraction` ne réimprime la représentation Python. Une fonction reste dans la **cellule dont le texte l'explique** : `equilibre_mixte_2x2` et le type `Fraction` en cellule 2, `analyser` en cellule 6, `gains_ligne` / `gains_colonne` / `verifier_equilibre` en cellule 8.
2. **Collections rendues à la .NET** : les sources, les puits et la liste des gains du support sont rendus par `string.Join(", ", …)` — **sans crochets**. La fraction, elle, s'écrit `num/den` (c'est le rendu d'un rationnel, pas une réimpression de structure) : `1/2`, `-1/2`, et le numérateur seul quand le dénominateur vaut 1.
3. **Culture invariante** : `CultureInfo.DefaultThreadCurrentCulture` et `CultureInfo.DefaultThreadCurrentUICulture` sont posés à `InvariantCulture` dans la **première cellule de code** (cellule 2), et chaque formatage passe par `CultureInfo.InvariantCulture` ; les alignements de la cellule 4 sont des alignements .NET (`{n,3}`), qui écrivent les entiers sans séparateur de milliers.
4. **Silence** : une cellule muette n'imprime **rien**. Ici, les quatre cellules de code impriment toutes les quatre (2, 10, 4 et 2 lignes) ; aucune cellule d'exercice n'existe, donc **aucune** ligne `Exercice a completer` n'est à produire.
5. **Sort des exercices** : les trois exercices sont **en markdown** (cellule 9) — il n'y a **ni cellule de code d'exercice, ni stub, ni squelette à rendre**. Ils sont réécrits en objets C#, ci-dessous ; ils ne doivent produire **aucune** sortie.
6. **Aucune constante recopiée d'une sortie Python** : les seules constantes du carnet sont celles citées par la source (les six matrices de gains, `2`, `10`, `1`, `3`, `0`, `-1`, `2` pour la borne de la boucle des `n`). Les `1/2`, `1/3`, `-1/2` sont **calculés**.
7. **Racine d'import** : `fractions` n'a pas d'équivalent NuGet ; le type `Fraction` est écrit **from scratch** sur `System.Numerics.BigInteger` — BCL seule, **aucun `#r`, aucun NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier**.

### Markdown réécrit (cellule 9), texte exact

**Exercice 1 — un jeu 2×2 nouveau.** Prenez le jeu de Ligne `A = new long[,] { { 3, 0 }, { 0, 2 } }` et de Colonne `B = new long[,] { { 2, 0 }, { 0, 3 } }`. Calculez l'équilibre mixte en forme fermée avec `equilibre_mixte_2x2` (elle rend deux `Fraction`, `p` et `q`), puis vérifiez-le avec `verifier_equilibre`, qui attend deux matrices `long[,]` et deux tableaux `Fraction[]` : passez `new[] { p, new Fraction(1, 1) - p }` et `new[] { q, new Fraction(1, 1) - q }`. Que se passe-t-il si vous échangez les deux matrices ?

**Exercice 2 — END-OF-LINE à la main.** Construisez un graphe sur 8 sommets avec une chaîne de longueur 3 arcs, une chaîne de longueur 1 arc et un cycle de longueur 2 arcs (4 + 2 + 2 sommets ; la longueur se compte en arcs). Écrivez le tableau `succ` (un `int[]`, `-1` pour un sommet sans arc sortant), vérifiez qu'il est légal et que le nombre de sources égale le nombre de puits. Depuis la source, suivez la chaîne jusqu'au puits.

**Exercice 3 — le contrôle négatif fait foi.** Proposez un profil mixte du pierre-papier-ciseaux qui *paraît* plausible (par exemple `new Fraction(1, 2)`, `new Fraction(1, 4)`, `new Fraction(1, 4)`) et montrez que `verifier_equilibre` le rejette. Identifiez quelle condition échoue : indifférence dans le support, ou action hors support strictement meilleure ? Concluez : pourquoi un vérificateur qui accepterait tout ne prouverait rien ?

## Tolerances

| Cellule | Grandeur comparée | Raison |
|---|---|---|
| 6 | Mise en page de la liste des sources et des puits (`sources : 0, 4` au lieu de `sources : [0, 4]`) | **Valeurs identiques** (sources 0 et 4, puits 2 et 5). La source imprime la représentation de liste Python ; le jumeau rend la collection **à la .NET** (`string.Join`), sans crochets — aucune classe utilitaire ne réimprime la syntaxe Python. |
| 8 | Mise en page de la liste des gains du support dans le message d'erreur (`(-1/2, 1/2)` au lieu de `([Fraction(-1, 2), Fraction(1, 2)])`) | **Valeurs identiques** : les deux mêmes rationnels, `-1/2` et `1/2`. La source imprime le `repr` des `Fraction` Python (avec le nom du type) ; le jumeau rend la collection **à la .NET**. |

Les **16 autres lignes** sont comparées **caractère par caractère** (cellules 2 et 4 : 12 lignes ; cellule 6 : 3 lignes ; cellule 8 : 1 ligne). Aucune autre tolérance n'est nécessaire : la page ne tire pas au hasard, ne lit pas de fichier, n'appelle pas le réseau et ne mesure pas le temps.

**Point de vigilance pour le critique** : le dossier `MyIA.AI.Notebooks/GameTheory/` contient **déjà** un autre jumeau C# de cette page, `GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp.ipynb` (accretion from scratch, mesuré). Il rend les listes **avec** les crochets Python (`sources : [0, 4]`) et **retire** la liste des gains du message d'erreur de la cellule 8. Le présent jumeau (noyau `.net-csharp`, BCL seule, nom `…-CSharp.ipynb`) s'en distingue par la **règle du 31/12** : la mise en page est celle de .NET et les deux écarts sont déclarés ci-dessus. Les deux pages sont **distinctes** et ne se comparent pas entre elles.
