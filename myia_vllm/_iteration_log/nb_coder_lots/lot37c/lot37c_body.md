Parent: #26510

**Lot :** « C# · vllm n°37 » — jumeaux C# de cinq carnets de la série `Serre100` (`MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/`), dont la source Python n'utilise que la bibliothèque standard Python, plus `matplotlib` pour une figure sur quatre des cinq. **Neuvième lot C# de la lane `myia-ai-01:vllm`**, après le lot n°36 (#35740, cinq feuilles #35741-#35745 publiées le 30/12 00:40Z, grains en cours sur le tapis), le lot n°35 (#35312, PR #35362), le lot n°34 (#35268, PR #35307) et le lot n°33 (#35161, PR #35275). Il vient dans l'ordre de numérotation de la série : **SERRE-07, 16, 27, 30, 30b** — les cinq pages suivantes de `Serre100` sans jumeau C# sur `origin/main` dont la source reste à la bibliothèque standard Python.

## Le point de départ, mesuré (30/12 01:10Z-01:35Z)

- **L'arbre** (`origin/main` du clone du tapis) : la série `SciencesCalcul/Mathematiques/Serre100/` compte **34 carnets `-Python.ipynb`**, dont **15 jumeaux C#** (01b, 04, 12, 13, 14, 15, 17, 18, 19, 20, 20b, 20c, 22, 28, 29) et **26 jumeaux Rust** (arbre mesuré `1ab1e5d71e`, commit du 30/12 01:30:27Z ; les specs portent le SHA de leur propre rendu).
- **Deux corrections du corps du lot n°36 (#35740), mesurées ce cycle** : (a) le lot n°36 disait « 17 jumeaux Rust » — le compte mesuré est **26**, y compris sur l'arbre `0626a7fd7f` que ce corps citait (recompté) ; (b) il disait que le générateur épinglé « refuse la spec tant que ce jumeau Rust de référence n'existe pas » — la règle est l'inverse : `nb_coder_blank_spec.check_refusals` (harnais épinglé `1a9ef9af`, lignes 892-899) refuse une spec **Rust** dont le jumeau **C#** n'est pas sur la référence, et refuse une spec **C#** quand le jumeau Rust **est** sur la référence. Une page sans jumeau Rust est donc admissible en C# : c'est le cas de SERRE-27 et SERRE-30, qui entrent dans ce lot. Le corps du lot n°36 est corrigé en place (30/12).
- **La supply Rust, inchangée depuis le lot n°36** : un portage Rust part du portage C# déjà fusionné ; le pré-vol statique de toute l'arborescence (1 083 pages Python sans jumeau Rust, mesuré ce cycle) ne laisse que **16 pages** franchir la porte de portabilité, aucune dans un lot de la lane. **L'alternance Rust / C# reste suspendue pour la cause mesurée du 28/12** : la supply Rust `std` de tout l'arbre est de deux carnets (`Infer-07b`, `ANALYSE-06`), et les jumeaux C# qui la débloqueraient ne sont pas encore fusionnés.
- **Après ce lot, la série n'a plus de page qui rentre dans la forme des lots C# de la série** (bibliothèque standard .NET seule, au plus une figure 2D redessinée en SVG) : les neuf pages qui resteront sans jumeau C# (01, 03, 05, 06, 10, 11, 23, 24, 31) ont chacune un motif mesuré sur leur code (30/12) : tirage aléatoire (11, 23, 24), sous-processus et lecture du disque (01), `mpl_toolkits` 3D et deux figures (03), solveur `scipy` et horloge (10), cartes de chaleur `numpy` (05), figure 3D et `numpy` (06, 31). Aucune n'est écartée pour toujours : chacune demande une tolérance, une graine ou une figure que ces lots ne portent pas.
- **Sélection purement mécanique** : ce lot est auto-approvisionné, comme les lots n°28 à n°36. La recherche des cibles déjà ouvertes sur la plateforme est faite par l'éditeur au moment de la publication (recherche d'issues ouvertes nommant la cible avant la création).
- **Voisinage** : les cinq feuilles modifient chacune **en place** sa ligne existante du `README.md` de série, sans ajouter ni déplacer de ligne ; la série ne porte aucun `_quarto.yml` (mesuré).

## Les cinq retenus, ce qui les fait passer (mesuré sur la source, 30/12 01:25Z)

Tous : noyau `python3`, **0 erreur** dans les sorties commitées, **7 à 20 cellules de code**, aucune bibliothèque tierce de calcul, **aucun tirage aléatoire**, **aucune lecture de fichier** (mesuré, assertion sur le code de chaque source). Quatre des cinq portent une seule cellule à sortie `image/*` (`matplotlib`, sans équivalent dans la bibliothèque standard .NET, donc **figure redessinée en SVG écrit à la main** — BCL seule, aucun paquet de tracé, comme les lots n°33 à n°36) ; SERRE-30b n'a aucune figure.

- **`SERRE-07-zeros-fonctions-l-gaps-gue`** (52 cellules, 20 de code) — « Zéros de fonctions L, gaps et statistique GUE ». Imports : `cmath`, `fractions`, `math`, `matplotlib.pyplot`. Figure : cellule 41. Identifiant `out` de la source : mot réservé C#, renommé là où il est déclaré (mesuré). Jumeau Rust sur `main` : oui.
- **`SERRE-16-fonctions-l-dirichlet-progression-premiers`** (47 cellules, 17 de code) — « Fonctions L de Dirichlet et théorème des progressions arithmétiques ». Imports : `cmath`, `itertools`, `math`, `matplotlib.pyplot`. Figure : cellule 27. Jumeau Rust : oui.
- **`SERRE-27-pell-fermat`** (36 cellules, 13 de code) — « Pell-Fermat : l'équation x² − d·y² = 1, fractions continues et unité fondamentale ». Imports : `math`, `matplotlib.pyplot`. Figure : cellule 19 (qui **imprime six lignes après `plt.show()`**, l'en-tête et le classement des cinq plus grandes unités fondamentales — le jumeau les rend à l'identique). Les unités fondamentales de `d = 61` atteignent 29 chiffres : `BigInteger`. Jumeau Rust : **non** (mesuré).
- **`SERRE-30-fonction-partition-nombres-pentagonaux`** (24 cellules, 11 de code) — « La fonction de partition p(n) par le théorème des nombres pentagonaux ». Imports : `math`, `matplotlib.pyplot`. Figure : cellule 13. Identifiant `out` : mot réservé C#, renommé (mesuré). Jumeau Rust : **non** (mesuré).
- **`SERRE-30b-identites-rogers-ramanujan`** (17 cellules, 7 de code) — « Identités de Rogers–Ramanujan : partitions espacées contre résidus prescrits ». Imports : `functools` seul. **Aucune figure** : portage standard à la BCL, sans accrétion. Jumeau Rust : oui.

**Ce que chaque cellule de figure trace et imprime (mesuré sur la source)** — la spec de chaque feuille le décrit en détail (histogramme des gaps normalisés contre Wigner et Poisson pour SERRE-07 ; deux panneaux de progressions arithmétiques `q = 4` et `q = 5` pour SERRE-16 ; nuage de points de l'unité fondamentale en échelle logarithmique pour SERRE-27 ; croissance de `p(n)` en échelle logarithmique pour SERRE-30). Trois des quatre cellules n'impriment rien (le jumeau y imprime les valeurs qu'il trace, comme les jumeaux de SERRE-17, 18 et 20 sur `origin/main`) ; celle de SERRE-27 imprime ses six lignes, reproduites à l'identique.

**Le piège de rédaction du lot n°36, toujours là (mesuré)** : le générateur épinglé tape « préambule » une cellule dont la première ligne est un `import` — c'est le cas des cellules de figure de SERRE-16, 27 et 30. Une spec qui laisserait ce typage passer ferait porter l'import « en tête du jumeau » et **perdre la figure et ses impressions**. Les specs de ce lot forcent ces cellules en « porté entièrement ».

## Amorce du spécifieur (les cinq, exécutées le 30/12 sur le siège ai-01)

L'amorce de chaque feuille a été écrite et **exécutée une fois** sous le noyau `.net-csharp` du siège ai-01 (SDK .NET 10.0.116, dotnet-interactive 1.0.712001), 0 erreur chacune, sortie observée citée dans la spec : `-1/30` (SERRE-07, fraction exacte de Bernoulli), `-1` puis `+1.0` (SERRE-16, caractère de Dirichlet au format signé — le `ToString` par défaut d'un `Complex` rend `<-1.0-00i; -+0.0+00i>`, mesuré), `(3, 2)` puis le produit des unités de `d = 61` à 29 chiffres (SERRE-27), `p(0)=1 | p(1)=1 | p(2)=2 | p(3)=3 | p(4)=5 | p(5)=7` (SERRE-30), `table = 1, 1, 1, 1, 2, 2, 3, 3, 4` puis `memo(0,0) = 1` (SERRE-30b, la table des partitions espacées de la source). Une sonde du pattern `PlotSvg` exécutée le même jour a bien rendu `image/svg+xml` (mesuré, 0 erreur).

## Bibliothèques nommées avant l'écriture (dans chaque spec)

La règle « bibliothèque SOTA d'abord » (25/12) s'applique à une source qui s'appuie sur une bibliothèque tierce ayant un équivalent .NET reconnu. Ces cinq sources ne s'appuient sur **aucune** bibliothèque tierce de calcul : leur équivalent est la bibliothèque standard .NET (BCL) seule.

1. **Aucun paquet NuGet, aucun pont** : ni `#r`, ni `#load`. Convention mesurée sur `origin/main` : les **33** jumeaux C# sous `SciencesCalcul/Mathematiques/` déclarent tous le noyau `.net-csharp`, s'exécutent avec **0 erreur** dans leurs sorties commitées, **31 sur 33** épinglent la culture invariante dans leur code. Jumeau de convention du dossier frère : `SciencesCalcul/Mathematiques/Grothendieck/GROTH-05b-GelfandKirillov-CSharp.ipynb` (blob `1f21f1425040`).
2. **`matplotlib` pour la figure seulement** (une cellule de figure par carnet, mesurée). `matplotlib` n'est **pas qualifié** sur la carte `docs/reference/dotnet-ecosystem-map.md` (CoursIA #34786) : pour le tracé, la carte donne le pattern SVG inline `PlotSvg`, zéro NuGet. Les quatre specs à figure sont donc déclarées **`from_scratch: true`** — accrétion « from scratch », bibliothèque standard .NET seule. La figure est redessinée en SVG écrit à la main dans le carnet C#, par le pattern des **5 jumeaux C# à figure de la série sur `origin/main`** (`SERRE-17`, `18`, `20`, `20b`, `20c` : une seule sortie `image/svg+xml` dans la cellule de figure, `record PlotSvg`, formateur enregistré, type préféré posé, `display(new PlotSvg(...))`, 0 erreur). SERRE-30b, sans figure, est un portage standard à la BCL.
3. **Refusés** : tout paquet NuGet (`MathNet.Numerics` compris), `pythonnet`, tout pont, tout paquet de tracé ; aucun réseau, aucun Lean, aucun accès au compendium privé.

## Conventions fixées des deux côtés (dans chaque spec)

- **Culture** : la culture courante du noyau `.net-csharp` du siège est `fr-FR` (mesuré le 27/12) ; la culture invariante est posée dans la première cellule de code et passée explicitement à chaque formatage.
- **Division et modulo de Python** : `//` et `%` de Python diffèrent de C# sur opérandes négatifs ; `FloorDiv` et `Mod` sont des fonctions nommées du carnet. La division `/` de Python 3 est flottante là où celle de C# est entière.
- **`repr` de Python** : formatage explicite (`True`/`False`, `None`, tuples, listes, dictionnaires) par des fonctions nommées.
- **Mots réservés de C#** : les identifiants de la source qui sont des mots réservés du compilateur (`out` dans SERRE-07 et SERRE-30, mesuré par AST) sont renommés là où ils sont déclarés, et la spec le dit au bon endroit.
- **Pièges d'idiome** : la spec de chaque carnet énumère, **mesuré sur sa source** et cellule par cellule, les constructions Python qui demandent une traduction en C# (littéraux imaginaires et `cmath` pour SERRE-07 et 16, `**`, `//`, `%`, `isqrt`, `gcd`, `comb`, `abs`, `sum`, `range`, `repr`, alignements de format, comprehensions, `zip`, `sorted`, booléens, `None`, `lru_cache` pour SERRE-30b).

## Feuilles

@@LEAVES@@

## Ce que chaque spec contient

- L'inventaire des cellules extrait **verbatim** du carnet source (arbre `origin/main` du clone du tapis au moment de la rédaction), l'objet, les « Cellules à porter » (index source, première ligne verbatim, archétype, équivalent .NET attendu), l'acceptation complète (parité hors du carnet — attestation `twin_pairs.d/` et garde `twin-parity-changed` —, aléa et figures mesurés, conventions, bibliothèques, dépendances, fratrie, tolérances), l'amorce exécutée, les exercices en stubs compilables `// TODO etudiant`.
- Le jumeau Rust de chaque carnet, quand il existe sur `origin/main` (SERRE-07, 16, 30b), y est nommé comme référence d'**idiomes** seulement, sans en copier les sorties ni ses crates.
- La fiche de paire créée porte `parity_level: semantic`, `engines:` par côté et `implementation_independence: independent-rewrite` ; pour SERRE-27 et SERRE-30, sans jumeau Rust, elle ne porte que les deux côtés Python et C#.
- **Les clauses par carnet sont mesurées, pas recopiées** : les objets nommés de la source (AST), les mots réservés qui la traversent, la première cellule de code, la cellule de figure et les pièges d'idiome sont extraits de la source au moment de la rédaction de la spec.

## Conditions (identiques aux lots n°31 à n°36)

1. **Jumeaux seulement** : chaque issue fille nomme son carnet Python source et la cible `…-CSharp.ipynb` à créer.
2. **Aucune dépendance** : bibliothèque standard .NET seule, nommée dans la spec ; une figure `matplotlib` par carnet (quatre carnets sur cinq), redessinée en SVG écrit à la main.
3. **Spec avant portage** : inventaire de cellules extrait verbatim du carnet source. Statut `[SPEC-DRAFT]` tant que l'adjoint n'a pas relu.
4. **Fiches de paire** : les cinq feuilles créent la fiche Python/C# (et Rust quand il existe, `semantic`) avec sa première attestation réelle.
5. **Liens entrants** `[jumeau C#]` ajoutés à la barre de navigation du carnet Python source et, pour les pages qui en ont un, à celle du jumeau Rust (markdown seul) ; ligne du `README.md` de série complétée en place, `_quarto.yml` inchangé (absent, mesuré).
6. **Exécution réelle** `.net-csharp`, zéro erreur, sorties commitées.

## Claim de la lane

`[CLAIMED] lane myia-ai-01:vllm` est posé sur **chaque feuille uniquement** (jamais sur cette issue de lot), avec le chemin de sa cible.

## Alternance

Ce lot C# (n°37) vient après le lot C# n°36. L'alternance un pour un entre lots Rust et lots C# est **suspendue pour une cause mesurée** (voir « La supply Rust ») : la supply Rust `std` de tout l'arbre est de deux carnets, et un portage Rust part d'un portage C# déjà fusionné. Elle reprend dès qu'un jumeau C# de la liste est sur `main`, ou dès qu'un lot Rust est rédigé sur `Infer-07b` et `ANALYSE-06` — les 16 pages `SAFE` du pré-vol de toute l'arborescence sont la réserve suivante.
