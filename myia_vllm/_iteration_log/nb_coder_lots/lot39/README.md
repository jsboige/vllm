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
10. **`myia_nb`** is declared by `:dep myia_nb = { path = "../Config/rust/myia_nb" }` one level under
    `MyIA.AI.Notebooks/` (`../../…` two levels), first line of the first code cell, once;
    `wire_myia_nb.py --apply` writes it.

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

## Not measured

- Whether `pyrandom::PyRandom` and `nprandom::default_rng` reproduce the two streams bit for bit on these
  two pages: the crate documents it (`PyRandom::new(42).random()` equals `0.6394267984578837`); the
  verdicts of #35841 and #35843 will measure it.
- Whether the compensated `sum()` of Python 3.13 moves a printed digit of LANGLANDS-09: the declared rows
  cover one numeric token per listed line, not a change of sign on the `-0.000000000000` of cell 8.
- The Rust side of every page: nothing has been written yet.
