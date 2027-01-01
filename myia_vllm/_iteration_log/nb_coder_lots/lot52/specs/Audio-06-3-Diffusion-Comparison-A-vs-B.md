[SPEC-DRAFT] Audio-06-3-Diffusion-Comparison-A-vs-B : portage C# (jumeau .net-csharp, BCL seule)

Cible : `MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/Audio-06-3-Diffusion-Comparison-A-vs-B-CSharp.ipynb`

Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362

## Objet

Jumeau C# du carnet `Audio-06-3-Diffusion-Comparison-A-vs-B` : le comparatif chiffré **Bloc A (from scratch)** vs **Bloc B (SOTA pré-entraîné)** de la pile audio. La page ne calcule rien : elle **recopie des mesures first-hand** relevées dans quatre carnets amont (A.1, A.2, B.4, B.5) dans un dictionnaire `data`, puis imprime un **tableau croisé** de dix lignes (deux blocs thématiques), un séparateur de 78 caractères et trois notes de bas de tableau.

**Ce que dit la source, mesuré cellule par cellule** (dump `D:/vllm/.tmp/cslot52/Audio-06-3-Diffusion-Comparison-A-vs-B-Python.txt`, carnet relu sur le clone en lecture seule `D:/Production/nbcoder/coursia-tapis`, `HEAD` = `origin/main` = `73ee3a6af409cce21d831c77201e68128e1f71a4`, blob source `aa1a592e870522d9d62eb6dd66a43e66b5cec532`) :

- **17 cellules** : **16 markdown** (0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16) et **une seule cellule de code, l'index 8**. Ni ajout ni retrait : le jumeau garde les 17 cellules, les mêmes index et les mêmes types.
- **Racines importées, cellule par cellule** : la cellule 8 importe **`json`** (une seule racine, une seule ligne d'import) et **ne s'en sert pas** — le jumeau n'a donc **aucun besoin de sérialisation** et **aucune racine NuGet à qualifier** : la racine `json` est une bibliothèque standard Python, sans équivalent à brancher. **BCL seule.**
- **Aucune figure** (la source ne trace rien), **aucun tirage aléatoire**, **aucune lecture de fichier**, **aucun appel réseau**, **aucune mesure de temps** (mesuré, cellule 8). Les règles d'échelle, de quatre limites, de `record PlotSvg` et d'aléa sont donc **sans objet**, et **aucune tolérance d'environnement** n'est nécessaire.
- **Les trois exercices de la page (cellules 12, 13, 14) sont des exercices de LECTURE, en markdown** : ils demandent de relire les sorties commitées des carnets amont, pas d'exécuter du code. Il n'y a **aucune cellule d'exercice de code** dans cette page : **aucun stub, aucune ligne `Exercice a completer`** dans le jumeau (le jumeau Rust de cette page n'en a pas davantage — mesuré, 17 cellules dont une seule de code).

**La difficulté propre de la page est la mise en page, pas le calcul.** La source imprime des colonnes alignées (`{libelle:38}`, deux cellules de 22 caractères) et **tronque** les valeurs trop longues (`{valeur:22.22}`) : « diffusers + transformers » devient « diffusers + transforme », « selon subset (entrain.) » devient « selon subset (entrain. ». Les mesures, elles, sont déjà faites ailleurs : le jumeau les **rejoue**, il ne les recalcule pas.

**Les exceptions de prose, une par une** (deux, et deux seulement) :

- **Cellule 0 (barre de navigation)** : on ajoute le lien entrant vers le jumeau C# (mesure ci-dessous dans « Règles de portage »).
- **Cellule 12 (énoncé de l'exercice 1)** : l'énoncé nomme l'API Python `print(...)` ; il est réécrit en objet C# (`Console.WriteLine(...)`). **Précedent mesuré** : le jumeau Rust de CETTE page écrit `println!(...)` au même endroit (cellule 12 du jumeau Rust). Le reste de la cellule est repris mot pour mot.
- **Il n'y a pas de cellule « Versions » dans la source** (mesuré : les 16 cellules markdown sont listées ci-dessus, aucune ne porte la mention « Pas de jumeau C# ») : rien à réécrire de ce côté, et le jumeau C# n'ajoute pas de telle cellule.

**Jumeau Rust déjà livré, hors périmètre** : `Audio-06-3-Diffusion-Comparison-A-vs-B-Rust.ipynb` (blob `874a9b55e6128b1d73462fb433ead608012e3f2c`, introduit par le commit `ac2135157ec`, PR #34932). On ne touche à aucune de ses cellules ; il sert de **référence de prose** (barre de navigation, réécriture de l'énoncé d'exercice 1) et de **contre-exemple de rendu des flottants** (voir « Tolerances »).

**Dépendances mesurées** : `json` (importé, inutilisé) — bibliothèque standard Python, aucun équivalent NuGet requis ; accrétion from scratch.

## Cellules à porter

| Index source | Première ligne (verbatim) | Archétype | Équivalent .NET attendu |
|---|---|---|---|
| 8 | `import json` | données + tableau | **un `record` par bloc** (`MesuresA1`, `MesuresA2`, `MesuresB4`, `MesuresB5`, tous dérivés d'un `record` `MesuresBloc` qui porte les six mesures communes) et **`Dictionary<string, MesuresBloc> data`** — le nom `data` et les noms de propriétés sont **les clés du dictionnaire source, conservées telles quelles** (`LOC_impl`, `encodeur_params`, `MCD_initial_dB`, `VRAM_GiB`, … : ce sont des identifiants C# valides, et la prose des cellules 0, 7 et 16 qui parle du « dictionnaire `data` » reste alors exacte). Les mesures `double` de la source restent des `double` ; les entiers restent des entiers (`long` pour les trois compteurs de paramètres, `int` pour le reste). Impression par `Console.WriteLine` : séparateur de 78 `=`, en-tête `Critere` / `Bloc A (scratch)` / `Bloc B (SOTA)` sur 38 + 22 + 22, dix lignes de tableau sur 38 + 22 + 22, trois notes. **Truncature à 22 caractères** comme la source (`{valeur:22.22}`) : deux cellules tronquées, « diffusers + transforme » et « selon subset (entrain. ». |
| 0 | `# Comparaison Bloc A (from scratch) vs Bloc B (SOTA) — Audio` | titre + navigation | barre de navigation **mesurée** (voir « Règles de portage ») + le lien entrant vers le jumeau C# ; le reste de la cellule (Contexte, Plan) est repris mot pour mot. |
| 12 | `### Exercice 1 — lecture du tableau comparatif` | exercice de lecture (markdown) | `print(...)` devient `Console.WriteLine(...)` ; le reste de la cellule, y compris « le dictionnaire `data` », est repris mot pour mot. |

Les **quatorze** autres cellules markdown — **1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 13, 14, 15, 16** — sont reprises **mot pour mot**, y compris leurs accents, leurs tirets et la ponctuation française. En particulier : la cellule 5 et la cellule 6 nomment `diffusers.AudioLDMPipeline` et les projets `diffusers` / `transformers` : ce sont des **projets externes** (les carnets Bloc B, qui restent en Python), pas des objets du jumeau — **ne pas les remplacer** par un équivalent .NET qui n'existe pas. La cellule 7 et la cellule 16 parlent du « dictionnaire `data` » : exact pour le jumeau, qui garde ce nom.

## Sortie observée

**Amorce exécutée** : `D:/vllm/.tmp/cslot52/Audio-06-3-Diffusion-Comparison-A-vs-B_amorce.csx` → sortie `D:/vllm/.tmp/cslot52/Audio-06-3-Diffusion-Comparison-A-vs-B_amorce.out` (SDK .NET 10, `dotnet-script`, BCL seule, aucun `#r`, aucun NuGet). **Code de sortie 0, sortie d'erreur vide.** L'amorce rejoue la cellule 8 dans l'ordre, avec les mêmes instructions d'affichage, et porte six contrôles « Exige : … » (voir « Règles de portage »).

**Comparaison ligne à ligne** avec les sorties commitées de la source (24 lignes de sortie, `----- OUTPUT (stream) -----` du dump ; les 24 lignes ont été relues dans le carnet commité lui-même, blob `aa1a592e870522d9d62eb6dd66a43e66b5cec532`, et sont identiques au dump) : **24 lignes comparées, 23 identiques, 1 écart** — l'écart de la ligne 6 est **une mise en page**, pas une valeur (voir « Tolerances »). Les fins de ligne de l'amorce sont `\r\n` (sortie console Windows) ; la comparaison se fait après normalisation `\r\n` → `\n`, comme la garde de parité.

Sortie de l'amorce, verbatim (24 lignes) :

```text
==============================================================================
Critere                                Bloc A (scratch)       Bloc B (SOTA)         
==============================================================================

-- Chaine AudioLDM (texte -> audio) --
lignes de code coeur                   472 (A.1)              8 (B.4)               
parametres (M)                         ~0.06 (A.1)            421 (B.4)             
MCD qualite (dB)                       A.1: latent sigma 0.69 20.7 (distrib.)       
dependance                             torch + torchaudio     diffusers + transforme

-- Chaine vocodeur (mel -> waveform) --
lignes de code coeur                   173 (A.2)              3 (B.5)               
parametres (M)                         30.76 (A.2)            13.94 (B.5)           
MCD qualite (dB)                       71.58 -> entrain.      8.93 (B.5)            
latence inference                      selon subset (entrain. 25 ms chaud (B.5)     
VRAM (GiB)                             CPU ou GPU modeste     0.11 (B.5)            
dependance                             torch + torchaudio     transformers + torch  

==============================================================================
Notes :
 - Bloc A mesure la *comprehension* (chaque couche est lisible et modifiable).
 - Bloc B mesure la *production* (qualite native, latence, determinisme industriel).
 - Le facteur ~59x d abstraction de B.4 vs A.1 documente la barriere du SOTA.
==============================================================================
```

**Attention à la lecture de ce bloc** : il est **verbatim**, **espaces terminaux compris** (l'en-tête et les dix lignes de tableau sont complétées à 38 / 22 / 22 caractères, donc plusieurs lignes finissent par des espaces). **Le fichier `.out` fait foi** : c'est lui, octet pour octet, que le jumeau doit reproduire. La ligne `parametres (M)` de la section « Chaine AudioLDM » porte `421 (B.4)` dans le jumeau C# (le `.out`), là où la source porte `421.0 (B.4)` — **la valeur est la même** (421,0 M), **la mise en page est celle de .NET** (voir « Tolerances »).

**Ce que l'amorce prouve** : (1) les **formes** — alignements 38 / 22 / 22, troncature à 22, séparateur de 78 `=` ; (2) les **valeurs** des dix lignes du tableau, chacune calculée à partir des enregistrements du dictionnaire, jamais recopiée d'une sortie ; (3) la **cohérence interne** des mesures (contrôles « Exige » ci-dessous) ; (4) le **rendu .NET** des sept `double` imprimés.

**Ce que l'amorce ne prouve pas** (à faire par le codeur) : les liens entrants (barre de navigation et `README.md`), la relecture des seize cellules markdown, le contenu exact des seize cellules markdown dans le carnet produit.

## Règles de portage

**La règle du 31/12, à écrire dans le carnet et à appliquer dans le code** :

> **Les nombres et les verdicts sont ceux du Python, pas la mise en page.** Un booléen, un tuple, un `record`, un dictionnaire s'affichent **comme .NET les écrit**, et **aucune classe utilitaire ne sert à imiter les formes Python**. Une fonction reste dans la **cellule dont le texte l'explique**.

Concrètement, pour cette page :

- **Aucune classe utilitaire** qui réimprime la syntaxe Python. Pas de `Formes`, pas de `FormeBooleen`, pas de classe qui « rend un dictionnaire comme Python le rend ». Les seuls aides admis sont des **formats de nombre et d'alignement**, en `CultureInfo.InvariantCulture` : alignement à gauche sur 38, troncature-puis-complémentation à 22, rendu d'un `double`. Le jumeau Rust de CETTE page, lui, a écrit une fonction `decimal(x: f64)` qui **reproduit le `repr` de Python** (chiffres les plus courts, point décimal toujours présent) pour obtenir `421.0` : **le jumeau C# ne fait pas cela** — il rend `421` et déclare l'écart en tolérance. C'est une divergence d'idiome **voulue et documentée** entre les deux jumeaux, pas une erreur de valeur.
- **Culture invariante** : la cellule de code pose `CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;` et `CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;`, et chaque formatage passe `CultureInfo.InvariantCulture` explicitement. Aucun accent ni séparateur décimal local ne doit apparaître dans la sortie.
- **Règle du silence** : une cellule muette n'imprime **rien**. Ici, **une seule cellule imprime** (la cellule 8) et **seule** elle : pas de `Console.WriteLine` parasite, pas de ligne de séparation ajoutée, pas de « blanche » de fin. Les seize cellules markdown n'impriment rien.
- **Sort des exercices** : **aucun** — les trois exercices de la page sont de la lecture, en markdown (cellules 12, 13, 14). Aucun stub, aucune ligne `Exercice a completer`, aucun `// TODO etudiant`. La consigne de l'exercice 1 (cellule 12) est réécrite en objet C# : `print(...)` → `Console.WriteLine(...)` (et rien d'autre dans cette cellule).
- **Aucune constante recopiée d'une sortie Python** : les seules constantes du jumeau sont **celles de la source** — les quatre noms de carnets, les mesures du dictionnaire `data` (48, 24, 24, 24, 0, 472, 7216, 7240, 47296, 40, 13.72, 0.695 ; 54, 21, 33, 21, 0, 173, 30.76, 71.58, 32.31, 256 ; 35, 15, 20, 15, 0, 8, 125.3, 185.0, 55.4, 55.3, 421.0, 20.7, 14.8 ; 42, 15, 27, 15, 0, 3, 13.94, 8.93, 4.9, 4.0, 0.25, 25, 0.11, 122.3), les libellés de colonnes et de lignes, les quatre chaînes de dépendance, les trois notes de bas de tableau et le `~` des valeurs approximatives. Les valeurs **affichées** (472, 8, 421, 20.7, 173, 3, 30.76, 13.94, 71.58, 8.93, 25, 0.11) sont des **sorties**, pas des constantes recopiées.
- **Seconde route pour chaque valeur affichée** (écrite en clair dans la cellule 8, sous la forme `// Exige : …`), six contrôles qui comparent **deux routes du jumeau** (jamais le jumeau à une sortie Python) et ne bloquent pas l'apprenant : (1) `cells = code + markdown` et `exec = code`, `errors = 0` pour chacun des quatre blocs ; (2) `encodeur_params + decodeur_params + UNet_params = 61752`, le total annoncé dans la prose de la cellule 2 ; (3) la valeur « ~0.06 (A.1) » est l'arrondi à deux décimales du total du Bloc A.1 en millions (`61752 / 1e6 = 0.061752`) ; (4) la valeur « A.1: latent sigma 0.69 » est l'arrondi à deux décimales du rapport sigma mesuré (`0.695`) ; (5) le facteur « ~59x » des notes est `LOC_impl(A.1) / LOC_appel_industriel(B.4) = 472 / 8 = 59` ; (6) le total « ~421 M » du Bloc B.4 est la somme des quatre sous-composants (`125.3 + 185.0 + 55.4 + 55.3 = 421`, mesuré exact). Un septième contrôle de forme est possible : chaque ligne du tableau fait **exactement 84 caractères** (38 + 1 + 22 + 1 + 22).
- **Piège .NET mesuré** : `Math.Round(0.695, 2)` vaut **0.7** en .NET (arrondi par mise à l'échelle), là où Python donne `0.69` ; l'arrondi IEEE correct s'obtient par le **format** `ToString("F2", CultureInfo.InvariantCulture)`, qui donne bien `0.69` (mesuré). Les contrôles (3) et (4) doivent donc passer par le format `F2`, **pas** par `Math.Round`.
- **Identifiants** : `data` (le dictionnaire), `A1`, `A2`, `B4`, `B5` (les quatre enregistrements, extracted du dictionnaire comme dans la source) et les noms de propriétés, qui sont **les clés de la source**, conservées telles quelles. Aucun identifiant de la source n'est absent du jumeau.
- **Structure** : mêmes cellules que la source, mêmes index et mêmes types (17 cellules : 16 markdown, 1 code). Les `using`, la culture invariante et les aides de format s'écrivent dans la **cellule de code** (cellule 8), avant leur premier usage, sans produire de sortie propre. Les types (`record`) sont déclarés dans cette même cellule, **après** les instructions (le noyau `.net-csharp` partage un seul espace de noms entre les cellules).
- **Noyau** : `.net-csharp`, cellule de code **exécutée** (sortie non vide), aucun avertissement, `git diff --check` propre.
- **Bibliothèque standard .NET seule** : aucun `#r`, aucun `#load`, aucun paquet NuGet, aucun pont Python.NET, aucun réseau, aucune lecture de fichier dans le carnet.
- **Barre de navigation** (mesurée, cellule 0 de la source) :
  `**Navigation :** [<< 06-2 - Le vocodeur pré-entraîné : le geste industriel](Audio-06-2-Vocodeur-SOTA-Python.ipynb) | [Index](../README.md) | [jumeau Rust](Audio-06-3-Diffusion-Comparison-A-vs-B-Rust.ipynb)`
  → dans le **jumeau C#** (cellule 0), on ajoute à la suite du lien vers le jumeau Rust, séparé par ` | ` : ` | [jumeau C#](Audio-06-3-Diffusion-Comparison-A-vs-B-CSharp.ipynb)`. **Même ajout, une seule fois, dans le carnet Python source** (cellule 0) : c'est le **lien entrant** vers le jumeau C#, comme dans le lot n°42 (mesuré). Point de comparaison : la barre du **jumeau Rust** de cette page (mesurée) remplace son auto-lien par `[Jumeau Python]` ; les deux jumeaux ont donc des barres différentes, ce qui est assumé.
- **`README.md` du dossier `MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/`** (blob `8111f4ebd0ea1abbf512760a7bf77e3f4994b57b`), **ligne 8** (mesurée) : `... Le carnet [A-vs-B](Audio-06-3-Diffusion-Comparison-A-vs-B-Python.ipynb) · [jumeau Rust](Audio-06-3-Diffusion-Comparison-A-vs-B-Rust.ipynb) rassemble ensuite les comparaisons. ...` → ajouter ` · [jumeau C#](Audio-06-3-Diffusion-Comparison-A-vs-B-CSharp.ipynb)` **à la suite du lien du jumeau Rust**, dans la même phrase, une seule ligne modifiée, rien déplacé.
- **Attestation** : après relecture et ré-exécution, `python scripts/notebook_tools/check_twin_parity.py --update --pair "Audio-06-3-Diffusion-Comparison-A-vs-B" --by myia-ai-01:vllm` (fiche de paire à créer dans `scripts/notebook_tools/twin_pairs.d/`, triplet python / csharp / rust, `known_differences` : le rendu des `double` entiers, `421` côté C# contre `421.0` côté Python et Rust). La parité vit **hors** du carnet.
- **Le jumeau Rust n'est pas dans le périmètre** : aucune de ses cellules n'est modifiée.

## Tolerances

| Cellule | Grandeur comparée | Raison |
|---|---|---|
| 8 | rendu du `double` `total_M` du Bloc B.4 dans la ligne « parametres (M) » de la section « Chaine AudioLDM » | **mise en page, pas valeur** : la source imprime `421.0 (B.4)` (`str()` d'un flottant Python, qui garde la décimale) ; le jumeau C# rend `421 (B.4)` (`double.ToString()` de .NET, culture invariante). **La valeur est identique** (421,0 M paramètres, contrôlé par la seconde route : `125.3 + 185.0 + 55.4 + 55.3 = 421`). Le jumeau Rust de cette page, lui, reproduit `421.0` par une aide `decimal(x: f64)` — **divergence d'idiome entre jumeaux, assumée** : le jumeau C# n'imite pas le `repr` de Python (règle du 31/12), il rend la collection à la .NET. |

**Toutes les autres lignes** de la cellule 8 — l'en-tête, le séparateur, les dix lignes du tableau, les trois notes (23 lignes sur 24) — sont **comparées caractère par caractère**, y compris les espaces terminaux de remplissage. **Aucune autre tolérance** : la page ne lit aucun fichier, ne tire pas au hasard, n'appelle aucun service et ne mesure aucune durée ; **aucune cellule de code n'est muette** (la cellule 8 est la seule, et elle imprime) ; **aucun exercice de code** (les trois exercices sont en markdown) ; **aucune figure**.
