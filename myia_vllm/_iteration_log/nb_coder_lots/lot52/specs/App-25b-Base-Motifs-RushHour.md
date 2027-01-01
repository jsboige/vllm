[SPEC-DRAFT] App-25b-Base-Motifs-RushHour : portage C# (jumeau .net-csharp, BCL seule)

Cible : `MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-CSharp.ipynb`

Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

## Objet

Jumeau C# du carnet `App-25b-Base-Motifs-RushHour` : le coût d'une **base de motifs** dans une recherche
A\* sur un puzzle Rush Hour à glissement. Sur une petite grille synthétique de cinq véhicules, puis sur une
grille synthétique plus chargée de treize véhicules, la page compare recherche à coût uniforme, A\* avec
heuristique de bloqueurs et A\* avec une table de distances calculée dans un **problème relâché** (on retire
des véhicules), puis vérifie que la table est une borne inférieure de la distance exacte.

**Mesure de la page** (19 cellules : 11 markdown, 8 code — cellules de code 2, 4, 6, 8, 11, 14, 16, 18) :

- **Racines importées, cellule par cellule** : cellule 2 uniquement — `collections` (`deque`), `heapq`
  (`heappush`, `heappop`), `time` (`perf_counter`) ; **trois racines**. Les cellules 4, 6, 8, 11, 14, 16 et
  18 n'importent **rien** : elles réutilisent les noms définis plus haut.
- **Horloge** : `perf_counter` est lu en cellules 2 (import), 4, 8 et 11 — les sorties de ces trois
  dernières portent une durée. Pas de lecture de fichier, pas de réseau, pas d'appel aléatoire, aucune
  figure, dans aucune cellule.
- **Difficulté propre** : (1) le **départage déterministe du tas** — l'entrée A\* est un triplet
  `(f = g + h, g, état)` et l'ordre de sortie doit être celui de Python (`f`, puis `g`, puis l'état
  comparé lexicographiquement) ; (2) la **clé de projection**, qui ne garde que les positions des véhicules
  sélectionnés et sert de clé de dictionnaire ; (3) le **BFS multi-source** sur les buts de la composante ;
  (4) la **borne « bloqueurs »** (voiture rouge plus les véhicules qui barrent sa ligne à droite) ; (5) la
  **sélection des états témoins**, un état par distance distincte, dans l'ordre lexicographique des états.
- **Prose reprise mot pour mot**, à **une** exception mesurée : la cellule markdown 0 (barre de navigation).
  Elle ne porte **aucun** lien vers un jumeau Rust : la page n'a pas de jumeau Rust (mesuré sur
  `origin/main` : `MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/` ne contient que
  `App-25b-Base-Motifs-RushHour-Python.ipynb` pour ce suffixe, et `App-25-RushHour-Admissible-Astar`
  existe en Python, Rust **et** C#). Le lien entrant vers le jumeau C# est donc ajouté **en fin de barre**,
  séparé par ` | `, sous la forme `[Version C#](App-25b-Base-Motifs-RushHour-CSharp.ipynb)` — la forme
  mesurée dans ce dossier (`App-25-RushHour-Admissible-Astar-Rust.ipynb`, cellule 0 ;
  `App-18c-HyperparameterTuning-Rustuna-vs-Optuna-Python.ipynb`, cellule 0).
- Les **énoncés d'exercice** (cellules 13, 15, 17) ne nomment **aucune** API Python : ni `def `, ni
  `range(`, ni `len(`, ni `dict(`, ni f-string. Le tuple `(0, 1, 2, 3, 4)` de la cellule 13 est **conservé
  tel quel** : c'est un littéral de tuple **valide en C#** (`ValueTuple`), et c'est la forme que le jumeau
  emploie pour afficher le motif (`Motif (0, 1, 2, 3)`).
- **Cellule markdown modifiée, une seule** : **cellule 0**, la barre de navigation (lien entrant vers le
  jumeau C# ajouté en fin de barre, comme ci-dessus). Les dix autres cellules markdown sont reprises mot
  pour mot.
- **Pour le codeur** (hors périmètre du présent livrable) : le `README.md` du dossier cite cette page en
  deux endroits (mesuré) — ligne 153, colonne « Prolongements » de la ligne `App-25`, et paragraphe de
  prose ligne 163 ; le lien ` · [jumeau C#](App-25b-Base-Motifs-RushHour-CSharp.ipynb)` s'y ajoute sur la
  même phrase, une seule ligne ajoutée, rien déplacé.

**Sources de la mesure** : `D:/vllm/.tmp/cslot52/App-25b-Base-Motifs-RushHour-Python.txt` (dump de la
source, 19 cellules) ; carnet mesuré sur `origin/main`
(`MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-Python.ipynb`).

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 2 | `from collections import deque` | modèle commun : occupation, glissements, composante | `readonly record struct Spec(string Orientation, int Fixe, int Longueur)` (orientation, ligne ou colonne fixe, longueur) ; `Cases` (cases occupées), `Voisins` (glissements légaux, coût unitaire ; obstacle = les **autres** véhicules ; les positions intermédiaires sont testées), `But` (voiture rouge au bord droit), `Composante` (parcours des positions accessibles), clé canonique `Cle` et comparaison lexicographique `CompareEtat` (ordre des tuples Python), `Chrono` (durée lue sur `Stopwatch.GetTimestamp()`), `OptimumParBfs` (BFS en largeur, seconde route) ; l'état de départ est **à la fois** un `ValueTuple` (affiché) et un `int[]` (algorithmes) ; sortie : `Véhicules : 5 \| positions initiales : (0, 0, 1, 1, 3)` |
| 4 | `def distances_aux_buts(specs, depart):` | BFS multi-source + table du motif | `DistancesAuxButs` (buts triés lexicographiquement, BFS multi-source), `ConstruireMotif` (indices sans doublon, véhicule cible en première place, `projection` = `Func<int[], int[]>`, table `Dictionary<string, int>`, taille de la composante abstraite, durée mesurée) ; sortie : `Motif (0, 1, 2, 3) : 150 distances, 150 états, construction … s` — le tuple `(0, 1, 2, 3)` est rendu par .NET (`ValueTuple`), la **durée** ne l'est pas (tolérance) |
| 6 | `def bloqueurs(specs, etat):` | borne « bloqueurs » + oracle complet | `Bloqueurs` (0 si l'état est un but, sinon 1 + les véhicules dont une case est sur la ligne de la voiture rouge, à droite de sa fin), l'oracle `DistancesAuxButs` sur le problème complet, la projection dans la table du motif, le compte des violations ; **trois** lignes de sortie, identiques |
| 8 | `def recherche(specs, depart, h):` | A\* : trois recherches | `Recherche` — `PriorityQueue` avec comparateur **`(f, g, état lexicographique)`**, réouverture d'un état si un chemin meilleur apparaît, compteur d'états développés, durée lue sur l'horloge ; sélection d'un état témoin par distance distincte (états triés lexicographiquement, `niveaux[::max(1, len(niveaux)//6)]`) ; les trois heuristiques (`0`, `Bloqueurs`, `table[projection(e)]`) partagent **exactement** le même graphe de déplacements ; **quinze** lignes de sortie (5 états × 3 méthodes) |
| 11 | `# La première voiture est la cible ; les autres sont des obstacles de longueur 2.` | instance synthétique plus chargée | grille de treize véhicules (`Spec[]`), `departCharge` (13 positions), l'oracle `reference` (1062 états, optimum 9), les deux recherches de référence (`Coût uniforme` nom sur 15 caractères), puis les **trois motifs** `(0, 2, 9)`, `(0, 2, 9, 1, 4, 7)`, `(0, 2, 9, 1, 6, 7)` — chacun affiché par son `ValueTuple` .NET ; **six** lignes de sortie |
| 14 | `# TODO étudiant : construire et vérifier le motif complet.` | exercice 1 | stub compilable `object? motif_complet = null;` (`// TODO etudiant : …`), une **seule** ligne, la ligne de la source avec la valeur nulle rendue par .NET |
| 16 | `# TODO étudiant : cumuler les temps et tester l'amortissement.` | exercice 2 | stub compilable `int? seuil_amortissement = null;`, une **seule** ligne |
| 18 | `# TODO étudiant : changer le puzzle et refaire les vérifications.` | exercice 3 | stub compilable `object? nouveau_puzzle = null;`, une **seule** ligne |

Les onze cellules markdown (0, 1, 3, 5, 7, 9, 10, 12, 13, 15, 17) sont reprises **mot pour mot**, à la
seule exception de la cellule 0 (barre de navigation, lien entrant vers le jumeau C# ajouté en fin de barre).

## Sortie observée

Amorce exécutée sur le siège ai-01, noyau `.net-csharp` (`dotnet-script`, SDK .NET 10), sortie stdout
capturée dans `App-25b-Base-Motifs-RushHour_amorce.out` : **exit 0, stderr vide**. Les 29 lignes ci-dessous
sont **verbatim** de l'amorce ; les seules durées dépendent de la machine et de l'exécution (voir
`## Tolerances`).

Cellule 2 :
```
Véhicules : 5 | positions initiales : (0, 0, 1, 1, 3)
```

Cellule 4 :
```
Motif (0, 1, 2, 3) : 150 distances, 150 états, construction 0.0138 s
```

Cellule 6 :
```
Composante : 556 états ; états reliés à un but : 556
Violations des deux bornes : 0
Distance optimale du départ : 4
```

Cellule 8 :
```
Coût uniforme optimum= 0 développés=   1 recherche=0.0021s total isolé=0.0021s
A* bloqueurs  optimum= 0 développés=   1 recherche=0.0001s total isolé=0.0001s
A* motif      optimum= 0 développés=   1 recherche=0.0001s total isolé=0.0139s
Coût uniforme optimum= 1 développés=  14 recherche=0.0013s total isolé=0.0013s
A* bloqueurs  optimum= 1 développés=   2 recherche=0.0001s total isolé=0.0001s
A* motif      optimum= 1 développés=   2 recherche=0.0001s total isolé=0.0138s
Coût uniforme optimum= 2 développés=  54 recherche=0.0020s total isolé=0.0020s
A* bloqueurs  optimum= 2 développés=   3 recherche=0.0001s total isolé=0.0001s
A* motif      optimum= 2 développés=   3 recherche=0.0002s total isolé=0.0139s
Coût uniforme optimum= 3 développés= 112 recherche=0.0039s total isolé=0.0039s
A* bloqueurs  optimum= 3 développés=  12 recherche=0.0005s total isolé=0.0005s
A* motif      optimum= 3 développés=   8 recherche=0.0004s total isolé=0.0142s
Coût uniforme optimum= 4 développés= 282 recherche=0.0107s total isolé=0.0107s
A* bloqueurs  optimum= 4 développés=  30 recherche=0.0017s total isolé=0.0017s
A* motif      optimum= 4 développés=  21 recherche=0.0007s total isolé=0.0145s
```

Cellule 11 :
```
Grille synthétique : 13 véhicules, 1062 états, optimum 9 coups
Coût uniforme   optimum=9 développés=284 recherche=0.009s
A* bloqueurs    optimum=9 développés=157 recherche=0.005s
Motif (0, 2, 9) états=89 borne=3 préparation=0.001s développés=158 recherche=0.004s total isolé=0.005s
Motif (0, 2, 9, 1, 4, 7) états=1329 borne=4 préparation=0.033s développés=143 recherche=0.004s total isolé=0.037s
Motif (0, 2, 9, 1, 6, 7) états=4715 borne=4 préparation=0.148s développés=139 recherche=0.005s total isolé=0.153s
```

Cellule 14 :
```
Motif complet : exercice à compléter null
```

Cellule 16 :
```
Seuil d’amortissement : exercice à compléter null
```

Cellule 18 :
```
Nouveau puzzle : exercice à compléter null
```

**Comparaison ligne à ligne** (sorties commitées de la source contre sortie de l'amorce, 29 lignes de part et
d'autre) : **24 lignes diffèrent, toutes sur des grandeurs déclarées en tolérance** — 21 sur des durées,
3 sur la forme de la valeur nulle. Après masquage des durées, il ne reste que **4** lignes différentes : la
ligne « construction … s » de la cellule 4 (durée, dont la virgule décimale est collée à la durée) et les
trois lignes d'exercice. **Toutes les autres valeurs sont identiques, caractère par caractère** : 5
véhicules, positions initiales `(0, 0, 1, 1, 3)`, 150 distances / 150 états, 556 états, 0 violation,
optimum 4, les quinze couples `optimum`/`développés` (1, 14, 54, 112, 282 pour le coût uniforme ; 2, 3, 12, 30
pour les bloqueurs ; 2, 3, 8, 21 pour le motif), 13 véhicules, 1062 états, optimum 9, 284 / 157 / 158 /
143 / 139 développés, 89 / 1329 / 4715 états de motif, bornes 3 / 4 / 4.

## Règles de portage

- **Les nombres et les verdicts sont ceux du Python, pas la mise en page.** Un booléen, un tuple, un
  `record`, un dictionnaire s'affichent **comme .NET les écrit**, et **aucune classe utilitaire ne sert à
  imiter les formes Python**. Une fonction reste dans la **cellule dont le texte l'explique**.
  Conséquences mesurées sur cette page : le couple `(0, 0, 1, 1, 3)` est rendu par le `ValueTuple` de
  .NET, le motif `(0, 1, 2, 3)` par le sien — aucune classe `Formes` / `FormeTuple` n'est écrite ; le
  dictionnaire de distances est un `Dictionary<string, int>` **réel**, dont on n'imprime jamais la
  représentation ; les seuls helpers de format sont les alignements (`PadRight`, `PadLeft`) et les décimales
  (`"0.0000"`, `"0.000"`), qui sont des **formats**, pas des réimpressions de structure.
- **Culture invariante** : `CultureInfo.DefaultThreadCurrentCulture` et
  `CultureInfo.DefaultThreadCurrentUICulture` sont mis à `InvariantCulture` dans la **première cellule de
  code** ; chaque formatage passe explicitement par `CultureInfo.InvariantCulture`. Le point décimal des
  nombres (`0.0138`) et l'espace fine insécable des milliers (`1062 états` est le nombre nu, sans séparateur,
  comme dans la source) sont ceux de la culture invariante.
- **Silence** : une cellule muette n'imprime **rien** — pas de ligne vide, pas de commentaire en sortie.
  Les cellules 2, 4, 6, 8 et 11 sont les seules productrices de sorties du jumeau ; les cellules d'exercice
  impriment **une** ligne chacune.
- **Exercices** : squelette compilable, `// TODO etudiant`, sans solution ni indice ajouté ; la valeur
  rendue est `null` (jamais `0`, jamais `""`) ; la ligne imprimée est **celle de la source**, avec la
  valeur nulle rendue **par .NET** (`null`) et non par Python (`None`) — voir `## Tolerances`.
- **Conservation des identifiants** : `N`, `specs`, `depart`, `indices`, `table`, `projeter`, `taille`,
  `oracle`, `nombre_etats`, `violations`, `specs_charge`, `depart_charge`, `reference`, `taille_charge`,
  `indices_charge`, `motif_complet`, `seuil_amortissement`, `nouveau_puzzle` sont conservés ; les noms de
  fonctions Python (`cases`, `voisins`, `but`, `composante`, `distances_aux_buts`, `construire_motif`,
  `bloqueurs`, `recherche`) sont conservés **en minuscules**, comme dans les jumeaux C# déjà livrés de ce
  dossier (ils sont des identifiants C# valides).
- **Fins de ligne** : le noyau `.net-csharp` écrit en `\r\n` sur ce poste ; la comparaison avec les
  sorties commitées se fait après normalisation `\r\n` → `\n`. Le jumeau ne convertit pas les sorties à la
  main.
- **Aucune constante recopiée d'une sortie Python** : les seuls nombres du carnet sont ceux de la source
  (les spécifications de véhicules, les positions, `N = 6`, les jeux d'indices de motif) ; tout ce qui est
  affiché (5, 150, 556, 4, 1062, 9, 284, 157, 158, 143, 139, 89, 1329, 4715, 3, 4) est **calculé** dans la
  cellule du jumeau.
- **Seconde route** : chaque valeur affichée est vérifiée par une route indépendante, écrite dans les
  cellules de démonstration sous la forme `// Exige : …` — la somme des longueurs comparée au compte des
  cases distinctes (cellule 2) ; la distance abstraite du départ comparée à un BFS en largeur (cellule 4) ;
  la structure de la table d'oracle vérifiée état par état (tout état non but a un voisin à la distance
  précédente, cellule 6) ; l'optimum de chaque recherche comparé à un BFS en largeur, indépendant de
  l'heuristique (cellule 8) ; l'optimum de la grille synthétique et la borne de chaque motif vérifiées par
  la même route (cellule 11). Aucun de ces contrôles ne compare le jumeau à une sortie Python.

## Tolerances

| Cellule | Grandeur comparée | Raison |
|---|---|---|
| 4 | la durée de construction (`construction 0.0138 s`) | la source lit l'horloge (`time.perf_counter`) : la durée dépend de la machine et de l'exécution, elle n'est pas reproductible entre Python et .NET ; la ligne est comparée **hors durée** (150 distances, 150 états, libellé du motif) |
| 8 | les durées `recherche=…s` et `total isolé=…s` (quinze lignes) | idem : lecture de l'horloge ; les `optimum` et les `développés` sont comparés caractère par caractère |
| 11 | les durées `recherche=…s`, `préparation=…s` et `total isolé=…s` (six lignes) | idem : lecture de l'horloge ; les `états`, `borne`, `développés` et `optimum` sont comparés caractère par caractère |
| 14 | la valeur nulle affichée en fin de ligne (`None` en Python, `null` en .NET) | valeur identique (absence de valeur), **mise en page .NET** : le jumeau n'imprime pas la représentation Python de la valeur nulle |
| 16 | la valeur nulle affichée en fin de ligne (`None` en Python, `null` en .NET) | idem |
| 18 | la valeur nulle affichée en fin de ligne (`None` en Python, `null` en .NET) | idem |

**Cellules 2 et 6** : aucune tolérance — leurs sorties sont comparées caractère par caractère
(« Véhicules : 5 | positions initiales : (0, 0, 1, 1, 3) » et les trois lignes de l'oracle).

**Aucune autre tolérance** : ni lecture de fichier, ni réseau, ni aléa, ni figure dans la source
(mesuré, cellule par cellule). Le catalogue est public ; la cellule 0 ne cite que des adresses publiques de
la série, aucune donnée personnelle.
