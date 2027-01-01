# Lot Rust n°49 — `jsboige/CoursIA#36513`

**Deux jumeaux Rust** (noyau `rust`, bibliothèque standard seule), ouverts le 01/01/2027 17:05:29Z,
specs publiées à 17:05:34Z et 17:05:38Z, puis republiées à 17:08:41Z après la correction d'un nom de
fichier (voir § 4).

| cible | source Python | spec (dernière) |
|---|---|---|
| `Droit-03-Maintien-Verite-ATMS-Rust.ipynb` | `MyIA.AI.Notebooks/SciencesCalcul/Droit/` | 8286345483 |
| `Geometry-04-DD-AR-Rust.ipynb` | `MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/` | 8286285490 |

Réservation posée sur l'issue (commentaire `[CLAIMED]` 8286346117, 17:08:43Z) ; corps de l'issue :
[`body.md`](body.md) ; texte de la réservation : [`claim.md`](claim.md). Les specs publiées sont dans
[`specs/`](specs/), les outils dans [`outils/`](outils/).

## 1. D'où viennent les deux cibles — le vivier Rust est presque épuisé

Census mesuré sur `origin/main` = `0102d12fc562` (1 666 pages Python, `nb_coder_preflight_run.py`) :

| étape | compte |
|---|---|
| pages Python sans jumeau Rust | 1 088 |
| … dont sans aléa (`SAFE`) | 10 |
| pages sans aucun jumeau | 913 |
| … dont strictement propres | 5 |
| **vivier Rust** (drapeau `LIBS` seul + jumeau C# présent + jumeau Rust absent) | **7** |
| … après balayage de collisions (une cible déjà portée par une PR ouverte est refusée) | **4** |

Les quatre survivantes : `Droit-03`, `Geometry-04`, `PyDS-05`, `Geometry-04b`. Quatre autres
(`Z3-04`, `Z3-05`, `Planners-06`, `Planners-09`) sont **citées par l'issue #32845** : une cible déjà
portée est refusée à l'admission. Ce lot prend les deux premières ; les deux autres sont réservées au
lot suivant.

Côté C#, le vivier est plus large (86 pages déterministes) mais presque entièrement déjà porté : une
seule page sans jumeau Rust et sans import tiers stricte (`Compression-05d`), plus deux pages dont le
contenu est le moteur `scripts/symmetry` du dépôt (`Image-05-0f`, `Image-05-0g`) — C# admissibles,
mais chacune exige une **amorce** exécutée une fois sous `.net-csharp`.

## 2. Ce que portent les specs

- **Std seul** : aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, ni Lean, ni
  solveur ; aucune figure (mesuré sur les deux carnets de `origin/main`).
- **Droit-03** : l'ATMS de la série ArgumentAnalysis est **réécrite en Rust** (hypothèses, nœuds
  « in » / « out », environnements, invalidation, cohérence, explication d'un nœud) ; le jumeau
  n'importe rien du dépôt et ne lit aucun fichier. Cellule 3 (localisation de l'organe natif)
  déclarée non comparable.
- **Geometry-04** : le moteur de preuve DD-AR est **réécrit en Rust** (hypothèses, faits, ajout d'un
  fait, recherche de but, élimination, ordre topologique, provabilité). Cellules 15, 17 et 20
  (appel à `sympy`) déclarées non comparables.
- **Règle de silence, posée avant publication** : la cause dominante du lot 48 est mesurée (deux
  verdicts lus le 01/01, GROTH-10 à 16:48:34Z et GROTH-12 à 16:44:35Z) : une cellule que la spec
  déclare silencieuse **imprime quand même**. Les deux specs portent donc en **impératif** : cellule
  silencieuse = sortie vide (aucun `println!`, `print!`, `eprintln!`, `dbg!`), données citées en
  entier dans la note markdown qui précède, interdiction de présenter une donnée citée comme lue ou
  recalculée, interdiction de recopier une constante de la sortie Python dans une cellule de code.
  (`outils/patch_specs49_silence.py`)
- **Règle de notation scientifique** (mesurée sur le lot 47) : `{:.6e}` en Python → `2.997925e+08`,
  pas `2.997925e8` ; un helper unique, appelé partout.

## 3. Nourriture et admission

- Deux lignes déposées dans `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` à **17:05:59Z**
  (`outils/feed_lot49.py`) : chargeur du scheduler 2/2 acceptées, `line_defect` OK sur les deux.
  Ces grains sont neufs : pas de `retry`.
- `nb_coder_leaf_check.py --issue 36513 --checkout D:/CoursIA --no-fetch` → **`feedable: true`**
  (`source_on_main: true`, `csharp_on_main: true`, `rust_on_main: false`, `held_by` vide,
  `delivered_marker` absent).

## 4. Une erreur de nom, corrigée et tracée

Le nom de la cible de Droit-03 a d'abord été écrit **`Maintien-Verte-ATMS`** au lieu de
**`Maintien-Verite-ATMS`** (le nom réel du fichier, vérifié dans l'arbre `origin/main` et dans le
dépôt de la source). Le premier `leaf_check` l'a signalé par `reject_reason: source-absent` — l'outil
compare la cible à l'arbre `origin/main` du clone local. La correction a porté sur les cinq places où
le nom figurait : la spec, le corps de l'issue, le commentaire `[CLAIMED]`, la ligne de file
(déposée mais **pas encore consommée** par le feeder) et le titre du dépôt de lot. Les deux
commentaires fautifs (spec 8286284282 et claim 8286288514) ont été **supprimés**, corps conservés
dans `.tmp/cyc0730/comment_*.json` (preuve de préservation), puis republiés (spec 8286345483, claim
8286346117) ; le corps de l'issue a été repatché (17:08:50Z).

**Règle qui en découle** : le nom de la cible d'une spec se relit **contre l'arbre `origin/main`**
avant publication, pas contre le nom du dépôt de la source ; `leaf_check` avant et après publication
est l'organe qui attrape ce genre de faute (il l'a fait ici en quatre minutes).

## 5. Ce qui n'est pas mesuré

- Le verdict des deux grains (ils ne sont pas encore partis : porte mémoire ROUGE à 17:05Z, revenue
  VERT à 17:09Z).
- La livraison : une PR par série (deux fichiers), qui écrit `Refs #36513`, puis `[DELIVERED]`.
- Le contenu des carnets produits : les specs décrivent le comportement attendu, pas le résultat.

## 6. Verdicts des deux grains (17:41Z, 17:59Z) et correction (18:04Z)

Les deux grains sont tombés en refus, **chacun sur ses cellules déclarées silencieuses** — le reste
est approuvé par empreintes (Droit-03 : neuf cellules identiques ; Geometry-04 : constats de prose en
plus, cellules 4, 6, 8, 13, 14, 27, 28, 29).

| grain | parti | verdict | cellule(s) | ce que le porteur a fait |
|---|---|---|---|---|
| Droit-03 | 17:18:25Z | refus 17:41:33Z (2e tour) | 3 | deux `println!` — sortie de 122 caractères, **empreinte identique à la cellule Python** |
| Geometry-04 | 17:20:30Z | refus 17:59:12Z (2e tour) | 15, 17, 20 | une base de Gröbner **écrite en Rust** et affichée, une réduction polynomiale implémentée, un résidu et des verdicts recalculés |

La règle de silence du §2 était dans la spec, en impératif ; le porteur a cédé à la porte. La cause
est lue dans le code du harnais épinglé : la ligne « non comparée » de la table `## Tolerances` est un
**masque de colonne**, pas une déclaration d'absence (détail, mesure et tableau des douze specs :
[README du lot 50](../lot50/README.md)). **Corrigé à 18:00:52Z et 18:04:04Z** (commentaires 8287388240
Droit-03, 8287388902 puis 8287449852 Geometry-04) : lignes écrites « invariants, pas le commité » ;
Geometry-04 reçoit en outre les constats de prose du critique (aucun récit de portage, noms en
français, notes 14, 16 et 19). Les deux grains sont ré-offerts à 18:04:34Z (`retry: 1` chacun).
