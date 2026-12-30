# Lot C# n°37 — `Serre100` : SERRE-07, 16, 27, 30, 30b

Recette reproductible du neuvième lot C# de la lane `myia-ai-01:vllm`
(après les lots n°33 à n°36 : `myia_vllm/_iteration_log/nb_coder_lots/`).

**Publié le 30/12 01:36Z** — lot `jsboige/CoursIA#35751`, feuilles `#35752` (SERRE-07),
`#35753` (SERRE-16), `#35754` (SERRE-27), `#35755` (SERRE-30), `#35756` (SERRE-30b) ;
claims posés sur chaque feuille ; cinq lignes de file écrites en une seule écriture
atomique (`queue.jsonl` 385 → 390 lignes, sha256 `c8682fff9a2f…` → `1043ec2466b7…`).

## Ce que ce lot change par rapport au lot n°36

1. **Une page sans jumeau Rust est admissible en C#** — le corps du lot n°36 disait le
   contraire (« le générateur épinglé refuse la spec tant que ce jumeau de référence
   n'existe pas »). Mesuré dans `nb_coder_blank_spec.check_refusals` (harnais épinglé
   `1a9ef9af`, lignes 892-899) : le générateur refuse une spec **Rust** dont le jumeau
   **C#** n'est pas sur la référence, et une spec **C#** quand le jumeau Rust **est** sur
   la référence. SERRE-27 et SERRE-30 (sans jumeau Rust) entrent donc dans ce lot ;
   les specs des pages qui ont un jumeau Rust contournent le refus C# par
   `m.rust_on_ref = False` (mélange Rust/C#, ms#2457). Les deux corps d'issues ont été
   corrigés en place (`#35740`, `#35751`, 30/12 01:40Z).
2. **Le générateur écrit une section « Amorce du spécifieur » pour TOUTE spec C#**,
   pas seulement pour une accrétion `from_scratch` : SERRE-30b (sans figure) a donc
   lui aussi une amorce, écrite et exécutée (table des partitions espacées de la
   source + table de mémoïsation).
3. **Les docstrings sur plusieurs lignes masquaient des pièges d'idiome** : la mesure
   les retirait ligne par ligne, donc un `True` ou un `None` cité dans une docstring
   était annoncé comme un piège du code. `sans_commentaires()` retire maintenant les
   docstrings entières avant de chercher les pièges.
4. **Le réservoir C# de la série `Serre100` est épuisé** : après ce lot, les neuf pages
   restantes (01, 03, 05, 06, 10, 11, 23, 24, 31) ont chacune un motif mesuré qui
   sort de la forme des lots (tirage aléatoire, disque, `scipy`, figures 3D, `numpy`).
   La réserve suivante est un **lot Rust** : les 16 pages `SAFE` du pré-vol de toute
   l'arborescence (1 083 pages examinées, zéro jeton modèle).

| Fichier | Rôle |
|---|---|
| `mk_lot37c.py` | rend les cinq specs (harnais épinglé, `nb_coder_blank_spec.render_body`) dans `draft/<key>.md`, puis `lot37c.json` et `lot37c_measure.json` |
| `amorce/<key>.csx` | l'amorce de chaque feuille, exécutée une fois le 30/12 sur ce siège (noyau `.net-csharp`, SDK .NET 10.0.116, dotnet-interactive 1.0.712001) ; les sorties observées sont citées dans la spec |
| `amorce/plotsvg.csx` | sonde du pattern de restitution : `display(new PlotSvg(...))` rendu en `image/svg+xml` sur ce siège (mesuré le 30/12) |
| `lot37c_body.md` | le corps de l'issue de lot (mesures, conventions, conditions) |
| `lot37c_measure.json` | les mesures par carnet (cellules, code, imports, objets nommés, mots réservés, pièges) |
| `pubx37c.py` | publie l'issue de lot, puis chaque feuille (issue + claim + mise à jour du lot) ; action `check` (lecture seule : assertions d'une feuille + recherche des issues ouvertes nommant la cible) ; idempotent via `lot37c.state.json` |
| `queue37.py` | écrit les cinq lignes de file en une seule écriture atomique (relecture du vivant, sauvegarde, copie validée par `load_queue`, `os.replace`) |

## Les pièges, tous mesurés

1. **La cellule de figure est tapée « préambule »** par le générateur quand sa
   première ligne est un `import` : c'est le cas de SERRE-16, 27 et 30. Les specs
   forcent ces cellules en « porté entièrement » (`force_solved`), sans quoi la figure
   et ses impressions se perdent.
2. **La route `from_scratch` refuse la spec sans drapeau** (matplotlib n'est pas
   qualifié sur la carte `docs/reference/dotnet-ecosystem-map.md`) : les quatre pages à
   figure sont donc des accrétions BCL seule, la figure étant redessinée en SVG écrit à
   la main par le pattern `PlotSvg`.
3. **L'amorce a des trous à remplir** (`<2 ou 3 déclarations…>`, `<la ou les lignes…>`,
   `<pages learn.microsoft.com…>`) : le script les remplace par les lignes mesurées ;
   `pubx37c.py` refuse une spec qui garde un trou.
4. **`Complex.ToString` par défaut** rend `<-1.0-00i; -+0.0+00i>` : l'amorce de
   SERRE-16 mesure le format signé `"+0;-0"` à la place, et la spec l'impose.
5. **Les entiers de SERRE-27 dépassent `long`** (l'unité fondamentale de `d = 61` a
   29 chiffres à la troisième puissance) : l'amorce recompose `unite^2` et `unite^3`
   par l'identité de Brahmagupta-Fibonacci et retrouve, chiffres pour chiffres, les
   deux lignes que la source affiche.
6. **`out` est un mot réservé C#** : SERRE-07 et SERRE-30 portent un identifiant `out`
   (mesuré par AST), la spec dit qu'il est renommé là où il est déclaré.
7. **Défaut du lot n°35 à ne pas reproduire** : le marqueur `(_after_BCL_)` laissé dans
   cinq specs — `pubx37c.py` refuse un corps qui contient encore `(_after_BCL_)`.

## Correction mesurée après publication (30/12 01:49Z) — la règle d'échelle

Le grain `#35745` (SERRE-26, lot n°36) a été **rejeté** à sa vérification finale
(`verify-35745.json`, verdict `reject` ; le critique a été servi par `MiniMax-M3.1-Flash`,
4ᵉ repli de la cascade) sur deux constats majeurs, tous deux dans la cellule de figure :

1. **« même échelle » n'était pas défini** : le jumeau avait imposé un cadre arrondi à la main
   (vertical `0 ; 0,25`) là où `matplotlib` prend `[0,096667 ; 0,170000]` ;
2. des valeurs tracées et imprimées n'étaient vérifiées par `Exige` que pour deux d'entre
   elles, avec une tolérance (`3e-5`) trente fois l'unité du dernier chiffre imprimé.

**Règle mesurée sur ce siège** (`mpl_limits.py`, `matplotlib` 3.11.0, `axes.xmargin` =
`axes.ymargin` = `0.05`) : axe linéaire — 5 % de l'étendue des valeurs tracées de part et
d'autre ; axe logarithmique — 5 % de l'étendue de leurs logarithmes (en décades) ; histogramme
en densité — la limite basse reste `0`. Deux exemples relevés : `10` à `100000` en échelle
logarithmique → `[6,3096 ; 158489,32]` ; `0,1` à `1/6` → `[0,096667 ; 0,170000]`.

`amend_specs37.py --apply` a remplacé deux phrases (chacune exactement une fois) dans les
corps de cinq feuilles — `#35745` et les quatre pages à figure du lot n°37 — corps relu
identique au corps envoyé ; `patch_makers.py` a porté les mêmes phrases dans les générateurs
des lots n°36 et n°37 ; `retry37.py` a remis `#35745` en file (`"retry": 1`, écriture
atomique). Les deux feuilles sans figure en cours (`#35741`, `#35743`, troisième tentative)
n'ont pas été touchées par cette correction.

Le troisième constat du critique (grille en onze `<line>` au lieu d'un `<path>` par classe)
n'a **pas** été repris : mesuré sur `origin/main`, les cinq jumeaux C# à figure de la série
dessinent avec `<line>` (0 `<path>`), et la règle du harnais vise les fonds de grille lourds.

## Passe opérateur (30/12 02:03Z) — SERRE-02, trois refus du critique

Le grain `#35741` (SERRE-02, lot n°36) a échoué à sa troisième tentative (`verify-reject`,
01:46:14Z, run `issue-35741-3de6e117`). Trois constats, tous majeurs, que la spec ne couvrait
pas :

1. `PowMod(long a, long e, long m)` multiplie en `long` ; à l'exercice 3 (`p = 16843`,
   `N = 3`), le module vaut ≈ 4,78×10^12 et le produit de deux résidus ≈ 2,28×10^25 :
   débordement silencieux ;
2. le stub `zeta_p3` rend `0` là où la source rend `None` ;
3. la consigne markdown de l'exercice garde le `None` de Python alors que le carnet C# dit
   `null`.

Vérifié sur la source (`origin/main` `ef495470b7c`) : cellule 12 (`None`), cellule 13 (lignes
imprimées contenant `None`), cellule 29 (`return None  # TODO etudiant`), cellule 33
(`zeta_p(16843, 1, N=3)`).

**Règle** : un squelette qui rend `None` donne un stub qui rend `null` (type nullable), jamais
`0` ; le markdown de l'exercice dit `null` ; les lignes imprimées restent celles de la source,
mot pour mot ; un produit intermédiaire qui peut dépasser `long.MaxValue` (deux résidus modulo
`p^N` dès que `p^N` > ≈ 3,04×10^9) se calcule en `BigInteger`.

`amend_35741.py --apply` insère une puce après celle des stubs (corps relu identique,
02:02:52Z ; `fix_time_35741.py` corrige l'heure citée) ; `retry_35741.py` remet le grain en
file (`"retry": 1`). `patch_makers_stub.py` ajoute la même puce aux générateurs des lots n°36
et n°37, après le rendu — contrôlé en relisant les cinq brouillons du lot n°37 : une ligne
ajoutée chacun, aucune retirée.

**Les cinq feuilles du lot n°37 en cours n'ont pas été modifiées** : leur portage est en cours
d'écriture et la règle n'y serait pas suivie ; si l'une est rejetée, la puce lui est ajoutée
avant sa ré-offre.

## Passe opérateur (30/12 02:52-02:59Z) — SERRE-07, SERRE-30 et SERRE-27, trois causes mesurées

Trois feuilles du lot n°37 ont été rejetées, pour trois causes **différentes**, toutes deux
mesurées sur le verdict du critique et, pour les deux premières, sur ce siège :

1. **SERRE-07 (`#35752`)** — `verify-reject` du 30/12 02:40:39Z (run `issue-35752-8fa2cbda`),
   constat c2 (majeur) : la correction de `Sci` est incomplète. Le format `"E"` de .NET écrit
   l'exposant sur **trois chiffres** (`1.7E-009`, `3.2E-015`, `4E-015`, `1E-014` — mesuré sur ce
   siège à 02:47Z, pwsh 7.6.11 / .NET 10.0.16, culture invariante) alors que Python l'écrit sur
   **deux chiffres au moins**, en minuscule (`1.7e-09`, `3.2e-15`, `4e-15`, `1e-14`, `1.23e+100` —
   mesuré, Python 3.14.3) ; les lignes de la source (`3.2e-15`, `1.7e-09`, `4e-15`, `1e-15`,
   `9.2e-10`, relevées dans la source) sortaient donc `3.2e-015`, `1.7e-009`, `4e-015`,
   `1e-014`. **Règle** : le jumeau sépare mantisse et exposant et réécrit l'exposant (deux
   chiffres au moins, `+` devant un exposant positif, lettre `e`) ; un remplissage de zéros ne
   suffit pas, .NET fournit déjà trois chiffres ; le formateur est vérifié par un `Exige` sur
   un exposant à un seul chiffre significatif.
2. **SERRE-30 (`#35755`)** — `verify-reject` du 30/12 02:33:37Z (run `issue-35755-1e2b47ae`),
   constats c13 et c15 (majeurs) : des **constantes recopiées de la sortie du jumeau Python**
   restaient dans le carnet (`vals[0] == 1`, `vals[100] == 190569292`, `maxVal == 190569292` ;
   trois `ExigeProche` à `6.54`, `4.57`, `3.20`), alors que l'Acceptation l'interdit déjà.
   **Règle** : la valeur que la source affiche n'apparaît nulle part dans le carnet C# (ni
   comparaison, ni `Exige`, ni valeur par défaut) ; le contrôle d'une valeur affichée passe par
   une **seconde voie calculée** ou par une **propriété mathématique** ; une tolérance de mesure
   (`1e-5`) reste permise.

3. **SERRE-27 (`#35754`)** — `verify-reject` du 30/12 02:47:30Z (run `issue-35754-e4a79922`),
   constat c19 (majeur) : la cellule de figure calcule ses quatre limites et ses 90 points,
   mais n'imprime que les cinq records du tableau final ; ni les quatre limites, ni les 85
   autres valeurs tracées ne sortent. Mesuré sur la source (cellule 19) : `d` de 2 à 100, les
   carrés exclus — 99 valeurs moins 9 carrés = **90 points** —, axe vertical logarithmique,
   annotations en `xytext=(6, 4)`. Deux mineurs : l'annotation part vers le bas au lieu de
   vers le haut ; l'indice de l'exercice 2 garde `composer(u, (3, 2), 2)`, qui n'existe pas en
   C# (`composer(Solution, Solution, BigInteger)`). **Règle** : la figure imprime **toutes**
   les valeurs qu'elle trace et **ses quatre limites** — un tableau récapitulatif n'en tient
   pas lieu ; un indice qui nomme une construction Python nomme son équivalent C#
   (`composer(u, new Solution(3, 2), 2)`).

Les trois feuilles ont reçu en plus la règle des stubs du 30/12 (`null`, markdown `null`,
`BigInteger`) : elles avaient été publiées avant qu'elle ne soit mesurée.

`amend_35752_35755.py --apply` (02:52:07Z et 02:52:10Z) et `amend_35754.py --apply`
(02:58:34Z) insèrent les puces après celle des stubs, corps relus identiques ;
`retry_35752_35755.py` et `retry_grains.py 35754` remettent les trois grains en file
(`"retry": 1` ; sha256 de la file `7b22f95b67256335` → `ca5e7c828421b26d` → `8e995c1b1bb7414f`,
390 lignes) ; SERRE-07 et SERRE-30 étaient relancées à 02:56Z.
`patch_makers_rules5_6.py` porte les règles 1 et 2 dans les générateurs des lots n°36 et n°37 :
contrôle en relisant les cinq brouillons du lot n°37 — deux lignes ajoutées chacune, aucune
retirée, `lot37c.json` et `lot37c_measure.json` inchangés. La règle 3 est déjà celle du
générateur pour les figures ; elle est rappelée ici parce qu'un producteur peut n'imprimer
qu'un résumé.

## Ordre des gestes

```bash
PY=/d/cycle-sc21/venv-py/Scripts/python.exe
$PY -X utf8 mk_lot37c.py /d/Production/nbcoder/coursia-tapis     # -> draft/*.md, lot37c.json, lot37c_measure.json
$PY -X utf8 pubx37c.py lot37c.json check                        # assertions des cinq brouillons + cibles déjà nommées
$PY -X utf8 pubx37c.py lot37c.json parent
$PY -X utf8 pubx37c.py lot37c.json leaf draft/s07.md             # x5 (issue + claim + mise à jour du lot)
$PY -X utf8 queue37.py                                          # cinq lignes de file, écriture atomique
```

`gh auth switch -u jsboige` avant chaque écriture ; les requêtes se font par `gh api`
(REST, jamais GraphQL) ; le script ne lit jamais une clé et n'écrit aucun chemin local
dans un corps publié.
