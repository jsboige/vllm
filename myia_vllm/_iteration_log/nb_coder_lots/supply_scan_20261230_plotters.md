# Approvisionnement Rust « plotters » — la réserve libre, mesurée (30/12 16:30-16:45Z)

Complète [`supply_scan_20261230.md`](supply_scan_20261230.md) (13:10-13:30Z), dont le § 4.1 disait
qu'un jumeau Rust « ne peut pas rendre une image matricielle » et ne donnait que la voie du **SVG écrit à
la main**. Une seconde voie existe, **mesurée** : **`plotters` 0.3.7** (rendu SVG par `evcxr_figure`),
déjà publiée dans le corpus (`GameTheory-11c-Global-Games-Rust`, cellules 10 et 12). La question n'était
donc plus « la page est-elle portable ? » mais « la page est-elle libre ? » — et la réponse est mesurée ici.

Mesure statique, **zéro jeton de modèle**, sur `origin/main` de `D:/CoursIA` (jamais modifié) :
`git ls-tree -r --name-only origin/main` (1 633 pages `-Python`, 795 `-CSharp`, 498 `-Rust`),
`git grep -l -E "import (numpy|matplotlib)"`, puis lecture du blob de chaque candidate et extraction des
imports par cellule de code. Revendications : la **requête exacte que `pubx.py` joue à la feuille** —
**nom de fichier seul, corps ET commentaires**, sans filtre d'état (une revendication laissée par une PR
fermée compte).

## 1. Le vivier

| Mesure | Valeur |
|---|---|
| pages `-Python` sur `origin/main` | 1 633 |
| pages contenant `import numpy` ou `import matplotlib` | 1 283 (dont 1 138 où l'import est dans une cellule de code) |
| … **sans jumeau Rust** sur `origin/main` | **61** |
| … sans jumeau Rust **ni** jumeau C# | **36** |
| … **0 revendication** sur le jumeau Rust *et* sur le jumeau C#, tous états | **7** |

Modules tiers vus sur ces pages : `matplotlib` (835), `numpy` (1 012) et, sur les autres, `pandas` (290),
`scipy` (176), `sklearn` (110), `torch` (238) — hors périmètre d'un jumeau Rust std + plotters.

## 2. Les sept pages libres (0 revendication, tous états)

| Page | Modules tiers | Cellules de code |
|---|---|---|
| `Lean-21-Capstone-MIMO-Python.ipynb` | numpy | 3 |
| `Numerique-02-Maxwell-Relativiste-Volumes-Finis-C-Python.ipynb` | matplotlib, numpy | 10 |
| `DL-05-Phenomenes-de-Generalisation-Python.ipynb` | matplotlib, numpy | 11 |
| `LANGLANDS-01-formes-modulaires-sl2z-hecke-Python.ipynb` | matplotlib, numpy | 12 |
| `Lean-13i-JeuxNonLocaux-I3322-Lean-Python.ipynb` | matplotlib, numpy | 12 |
| `TV-06-WhiteMatter-Python.ipynb` | matplotlib, numpy | 12 |
| `VERIF-07-FairBot-Loeb-Lean-Python.ipynb` | matplotlib, numpy | 14 |

Écartées de la réserve, et pourquoi (chiffres du même balayage) : `SERRE-05/06/23/30/27`, `GOL-11`,
`InformationTheory-04`, `Echelles-08`, `GOL-08`, `Dynamiques-04`, `Echelles-07`, `Search-03g` portent
**1 à 3 revendications** sur le nom de leur jumeau Rust (PR ouvertes de cette lane, grains retenus, ou
revendication d'une autre lane) ; chacune des 29 autres pages porte au moins une revendication, sur le nom
de son jumeau Rust ou sur celui de son jumeau C#.

## 3. Les quatre règles `plotters` (mesurées le 30/12, sonde compilée et exécutée)

Sonde : `plotters = "=0.3.7"`, `default-features = false`, features `evcxr, line_series, point_series`,
figure 900 × 450, deux graphiques (le log de la cellule 10 d'Echelles-08, le linéaire de la cellule 18).
Comptages faits sur le SVG émis.

| Variante | `<text>` | `<line>` | graduations |
|---|---|---|---|
| sans `.x_label_area_size()` / `.y_label_area_size()` | 2 (cellule 18), 3 (cellule 10) | 125 / 114 | **aucune**, et **aucun titre d'axe** |
| `.x_label_area_size(40).y_label_area_size(55)` | 17 / 22 | 125 / 114 | graduations chiffrées + les deux titres |
| idem + `.disable_x_mesh().disable_y_mesh()` | 17 / 22 | **0** | idem |

1. **Taille de zone d'étiquettes** : sans `.x_label_area_size(..)` et `.y_label_area_size(..)`, plotters
   n'écrit **ni graduation ni titre d'axe** (les 2 ou 3 `<text>` restants sont la légende et
   l'annotation). Le constructeur doit porter les deux tailles (précédent du corpus :
   `GameTheory-11c-Global-Games-Rust`, `.x_label_area_size(45).y_label_area_size(65)`).
2. **Pas de grille** : la source Python ne trace aucune grille (ni `ax.grid`, ni `plt.grid`) alors que
   plotters en trace par défaut (114 et 125 lignes de maille, opacité 0,1 et 0,2). Terminer
   `configure_mesh()` par `.disable_x_mesh().disable_y_mesh()` : mesuré, 0 ligne, les `<text>` inchangés.
3. **Axe logarithmique** : `format!("{:e}", v)` écrit des artefacts de virgule flottante
   (`9.999999999999999e-5`, `9.999999999999998e-3`, `9.999999999999999e-1`). Arrondir l'exposant
   (`v.log10().round()`) donne `1e-14`, `1e-12`, `1e-10`, `1e-8`, `1e-6`, `1e-4`, `1e-2`, `1e0`.
4. **Affichage** : `evcxr_figure(..)` rend un `SVGWrapper` ; le SVG n'est émis que si la valeur est
   **affichée** par la cellule. `let _ = evcxr_figure(..);` ne produit aucun bloc non textuel — c'est la
   cause mesurée du refus du critique sur #35958 (14:20:57Z). La figure doit être la **dernière
   expression** de la cellule (sans `;`, sans `let _ =`).

## 4. Ce qui reste à faire

Ouvrir le lot de cinq sur les pages libres de § 2 (les trois pages les plus courtes d'abord :
`Lean-21-Capstone-MIMO`, `Numerique-02-Maxwell-…`, `DL-05-Phenomenes-de-Generalisation`), avec les quatre
règles ci-dessus dans chaque spec. Chaque twin : une entrée `rust_conformance.d`, une entrée de registre,
une attestation de parité à la main, puis le rejeu de la conformité.

**La décision de racine de tracé** demandée le 30/12 à 13:10Z à po-2025:roo-extensions porte sur la lane
C# ; elle ne bloque pas cette voie : `plotters` est déjà publié dans le corpus
(`GameTheory-11c-Global-Games-Rust`), et le lot #35957 / la spec #35958 l'ont utilisé pour `Echelles-08`.
Reste à faire page par page, à l'ouverture du lot : le `README.md` de la famille et la fiche de paire.
