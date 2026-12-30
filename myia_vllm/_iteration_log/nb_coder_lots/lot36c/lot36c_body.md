Parent: #26510

**Lot :** « C# · vllm n°36 » — jumeaux C# de cinq carnets de la série `Serre100` (`MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/`), dont la source Python n'utilise que la bibliothèque standard Python, plus `matplotlib` pour une figure. **Huitième lot C# de la lane `myia-ai-01:vllm`**, après le lot n°35 (#35312, PR #35362), le lot n°34 (#35268, PR #35307) et le lot n°33 (#35161, PR #35275). Il vient dans l'ordre de numérotation de la série : **SERRE-02, 09, 21, 25, 26** — les cinq pages suivantes de `Serre100` qui n'ont pas encore de jumeau C# sur `origin/main`.

## Le point de départ, mesuré (30/12 00:20Z-00:45Z)

- **L'arbre** (`origin/main` du clone du tapis) : la série `SciencesCalcul/Mathematiques/Serre100/` compte **34 carnets `-Python.ipynb`**, dont **15 jumeaux C#** désormais sur `main` (01b, 04, 12, 13, 14, 15, 17, 18, 19, 20, 20b, 20c, 22, 28, 29 — les lots n°33, n°34 et n°35 sont mergés) et **26 jumeaux Rust** (compte corrigé le 30/12 : 17 était un mauvais compte, recompté à 26 sur ce même arbre).
- **La supply Rust, remesurée ce cycle** : un portage Rust part du portage C# — le générateur épinglé refuse une spec Rust dont le jumeau C# n'est pas sur la branche de référence. Mesure de ce cycle, sur **339 pages** des séries `SymbolicAI/`, `Search/` et `ML/` encore sans jumeau Rust : **3** passent un pré-vol de portabilité (aucun tirage, aucune horloge, aucune lecture de fichier, aucune bibliothèque tierce de calcul), et **aucune** n'appartient à un lot de la lane. Sur la série `Serre100` elle-même, `SERRE-27` et `SERRE-30` sont sans jumeau Rust : elles sont admissibles en C# et entrent dans le lot n°37 (#35751) — *corrigé le 30/12 : cette phrase les disait « écartées, faute de jumeau Rust de référence », la règle du générateur est l'inverse* ; `SERRE-05` est écartée pour ses cartes de chaleur `numpy`. **L'alternance Rust / C# reste donc suspendue, pour la cause mesurée du 28/12** : la supply Rust `std` de tout l'arbre est de deux carnets (`Infer-07b`, `ANALYSE-06`), et les jumeaux C# qui la débloqueraient ne sont pas encore fusionnés.
- **Ce qui a été fait ce cycle pour que le tapis ne consomme plus de siège en pure perte** : les six grains Rust nourris à 21:25Z depuis les lots de station sans spec par page ont rendu **1 fait pour 8 échecs**, tous en `gates-failed:rust-conformance` (`spec_tolerances: 0` — la spec ne déclare aucune tolérance, donc la porte compare à égalité stricte) : tirages de Monte-Carlo, durées mesurées, comptes dépendants du checkout (`Total lakes: 51` contre `50` — index périmé), et bibliothèques à moteur externe. Un pré-vol de portabilité (lecture statique de la source, zéro jeton modèle) est désormais appliqué avant tout nourrissage : **une page qui tire au sort, qui mesure une durée, qui lit le disque ou qui s'appuie sur un moteur externe ne passe pas en l'état** — elle exige une ligne de tolérance dans sa spec, ou une réécriture.
- **Sélection purement mécanique** : ce lot est auto-approvisionné, comme les lots n°28 à n°35. La recherche des cibles déjà ouvertes sur la plateforme est laissée à l'éditeur au moment de la publication — ce lot ne l'a pas faite et ne l'affirme pas.
- **Voisinage** : les cinq feuilles modifient chacune **en place** sa ligne existante du `README.md` de série, sans ajouter ni déplacer de ligne ; la série ne porte aucun `_quarto.yml` (mesuré).

## Les cinq retenus, ce qui les fait passer (mesuré sur la source, 30/12 00:40Z)

Tous : noyau `python3`, **0 erreur** dans les sorties commitées, **9 à 15 cellules de code**, aucune bibliothèque tierce de calcul, un seul tirage de figures — `matplotlib`, sans équivalent dans la bibliothèque standard .NET, donc **figure redessinée en SVG écrit à la main** (BCL seule, aucun paquet de tracé, comme les lots n°33 et n°34) —, **aucun tirage aléatoire**, **aucune lecture de fichier**, et un **jumeau Rust dans le même dossier** (le générateur épinglé l'exige : un portage Rust part du portage C#).

- **`SERRE-02-valeurs-zeta-multiples-finies`** (36 cellules, 14 de code) — « 2. Valeurs zêta multiples finies — l'anneau des adèles du pauvre » : sommes zêta multiples finies, anneau des adèles élémentaire. Imports : `fractions`, `math`, `matplotlib.pyplot`. Figure : cellule 24. Première cellule de code : `from math import comb`.
- **`SERRE-09-congruences-tau-lacunarite-delta`** (25 cellules, 9 de code) — « τ de Ramanujan — congruences, borne de Deligne, et la lacunarité qui s'arrête aux portes de Δ » : congruences de Ramanujan, borne de Deligne, lacunarité de la suite τ. Imports : `math`, `matplotlib`, `matplotlib.pyplot`. Figure : cellule 12. Première cellule de code : `N = 600  # horizon de calcul : tous les tau(n) pour n <= N`.
- **`SERRE-21-operateurs-hecke-formes-modulaires`** (39 cellules, 15 de code) — « Serre 100 — 21 · Les opérateurs de Hecke, calculés » : opérateurs de Hecke sur les formes modulaires, tables de coefficients. Imports : `fractions`, `math`, `matplotlib`, `matplotlib.pyplot`. Figure : cellule 34. Première cellule de code : `N_MAX = 800  # degre maximal conserve dans les q-developpements`.
- **`SERRE-25-groupe-galois-calcule`** (36 cellules, 13 de code) — « 25 - Le groupe de Galois calculé : l'étau des types de décomposition » : types de décomposition, embrouillards de Galois. Imports : `cmath`, `collections`, `fractions`, `itertools`, `math`, `matplotlib.pyplot`. Figure : cellule 11. Première cellule de code : `import math`.
- **`SERRE-26-trois-carres-legendre`** (30 cellules, 11 de code) — « 26 - Le théorème des trois carrés de Legendre » : critère des trois carrés de Legendre, formes quadratiques. Imports : `fractions`, `math`, `matplotlib.pyplot`. Figure : cellule 13. Première cellule de code : `import math`.

**Ce que chaque cellule de figure trace et imprime (mesuré sur la source, 30/12 00:50Z)** — la spec de chaque feuille le décrit, pour que le porteur n'ait pas à le deviner :

- `SERRE-02`, cellule 24 — deux panneaux : la somme tronquée `sum(1/k^2 pour k < p)` par premier `p` avec la cible `pi^2/6` en pointillés, et le premier chiffre p-adique de `H^(2)_{p-1}` par premier `p`. **Imprime trois lignes avant `plt.show()`** (l'écart à `pi^2/6` au format `{:.2e}`, la liste des dix derniers chiffres p-adiques au `repr` de Python, puis la phrase littérale sur l'ombre p-adique).
- `SERRE-09`, cellule 12 — un nuage de points des rapports `|tau(p)| / (2 p^{11/2})` pour les premiers `p <= 300`, avec la borne de Ramanujan–Deligne `r = 1` en pointillés. **Imprime quatre lignes avant le tracé** (nombre de premiers testés, ratio max et ratio min au format `{:.4f}`, borne violée ou non).
- `SERRE-21`, cellule 34 — deux panneaux : le rapport mesuré `|tau(p)| / (2 p^(11/2))` avec la ligne `1.0` et l'échelle `0.0 .. 1.08`, puis les trois répartitions cumulées (Sato-Tate, uniforme en pointillés, mesure en escalier) en `theta / pi`. **N'imprime rien** (mesuré : aucun flux texte) : le jumeau n'y reproduit aucune ligne de la source ; il y imprime les valeurs qu'il trace et affiche la figure.
- `SERRE-25`, cellule 11 — un tracé en escalier de l'ordre du candidat minimal par nombre de premiers écoutés, et `4 x (nombre de types observes)` en pointillés, graduations `2..24`, ligne grise à `8`. **Imprime deux lignes après `plt.show()`** (le saut d'ordre `4 -> 8` au 3ᵉ premier écouté, et le verdict final).
- `SERRE-26`, cellule 13 — la densité cumulée des exclus `4^a(8b+7)` aux neuf paliers `10..100000`, en échelle log sur `n`, avec `1/6` en pointillés. **N'imprime rien** (mesuré) : comme pour `SERRE-21`.

**Un piège de rédaction, mesuré** : le générateur épinglé tape « préambule » une cellule dont la première ligne est un `import` — c'est le cas des cellules de figure de `SERRE-09`, `SERRE-21`, `SERRE-25` et `SERRE-26`. Une spec qui laisserait ce typage passer ferait porter l'import « en tête du jumeau » et **perdre la figure et ses impressions**. Les cinq specs de ce lot forcent donc ces cellules en « porté entièrement ».

**Ce qui reste pour un lot ultérieur, dans l'ordre de numérotation** : `SERRE-30b-identites-rogers-ramanujan` (sans figure, admissible), `SERRE-31-squelette-soule-sl3` (deux figures). `SERRE-05`, `SERRE-27` et `SERRE-30` sont admissibles mais **sans jumeau Rust** sur `main`. *Corrigé le 30/12 : la phrase disait que le générateur épinglé refusait la spec tant que ce jumeau n'existe pas ; mesuré dans `nb_coder_blank_spec.check_refusals` (harnais `1a9ef9af`, lignes 892-899) : il refuse une spec **Rust** dont le jumeau C# n'est pas sur la référence, et une spec **C#** quand le jumeau Rust **est** sur la référence. `SERRE-07`, `16`, `27` et `30` entrent donc dans le lot n°37 (#35751).*

## Bibliothèques nommées avant l'écriture (dans chaque spec)

La règle « bibliothèque SOTA d'abord » (25/12) s'applique à une source qui s'appuie sur une bibliothèque tierce ayant un équivalent .NET reconnu. Ces cinq sources ne s'appuient sur **aucune** bibliothèque tierce de calcul : leur équivalent est la bibliothèque standard .NET (BCL) seule.

1. **Aucun paquet NuGet, aucun pont** : ni `#r`, ni `#load`. Convention mesurée sur `origin/main` (arbre `0626a7fd7f`) : les **33** jumeaux C# sous `SciencesCalcul/Mathematiques/` déclarent tous le noyau `.net-csharp`, s'exécutent avec **0 erreur** dans leurs sorties commitées, **31 sur 33** épinglent la culture invariante dans leur code, 2 portent une ligne `#r` et 1 un `#load`. Jumeau de convention du dossier frère : `SciencesCalcul/Mathematiques/Grothendieck/GROTH-05b-GelfandKirillov-CSharp.ipynb` (blob `1f21f1425040`, 42 cellules, 13 de code, noyau `.net-csharp`, 0 erreur).
2. **`matplotlib` pour la figure seulement** (une cellule de figure par carnet, mesurée). `matplotlib` n'est **pas qualifié** sur la carte `docs/reference/dotnet-ecosystem-map.md` (règle « bibliothèque SOTA d'abord », CoursIA #34786) : pour le tracé, la carte donne le pattern SVG inline `PlotSvg`, zéro NuGet (`ScottPlot` y est candidat, non qualifié). Les cinq specs sont donc déclarées **`from_scratch: true`** — accrétion « from scratch », bibliothèque standard .NET seule — et non en portage standard : c'est le seul libellé que le générateur épinglé `1a9ef9af` accepte pour une source dont une racine tierce n'a pas de ligne qualifiée (mesuré : sans ce drapeau, il refuse la spec — « à qualifier d'abord — racines tierces sans ligne Bibliothèques NuGet : matplotlib »). La figure est redessinée en SVG écrit à la main dans le carnet C#, par le pattern des **5 jumeaux C# à figure de la série `Serre100` sur `origin/main`** (`SERRE-17`, `18`, `20`, `20b`, `20c` — 5 sur 15 : une seule sortie `image/svg+xml` dans la cellule de figure, `record PlotSvg`, formateur enregistré pour `image/svg+xml`, type préféré posé, `display(new PlotSvg(...))`, 0 erreur).
3. **Refusés** : tout paquet NuGet (`MathNet.Numerics` compris), `pythonnet`, tout pont, tout paquet de tracé ; aucun réseau, aucun Lean, aucun accès au compendium privé.

## Conventions fixées des deux côtés (dans chaque spec)

- **Culture** : la culture courante du noyau `.net-csharp` du siège est `fr-FR` (mesuré le 27/12) ; la culture invariante est posée dans la première cellule de code et passée explicitement à chaque formatage.
- **Division et modulo de Python** : `//` et `%` de Python diffèrent de C# sur opérandes négatifs ; `FloorDiv` et `Mod` sont des fonctions nommées du carnet. La division `/` de Python 3 est flottante là où celle de C# est entière.
- **`repr` de Python** : formatage explicite (`True`/`False`, `None`, tuples, listes, dictionnaires) par des fonctions nommées.
- **Mots réservés de C#** : les identifiants de la source qui sont des mots réservés du compilateur sont renommés là où ils sont déclarés, et la spec le dit au bon endroit (mesuré par AST sur chaque source).
- **Pièges d'idiome** : la spec de chaque carnet énumère, **mesuré sur sa source** et cellule par cellule, les constructions Python qui demandent une traduction en C# (`**`, `//`, `%`, `isqrt`, `gcd`, `comb`, `abs`, `sum`, `range`, `repr`, largeurs de format, comprehensions, `zip`, `sorted`, booléens, `None`).

## Feuilles

@@LEAVES@@

## Ce que chaque spec contient

- L'inventaire des cellules extrait **verbatim** du carnet source (arbre `origin/main` du clone du tapis au moment de la rédaction), l'objet, les « Cellules à porter » (index source, première ligne verbatim, archétype, équivalent .NET attendu), l'acceptation complète (parité hors du carnet — attestation `twin_pairs.d/` et garde `twin-parity-changed` —, aléa et figures mesurés, conventions, bibliothèques, dépendances, fratrie, tolérances), les exercices en stubs compilables `// TODO etudiant`.
- Le jumeau Rust de chaque carnet sur `origin/main` est nommé comme référence d'**idiomes** seulement, sans en copier les sorties ni ses crates.
- La fiche de paire créée porte `parity_level: semantic`, `engines:` par côté et `implementation_independence: independent-rewrite`.
- **Les clauses par carnet sont mesurées, pas recopiées** : les objets nommés de la source (AST), les mots réservés qui la traversent, la première cellule de code, la cellule de figure et les pièges d'idiome sont extraits de la source au moment de la rédaction de la spec.

## Conditions (identiques aux lots n°31 à n°35)

1. **Jumeaux seulement** : chaque issue fille nomme son carnet Python source et la cible `…-CSharp.ipynb` à créer.
2. **Aucune dépendance** : bibliothèque standard .NET seule, nommée dans la spec ; une figure `matplotlib` par carnet, redessinée en SVG écrit à la main.
3. **Spec avant portage** : inventaire de cellules extrait verbatim du carnet source. Statut `[SPEC-DRAFT]` tant que l'adjoint n'a pas relu.
4. **Fiches de paire** : les cinq feuilles créent la fiche Python/Rust/C# (`semantic`) avec sa première attestation réelle.
5. **Liens entrants** `[jumeau C#]` ajoutés au carnet Python et au jumeau Rust (barre de navigation, markdown seul), ligne du `README.md` de série complétée en place, `_quarto.yml` inchangé.
6. **Exécution réelle** `.net-csharp`, zéro erreur, sorties commitées.

## Claim de la lane

`[CLAIMED] lane myia-ai-01:vllm` est posé sur **chaque feuille uniquement** (jamais sur cette issue de lot), avec le chemin de sa cible.

## Alternance

Ce lot C# (n°36) vient après les lots C# n°35, n°34 et n°33. L'alternance un pour un entre lots Rust et lots C# est **suspendue pour une cause mesurée** (voir « La supply Rust, remesurée ce cycle ») : la supply Rust `std` de tout l'arbre est de deux carnets, et un portage Rust part d'un portage C# déjà fusionné. Elle reprend dès qu'un jumeau C# de cette liste est sur `main`, ou dès qu'un lot Rust est rédigé sur `Infer-07b` et `ANALYSE-06`.
