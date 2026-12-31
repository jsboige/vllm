# Rust lot n°44 — `QCProjet-01-QC-Top4-OOS-Extension` (31 Dec 2026)

**Published and fed on 31/12 at 05:41-05:43Z.** Issue **#36153** (`[Origami Rust] Lot « Rust · vllm n°44 » …`,
jsboige/CoursIA) carries one `[SPEC-DRAFT]` comment (**8245546297**, 20 107 chars) and one `[CLAIMED]`
comment (**8245548647**), both re-read after posting; the issue body names the spec comment id and the
claim. The grain is in `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` (same line shape as lots 41-43:
`claim`, `max_stage 5`, `hold_pr`, `repair_rounds 3`, `timeout 5400`, `claim_late`, `meta_from`
`QCResearch-01-Intraday-Volume-Periodicity-Rust.ipynb`). Gate at feed time: **green** (4 running,
0 waiting, host memory VERT, 29.3 GB available, commit 65.9 %). The belt took it: `running: #36153`
at 05:44Z.

Second free candidate of the « crate » census of 31/12 ([census](../supply_census_crate_20261231.md)):
the page reads nothing — no random, no disk, no network, no clock, no solver, no figure, no exercise.
It lays numbers out.

Source: `MyIA.AI.Notebooks/QuantConnect/projects/_docs/QCProjet-01-QC-Top4-OOS-Extension-Python.ipynb`
— **14 cells, 3 of code (2, 4, 11)**; blob `8c005a1560c8`, last commit `17049322cb` of 22/12,
`origin/main` = `e8312dba926e`. Its only import is `pandas`. The twin needs **nothing** (`std` alone).
The folder `_docs/` has no `README.md` (measured), so the delivery has no README row to add.

| Cell | What it does | What the twin must reproduce |
| --- | --- | --- |
| 2 | an in-sample frame, `set_index('Strategy')`, `to_string()` | the IS table: 4 rows, 4 columns, **one block**, lines of 57 chars |
| 4 | an out-of-sample frame, same call | the OOS table: 4 rows, 9 columns, **two blocks**, lines of 76 then 69 chars |
| 11 | ten `print` of literals | the scorecard: **recalculated** from the OOS table, never copied |

## The layout of a rendered frame — measured, and confirmed by token positions

The rules below were read from the rendering library's sources and checked against the committed
outputs: the amorce that applies them prints the same text, byte for byte.

- **Nature of a column.** Numeric (every value is a number) or text (the values are strings:
  `"15.2%"`, `"N/A"`, `"+74.4%"`, `"OOS_FAIL"`). Numeric: the header cell is `" " + header`, each
  value `" " + value`. Text: the header is bare, each value `" " + value`.
- **Widths.** `W = max(len(header cell), len(value cells))`, right-justified. The index column is
  left-justified in `W_idx` (17 here: `TrendStocks-Alpha`); its header cell is empty; the index name
  (`Strategy`) is written on its own line under the headers.
- **Row assembly.** Each cell padded to its width, then one separator space after each cell **except
  the last**.
- **Wrapping** (reference width 80): `lwidth = 80 − (W_idx + 1)` = 62; accumulate `W + 1` per column;
  open a block before column *i* when `cumul + 2 > lwidth` (`cumul + 1 > lwidth` if *i* is the last
  column); blocks are joined by an empty line.
- **Markers.** A non-final block carries a marker column of width 2 (`" \"` on the header line, two
  spaces elsewhere); the final block a marker of width 1 (one space). A table that fits in one block
  has **neither marker nor trailing space**.

| Table | Index | Columns and widths | Blocks | Line width |
| --- | --- | --- | --- | --- |
| IS (cell 2) | 17 | `Project ID` 11 · `IS Sharpe` 10 · `IS CAGR` 7 · `IS MaxDD` 8 | 1 | 57 |
| OOS (cell 4) | 17 | `IS Sharpe` 10 · `OOS Sharpe` 11 · `Sharpe Delta` 13 · `OOS CAGR` 8 · `OOS MaxDD` 9 · `OOS Net Profit` 14 · `OOS Alpha` 10 · `OOS Beta` 9 · `Verdict` 13 | 2 (after `OOS MaxDD`) | 76, then 69 |

The OOS split recomputed: cumulative widths 11, 23, 37, 46, 56 for the first five columns (none
overflows: `56 + 2 = 58 ≤ 62`); the sixth raises the cumulation to 71 (`71 + 2 > 62`): **the block
changes there**.

**Two slips of the hand, both caught by a measure**: counting column positions by hand gave 56
against 57 (the model was right; `" IS Sharpe"` is 10 chars), and `W(Verdict)` is 13, not 12, because
of `OOS_DEGRADES`. Widths and positions are read by a script on the committed output, never counted.

## The amorce and the coordinator's control — EXECUTED on the seat ai-01, 31/12

Kernel `rust` (evcxr), **no crate**. The amorce prints 1 653 chars in three cells:

| Cell compared, Rust vs committed output | Result |
| --- | --- |
| 2 (IS table) | **identical**, 347 / 347 chars |
| 4 (OOS table) | **identical**, 882 / 882 chars |
| 11 (scorecard) | **identical**, 389 / 389 chars without the final line break (390 with it) |

Measured on the committed outputs: cells 2 and 4 are **expression values** (`execute_result`, no
final line break: the cell ends with the frame's `to_string()`), cell 11 a **printed stream** (390
chars, final line break included). The amorce's comparison strips that last break on both sides.

**Design decision — the scorecard is recalculated.** The source's cell 11 prints literals. The same
text is obtained by computation from the OOS table alone, and that computation gives **the same 390
characters byte for byte** (measured):

- the three count lines: a count over the `Verdict` column, the percentage `count × 100 // n`, the
  label right-aligned (`ljust`) to the longest label (`OOS_DEGRADES:`) — without that padding the text
  is 7 chars short;
- the portfolio: strategies sorted by descending OOS Sharpe, `OOS_FAIL` rows last and printed without
  Sharpe nor CAGR, the class deduced from the verdict (`OOS_HOLDS` → `CORE`, `OOS_DEGRADES` →
  `SATELLITE`, `OOS_FAIL` → `REJECTED`), Sharpe as `%.3f`.

**The designated input is the OOS MaxDD of TrendStocks-Alpha, `12.4%` → `11.4%`.** It leaves **both
scorecards still** while moving the OOS table on both sides. Executed (31/12, 05:39Z): `table 2
CHANGEE : rust == pandas : True`; one line moves on each side (index 3):

```text
   AVANT |TrendStocks-Alpha      0.609       0.850         0.241    19.3%     12.4%   |
   APRES |TrendStocks-Alpha      0.609       0.850         0.241    19.3%     11.4%   |
   RUST  |TrendStocks-Alpha      0.609       0.850         0.241    19.3%     11.4%   |
```

A second control was executed on the OOS Sharpe (`0.850` → `0.900`): the table moves by one line on
each side, identically; there the **recalculated** scorecard of the twin moves and the literal one of
the source does not. **That is the only divergence permitted between the two notebooks**, and the
consequence of recalculating instead of copying. The control to reproduce is the MaxDD one.

**Erratum on the spec's wording.** The spec comment calls the MaxDD « la seule entrée » that leaves
both scorecards still. That is stronger than the measure: the recalculated scorecard reads only the
names, the OOS Sharpe, the OOS CAGR and the verdicts, so the net profit, the alpha and the beta move
the table without moving it either (true by the function's inputs; **not executed** on those three).
An `[ERRATUM]` comment says so on #36153 (**8245846409**, 05:57:59Z, re-read after posting); the
designated control does not change.

## What the spec asks of the delivery

- Same cells, same indices; the layout types and functions in cell 2, before first use, without
  output of their own; **one** table-rendering function for both tables — no literal string, no
  hard-coded width, block or marker.
- **No constant copied from an output**: the notebook's only data are the source's (names, project
  ids, the figures of both tables); widths, blocks, markers, the scorecard's counts and the
  portfolio's order are **computed**. Second route: cell 4 re-reads the `IS Sharpe` from the table of
  cell 2 instead of copying it.
- **Prose**: the eleven markdown cells are kept whole, except cell 3 (methodology) and cell 12
  (technical lessons), which name objects of the Python API and are rewritten in words; `SMA200`
  becomes « filtre de tendance à 200 jours » in cells 6 to 9 and 13.
- **Tolerances**: none for cells 2, 4 and 11 — a difference on a line is a layout defect, not a
  tolerance to declare.
- **Registry**: no pair fiche exists for this page (measured); the delivery PR creates it
  (`rust_twin_registry.py write`), then the first-hand parity attestation after the commit, then the
  `rust_conformance.d/` entry. **Incoming link**: a `**Navigation**` line on the source's cell 0.

## Not measured yet

- The grain itself (built, verified, approved, branch held, PR) — fed at 05:43Z;
- the parity of the delivered twin and the registry entries its PR writes.
