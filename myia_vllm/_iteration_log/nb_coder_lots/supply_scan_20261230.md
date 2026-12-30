# Approvisionnement Rust du tapis nb_coder — lecture du 30/12 13:10-13:30Z

Complète [`lot40/README.md`](lot40/README.md) (« approvisionnement ») et la fiche mémoire
`gotcha-rust-lot-supply-20261230`. Mesures de première main sur `origin/main` de `D:/CoursIA`
(`git ls-tree` / `git show`, clone d'une autre lane **jamais** modifié) et deux recherches de
revendication GitHub (la requête exacte que `pubx.py` joue à la feuille : **nom de fichier seul,
corps ET commentaires**).

## 1. Le tapis est à vide — la cause est l'approvisionnement, pas un frein

`cycle_check.py belt` (30/12 13:11:52Z) : `LOOK supply: None pending in the queue, 0 waiting in the
feeder (open a batch under 5)` ; porte **verte**, mémoire hôte **VERT** (commit 60,91 %), 281 faits /
117 échecs / 10 retirés / 3 remplacés, dernier tick `worktree-released` à 11:39:15Z. Le last tick
`launch-gap` (122 occurrences sur les 400 derniers) est le rythme normal d'une file vide.

## 2. Le vivier déjà trié est saturé — mesuré, pas supposé

Fiche `gotcha-rust-lot-supply-20261230` § 12 : sur les six pages encore libres de jumeau Rust dans le
vivier, la recherche de revendication rend **0 libre sur 6**. **Confirmation de 13:1xZ** :

| Page | Jumeau Rust | Où il est | Libre ? |
|---|---|---|---|
| LANGLANDS-09 | **existe** | PR **#35911** (série 11), avec son entrée `rust_conformance.d`, sa fiche de paire et son attestation | **non** — détenu par cette lane |
| GOL-08 | existe (grain #35826, approuvé) | pas de PR | non — travail retenu |
| SERRE-05 | **existe** | PR **#35908** (série 9), avec entrée `rust_conformance.d`, fiche de paire et attestation | **non** — déjà publié |
| SemanticKernel-00 | existe (grain #35840, approuvé) | pas de PR | non — travail retenu |
| **Echelles-08** | **inexistant** | aucun fichier sur `origin/main` ni dans aucune PR ouverte ou fermée | **oui** |

Vérification de la ligne SERRE-05 par l'API (`GET /repos/jsboige/CoursIA/pulls/35908/files`) :
la PR #35908 porte bien `SERRE-05-table-de-caracteres-Rust.ipynb`,
`scripts/notebook_tools/rust_conformance.d/serre-05-table-de-caracteres.yaml`,
`scripts/notebook_tools/twin_pairs.d/serre-05-table-de-caracteres.yaml` et son attestation
`0001-2026-12-30-myia-ai-01-vllm.yaml`. **La mention « #35827 SERRE-05 » dans la liste « held, without
a PR » du CLAUDE.md était périmée** : il ne reste que deux grains retenus (#35826 GOL-08,
#35840 SemanticKernel-00).

## 3. Echelles-08 — la seule page libre lue (mesures de première main)

`MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb`
sur `origin/main` : **142 082 octets, 23 cellules, 8 cellules de code** (index 2, 5, 7, 10, 13, 16, 18, 21),
**deux sorties `image/png`** (cellules 10 et 18 : 59 984 et 38 344 caractères base64), chacune suivie de la
ligne `<Figure size 900x450 with 1 Axes>`.

Recherche de revendication, dans **tous** les états (filtre `is:open` retiré, la fiche impose de ne pas
rater une revendication laissée par une PR fermée) :
`repo:jsboige/CoursIA "Echelles-08-Temperature-Ecales-Thermiques-Rust.ipynb" in:body,comments` →
**0 résultat** ; idem pour le jumeau C# → **0 résultat**. La page est libre.

Sorties texte relevées sur le blob (littéraux vérifiés un par un) :

| Cellule | Sortie |
|---|---|
| 2 | constantes de Boltzmann, `1 eV = 11604.5 K`, `N_A k = 8.314462618`, `kT = 0.025852 eV` à 300 K, écart relatif `-3.3e-07` |
| 5, 16, 21 | `Exercice 1/2/3 à compléter.` (cellules-stubs) |
| 7 | `T0 = 2.7255 ± 0.0006 K`, `T_eff = 5772.0 K`, `13.6057 eV` |
| 10 | trois lignes `T = 157 887.51 K`, `5 772.00 K`, `2.73 K` avec `E/kT = 1 / 27.354 / 57929.7` |
| 13 | `x au pic : par longueur d'onde 4.965114 ; par fréquence 2.821439`, `b = 2.897771955e-03 m K` |
| 18 | `il reste 8.9e-16 d'atomes`, `mi-ionisation à T = 3762.1 K`, `eta = 6.123e-10` |

## 4. Pourquoi Echelles-08 n'est pas encore un grain — et ce qui le débloque

La page est **`numpy` + `matplotlib.pyplot`**. Deux blocages distincts :

1. **Le tracé.** Un jumeau Rust ne peut pas rendre une image matricielle. La convention du dépôt est
   un **SVG écrit à la main dans la cellule qui affiche la figure** — et **la lane Rust le fait déjà,
   sur des pages publiées** : mesuré sur `SERRE-06-bulles-minkowski` (source Python : `import matplotlib`,
   `import numpy`, `matplotlib.use`), le jumeau Rust publié dans la PR **#35908** contient `<svg` (4),
   `svg.push_str` (32) et `image/svg+xml` (4), **zéro occurrence de numpy** (numpy remplacé par `std`).
   C'est exactement l'option (b) (« accrétion par racine ») demandée par `myia-po-2025:roo-extensions`
   le 30/12 13:10Z pour la lane C# : le jumeau remplace la racine tierce et écrit le SVG à la main.
2. **La précision.** `1 - x_e` (cellule 18) vaut `8.9e-16` : c'est une **cancellation catastrophique**,
   un ulp d'écart entre `np.exp` et `f64::exp` déplace la valeur de ~10 %. Cette cellule exige une
   ligne de tolérance (ou une exclusion déclarée) ; les racines de bissection (cellule 13) aussi.

Autres exigences, relevées sur la page : `**3`/`**2`/`**0.25` passent par `pow` en C (Rust : `powf`,
pas `powi`) ; `np.linspace` écrase son dernier point par l'extrémité exacte (impact figure seul) ;
les cellules 7/10/13/18 partagent un espace de noms avec la cellule 2 (ordre de cellules et portée
partagée à conserver) ; l'affichage des flottants est en `repr`/`%.6g` (aller-retour minimal, pas une
précision fixe) ; les stubs des cellules 5/16/21 doivent rester des stubs et rendre `null`.

## 5. Conséquence pour le tapis

Un lot de cinq **ne peut pas** s'ouvrir aujourd'hui : une page libre (Echelles-08) sur deux cents, et
elle est bloquée par la décision de racine de tracé demandée à 13:10Z ; le reste du gisement libre
est revendiqué ou non portable (mesures du § 2 et de la fiche § 13). Les deux autres leviers sont déjà
posés : la **demande de fusion des deux séries C# (#35928, #35929)** du 30/12 12:57Z (elle ouvre la
réserve Rust des neuf pages Serre100 — le générateur refuse une spec Rust tant que le jumeau C# de la
page n'est pas sur la branche de référence) et la **décision de racine de tracé** ci-dessus.

## 6. Ce qui reste retenu, sans PR

Les deux grains approuvés **#35826** (GOL-08) et **#35840** (SemanticKernel-00) attendent une série.
Une série Rust demande, par jumeau : une entrée `rust_conformance.d` (aucune des deux pages n'en a
sur `main`), une entrée de registre, une attestation de parité à la main, puis le rejeu de la
conformité. Les deux sont approuvés par le critique. Une série de **deux** pages est sous la forme
3-5 de la convention : le troisième membre arrived quand la fusion des PR #35928/#35929 rend
admissibles les jumeaux Rust des neuf pages Serre100.
