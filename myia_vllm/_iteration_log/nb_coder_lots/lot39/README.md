# Rust lot n°39 — five pages without a Rust or C# twin (30 Dec 2026)

Lot issue `jsboige/CoursIA#35839`; leaves `#35840` (SemanticKernel-00), `#35841` (GameTheory-11g),
`#35842` (LANGLANDS-09), `#35843` (GOL-11), `#35844` (SERRE-06). Published 30/12 06:25:00-06:25:41Z,
fed at 06:26Z with the operator kit's `feed.py plan39.json --apply` (queue 395 → 400 lines). Second lot
the lane publishes from the sixteen pages its pre-flight calls safe; the first is lot 38.

## What the five pages are (measured on `origin/main` at 06:15Z, 28 303 files in the tree)

| Page | Code cells | Printed chars | Draws | Figures | Rows its spec declares |
| --- | ---: | ---: | --- | --- | --- |
| SemanticKernel-00 | 2 | 193 | none | none | none (exact text) |
| GameTheory-11g | 7 | 1 525 | `random.Random(seed)`, 100 000 orders per regime and seed | none | none (exact text) |
| LANGLANDS-09 | 4 | 2 761 | none | none | `lignes … déclaré` on cells 4, 6, 8 |
| GOL-11 | 7 | 712 | `numpy.random.default_rng(seed)`, 14 400 doubles per seed | 2 | none (exact text) |
| SERRE-06 | 10 | 1 613 | none | 2 | `invariants` on cell 2, `lignes … déclaré` on cell 19 |

No page has a Rust or a C# twin on `main`, so every spec carries `allow_no_csharp: true`. No open issue
names one of the five targets: the search by file name returns #32767 and #35109, both closed, which are
the source pages' own issues.

## Recipe, in order

| Step | Script | What it does |
| --- | --- | --- |
| 1 | `mk_lot39_cfg.py` → `lot39.json` | the lot's title and body (the measured facts), the `allow_no_csharp` clause, the five leaves |
| 2 | `mk_specs39.py` → `specs39.json` | the generator's entries: `file`, `title`, `grain`, `parent`, `source`, `target`, `lang: rust`, `objet`, `allow_no_csharp: true` |
| 3 | the pinned generator | `nb_coder_blank_spec.py --repo <clone> --specs specs39.json --out draft --ref origin/main` (5 written, 0 refused) |
| 4 | `fixtag.py` | the grain tag on line 2: `Grain: MED/notebook-rust -- lane myia-ai-01:vllm -- prev: MED/notebook-rust #35520` |
| 5 | `patch39.py` | inserts the `## Tolerances` table and the `## Interdits` block, adds the clauses read on each page, and rewrites the generator's « std seulement » bullet on the two pages that use the local crate |
| 6 | `check39.py` | replays `pubx.py`'s assertions, then the gate's own reader (`parse_spec_tolerance_rows`, `_spec_one_row_kind`, `_declared_line_numbers` of the pinned harness) on every `## Tolerances` table: each row is read FOR the cell it names |
| 7 | `publish_leaves.sh` | one `pubx.py <cfg> leaf <draft>` per leaf (under `ghapp.sh`), after `pubx.py <cfg> parent` |

`check39.py` read on the five drafts: `{4: line_gap, 6: line_gap, 8: line_gap}` on LANGLANDS-09 with the
line lists `[10, 11]`, `[2 … 19]`, `[4, 5, 6, 7]`; `{2: invariants, 19: line_gap}` on SERRE-06 with
`[2 … 8]`; no row on the three other pages (their single row holds no cell number).

## What the reading measured before the lot was written

- **The station list is stale.** Station #32245 names Argumentation pages (01b, 02b, 04, 04b, 06, 06b …)
  as Rust portages to do; all of them already have a Rust twin on `main` (19 `-Rust.ipynb` under
  `SymbolicAI/ArgumentAnalysis/`). Read the tree (`git ls-tree -r --name-only origin/main`) before the
  pages of a station: the body of a station issue is a dated snapshot.
- **The pre-flight reads the page, not its imports.** Of the sixteen pages it calls SAFE, OA-12b, OA-12c
  and OA-12e drive a real model through an imported module and Fallacy-04 reads four sibling notebooks;
  Image-05-0 needs a port of a 1 685-line package and six PNG; Image-05-0f and 0g sit in another lane's
  lot; SK-90 is an empty skeleton. Ten of the sixteen are now in lots 38 and 39.

## The gate's vocabulary, read in the harness source (`nb_coder_integrate.py`, pinned build)

Read before writing the rows, because lot 38 lost leaves on it:

1. **A row is read only when its first column holds cell numbers** (`re.findall(r"\d+", cells[0])`); a row
   that says « toutes » or « — » belongs to no cell.
2. **The comparison is exact text.** Every measure the core writes carries `"tolerance": 0`: a number in
   the `Tolerance` column (`1e-6`) is prose for the reader, the gate never applies it.
3. **A mask row is consulted only once the strict comparison of its cell has failed.** A mask that holds
   replaces the strict measure by one measure per piece; a mask that does not hold masks nothing and is
   named beside the divergence. So a mask row written for a line that finally matches costs nothing.
4. **`lignes N et M … déclaré`**: each LISTED line may differ by ONE numeric token (a decimal, exponent
   notation included); a non-listed line that differs, a listed line that differs by two numbers or by its
   text, a missing line — nothing is masked. The word is read as `declar(e|ee|es|ed)`: « déclarées » is not.
5. **A list is an enumeration.** « lignes 2 à 19 » declares lines 2 and 19; the eighteen lines of a table
   are written one by one.
6. **Never « écart déclaré » beside a line-gap row**: it turns the row into a `declared_gap` mask, which
   wants exactly two backticked literals.
7. **`invariants`**, the word alone (without « sortie Python », « Python cellule », « jumeau Python »),
   declares the Rust side of the cell absent: the cell where the source prints its imports.
8. **A figure cell** is compared line by line, on its lines that carry a digit only, each one measure.
9. **Durations** are anchors in presence only, by the harness itself; no row is needed for them.
10. **`myia_nb`** is declared, first line of the first code cell, once, by a `:dep myia_nb` line whose
    `path` holds one `../` per directory between the notebook and `MyIA.AI.Notebooks/` (the crate lives at
    `MyIA.AI.Notebooks/Config/rust/myia_nb`) ; `wire_myia_nb.py --apply` writes it. Measured on
    `origin/main` at 06:45Z (`measure_dep.py`, 46 twins with the crate): one `../` for 18 twins one level
    down, two for 21 twins two levels down, three for 6 twins three levels down.

    **Correction of 06:46:42Z — the GOL-11 spec (#35843) had two `../` for a notebook three levels down**
    (`SciencesCalcul/Informatique/Automata/`), where every twin on `main` has three; two levels up from that
    folder is `MyIA.AI.Notebooks/SciencesCalcul/`, where no `Config/` exists. The body was patched by
    `amend_35843.py` under the lane's GitHub App identity, three minutes after the grain had launched: the
    coder read the wrong path at launch, and the spec also names `wire_myia_nb.py --apply`, which writes the
    right one. Whether the grain needed the correction is not yet read. `check40.py` now compares the path
    written in a spec with the depth of its target.

## Second passage of lot 38 (06:15-06:28Z)

Two leaves the critic refused, each for one cause read in its verdict, each corrected in the spec before
the re-offer (`amend_lot39_38.py`, then `retry_grains.py 35824 35826` at 06:28:18Z, `retry: 2`):

- **#35824 (Complexity-03q), 06:23Z, major on cell 1** — the prose still cites `fractions.Fraction` and
  `einsum(...)`: Python identifiers that exist in no Rust code of the notebook. The bullet asks to keep the
  mathematics and to rewrite the two technical expressions for Rust.
- **#35826 (GOL-08), 06:17Z, major on cells 9 and 12** — the verdict lines are printed unconditionally;
  with other parameters the line would be false. The bullet asks for a line derived from the certificate.

Both verdicts were served by `MiniMax-M3.1-Flash`, fourth fallback of the `sonnet` cascade (HTTP 429 on
the nominal attempt and on the first three fallbacks). Their findings held on reading. #35745 (SERRE-26,
lot 36) was approved in the same interval.

## Third passage: two refusals of the critic and one of the gate (30/12 06:49Z-07:08Z)

Three leaves of this lot were refused between 06:49Z and 07:08Z. Each cause was read in the verdict
(`verify-<n>.json`, the `answer` field) and checked in the source (`origin/main`) before being written into
the spec; the three specs were patched at 07:17Z-07:20Z (`amend4.py`, `amend5.py`) and the grains were
re-offered at 07:18:13Z and 07:20:47Z (`requeue4.py`, `retry: 1` for #35841 and #35842, `retry: 1` for
the leaf SERRE-06). The two refusals of lot 38 of the same morning (#35825 and #35826) are in
`lot38/README.md`.

- **#35841 (GameTheory-11g), 06:51Z, major on cell 2** — the twin added an assertion comparing an
  expression with its own algebraic rewriting: the two members are identical for every pair of bounds, so
  the assertion can never fail. The source's cell 2 has **no assertion at all** (it prints two lines). The
  spec now names the assertion and gives a property that can fail (`v_low <= (v_low + v_high) / 2.0 <=
  v_high`).
- **#35842 (LANGLANDS-09), 07:01Z, majors on cells 6 and 4** — three deviations from the source's algorithm,
  all measured in the delivered notebook: `factoriser(d.abs())` where the source calls `factoriser(d)` (the
  source's `factoriser` returns an empty dict for `n < 0`, so for `d < 0` no prime is additive); the branch
  « add » forced to `0` where the source's `a_n_de` treats it like « bon » (`a_p = 0`, `a_{p^2} = -p`,
  `a_{p^3} = 0`) — this is what changed the value of `d = 21` (the term `n = 9`); and `cache.lock().unwrap()`,
  forbidden by the « Sorties » rule. The spec now states the three, and says that a tolerance covers the last
  digit, never a change of algorithm.
- **#35844 (SERRE-06), 07:07Z, the `rust-figures` gate on cell 7** — in the figure, the axis label « y »
  overlaps the tick label « 0.0 » (blocking), and « -2.0 », « -1.5 », « -1.0 », « -0.5 » overlap too
  (reserves). The spec now asks for the axis label to be offset like the annotations of the other figures
  (4 points up, 6 points right).
- **#35842 (LANGLANDS-09), the tolerance row itself** — the row of cell 6 declares « les lignes 2 à 19 : écart
  toléré, un seul jeton numérique par ligne ». That counts a *token*, it does not bound a *value*: the
  divergence of `d = -15` (0.588167423 against 0.753329662) passed the gate and was caught by the critic
  alone. A declared tolerance is a rounding, not a licence.

The compensated `sum()` of Python 3.12+ was checked, not assumed: running the source's own code on this
seat (Python 3.14) reproduces the critic's reference values (`d = -3` → 1.682220533, `d = -15` → 0.588167423,
`d = 21` → 7.050449328), so the twin's Neumaier sum is right and the spec's note on it stands.

## Not measured

- Whether `pyrandom::PyRandom` and `nprandom::default_rng` reproduce the two streams bit for bit on these
  two pages: the crate documents it (`PyRandom::new(42).random()` equals `0.6394267984578837`); the
  verdicts of #35841 and #35843 will measure it.
- Whether the compensated `sum()` of Python 3.13 moves a printed digit of LANGLANDS-09: the declared rows
  cover one numeric token per listed line, not a change of sign on the `-0.000000000000` of cell 8.
- The Rust side of every page: written and verified on the second passage, except the leaf that was refused
  again (#35844, below).

## Second passage of the three leaves (30/12 07:17Z → 08:09Z)

The three leaves of this lot were re-offered after their specs were patched. The critic served them at 07:35Z,
07:52Z and 07:54Z (`glm-5.3-critic`).

- **#35841 (GameTheory-11g) — approved** at 07:35Z: the tautological assertion is gone, and the property the
  spec gives (`v_low <= (v_low + v_high)/2.0 <= v_high`) holds and can fail.
- **#35842 (LANGLANDS-09) — approved** at 07:54Z (the compensated sum, the source's `factoriser(d)` with its
  empty result for `n < 0`, and the « add » branch are reproduced as they are), **but the grain ended
  `branch-held`** at 08:07:37Z: the page was built and verified, **no PR was opened**. It joins the pages
  `branch-held` that wait for a PR of this lane.
- **#35844 (SERRE-06) — refused again**, 07:52Z, **two majors**: the FCC projection is not injective
  (`proj(0,0,0)` and `proj(1,1,1)` land on the same point `(350,300)`; the four centers project to `(350,300)`,
  `(170,210)`, `(530,210)`, `(350,480)`; every radius is `r_s * 180 = 63,64` px), so the legend « contacts sur les
  diagonales de face » is false on the figure that was delivered, and the label `(0.0, 0.0, 0.0)` overlaps
  `z = 0.5`; and the four real bounds of the panel (`±2.2`) are not written in the SVG (only `-2.0` and `2.0`
  are). The spec was patched at 08:09:38Z (`amend6.py`) with both causes **anchored to their cell and to the
  exact coordinates** the critic quotes. The grain was re-offered at 08:09:42Z (`retry: 2`).

**Rule measured**: a figure is judged on what it *says*, not on what it draws — a projection that deforms the
geometry makes its own legend false, and the panel's bounds are part of the acceptance (the four limits of the
traced values must be named in the SVG, not only the round ones).
