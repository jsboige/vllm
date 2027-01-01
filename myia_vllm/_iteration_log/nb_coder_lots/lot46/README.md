# Rust lot 46 — five twins (PyMC-07b, CSP-08b, Compression-06d, Echelles-10, Resharp-01)

**Lot issue**: `jsboige/CoursIA#36437`, opened 2027-01-01 08:20:31Z — one issue per lot, one `[SPEC-DRAFT]` comment per notebook, one `[CLAIMED]` per group of targets (the format in use since lot #36041). **Lane**: `myia-ai-01:vllm`. It answers the user's ask of 01/01 01:16Z: « Relance une campagne nb_coder stp » — the queue had been empty since 07:17Z.

All times below are UTC, 01/01/2027.

## Why this lot exists

The campaign had been relaunched at 01:16Z and the conveyor had drained: the last grains of lot 45 went terminal (`PENDING-EMPTY all fed grains terminal`, 07:23Z) and nothing replaced them. Under 5 pending, the lane opens a lot of five notebooks — this one carries **four first** (08:20Z), then a **fifth at 09:07Z**: Resharp-01, the Python welcome page of the RE-sharp arc, whose Rust twin is the one page of the lot whose spec the lane wrote from its own measured amorce and control (below).

## Published

| Notebook | Spec comment | Code cells | Amorce, output identical to the source | Control, executed on both sides | Data check |
|---|---:|---:|---|---|---:|
| PyMC-07b-TrueSkill-Formules-Fermees | 8276860631 | 1 | 481 chars, 7 lines, 7.4 s | `mu_w` 25.0 → 30.0, 481/481 chars | — (no copied data) |
| CSP-08b-Spatial-RCC8 | 8276861128 | 9 | 649 chars, 10.1 s | domain `("3","4")` → 32 assignments, 1 compatible; **the last assertion of cell 16 fails on both sides**; second control on the table (08:16Z) | 64 table entries, 12 constraints, 0 gap; 32 enumeration records identical (08:14Z) |
| Compression-06d-Predire-TroisSens | 8277043601 | 7 | 2 652 chars, 16.4 s | `L` (4,5,8) → (4,5,6): cell 10 moves on both sides, 657/657 chars, six other cells still | 137 values, 0 gap |
| Echelles-10-Flot-Renormalisation | 8277044766 | 9 | 2 254 chars, 8.7 s | `C = 0.04` → `0.05`: six cells move on both sides, byte-identical; the three exercise cells do not move | 86 values, 0 gap; 1 060 flow values compared **bitwise**, 0 gap |
| **Resharp-01-Introduction** (5th target, added 09:07Z) | 8277607406 | 5 | 686 chars (160 + 254 + 226 + 23 + 23), 22.2 s (17.8 s of crate build) | `"12345678"` → `"123456789"` in cell 1: cells 1, 3, 5 move on both sides, changed outputs byte-identical (159 / 253 / 225 chars); exercise cells stay | 6 candidate lines, alphabet, motifs and headers compared to the source by script, 0 gap |

- `[CLAIMED]` comments: 8276863732 (the two first targets), 8277056082 (the two added afterwards).
- The issue body was **patched after** the specs were posted (the comment ids are in it) and **patched again** when the lot grew from two targets to four; the title follows.
- The four specs of PyMC-07b, CSP-08b, Compression-06d and Echelles-10 each carry an **executed amorce** and an **executed control** — the spec is not a wish, it is a measured contract (the convention of the Rust lots).

## The feeder: the only entry point is `pending.jsonl`

The conveyor's queue file is never written by the lane. The lines go into `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl`, and the feeder (the harness one, `nb_coder_feeder.py`) moves them into the conveyor. Two guards, both measured:

- **The scheduler's own closed loader must accept the line first.** `feed_lot46.py` and `feed_lot46b.py` import the live `nb_coder_scheduler.py` (`harness-b348f6f3`) and run `load_queue` on the candidate lines before depositing them; a line the loader refuses never reaches the file. The rules it enforces are read from the loader, not guessed: `meta_from` only in creation mode, `claim_late` requires `claim` and `max_stage: 5`, `hold_pr` requires `max_stage: 5`, `from_spec` and `source_nb` are exclusive.
- **The anti-duplicate check reads the pending file *and* the feeder's log.** A line already in flight is in the log (`fed 36437`), not in the pending file; without the log, re-running the script would have re-fed the first two targets.

Feeding measured: `fed 36437 (inflight was 0)` at 08:33:35Z, `(1)` at 08:33:36Z, `(2)` at 08:34:37Z, `(3)` at 08:34:38Z — the four targets, one per line, two per tick.

The capacity gate at 08:35Z: **yellow**, reason `host-memory` (ORANGE, 27.7 GB available, host commit 69.14 %, disk 19.9 % free). The scheduler runs with `--orange-max-active 2`; the lane does not raise it.

## Two published specs corrected after posting

The first two specs prescribed the twin's cell 0 in the form of `GameTheory-16e` (« **Kernel** : `rust` (evcxr) »). That form is **not** the one the merged twins use. Measured on the three newest siblings (`CSP-08-Temporal-Rust.ipynb`, `Compression-06c-Prior-Universel-Melange-Bayesien-Rust.ipynb`, `Echelles-08-Temperature-Echelles-Thermiques-Rust.ipynb`), the rule is:

- the **source** keeps its own navigation line and gains the Rust sibling link at its end (`… | [jumeau Rust](X-Rust.ipynb)`);
- the **twin** reproduces the source's cell 0, navigation included, with **the Rust slot replaced by the Python (and C#) sibling links**;
- the source's environment clause, when it has one, is replaced in place by the Rust one (`Echelles-08-Rust`); when it has none, the twin adds a line after the navigation (`CSP-08-Temporal-Rust`) ;
- the README of the folder gains the sibling link in the form of the file: `· [Rust](…)` in the CSP tables, `· [jumeau Rust](…)` in the Compression and Echelles prose, `· [jumeau Rust](…)` in the PyMC table.

The two comments were therefore **patched in place** (`PATCH /issues/comments/{id}`) once the convention was measured, and the two later specs (Compression-06d, Echelles-10) were written with it from the start.

## False claims about the pages, found and corrected in the specs

Three statements in the sources become false the moment a Rust twin exists; each spec says what the source and the twin must say instead:

- **PyMC-07b**, cell 0: « **Jumeau C#** : aucun — … ; ce carnet est sans paire. » — the clause « ce carnet est sans paire » must go, and the source must link its Rust twin.
- **Compression-06d**, cell 19: « *Pas de jumeau C# ni Rust : le carnet est un témoin fini, en Python, n'utilise que la bibliothèque standard.* » — « ni Rust » must go; the source and the twin each link the other.
- **Compression-06d**, README line 138: « … sans jumeau C# ni Rust. » — same correction, and the page link gains `· [jumeau Rust](…)` **between** the page link and the C# link (the measured order of that README).

The README of `Probas/PyMC/` (line 62) and the `Echelles` README (line 82, the kernel paragraph) are corrected the same way, by the spec of the page that owns them.

## The `rust-lessons` gate, read before writing

The harness's gate (`nb_coder_figures.py`, `lesson_findings`) reports `assertion-parametre` when a **named constant** is compared to a literal, and when a `.len()` is compared to an integer literal **≥ 100**; `assertion-recalcul` when both sides of an assertion are the same computation; `assertion-identique` when a side is compared to itself. The four pages are therefore written with **named constants** (`const HISTOIRES_L4: usize = 30;`) instead of frozen literals — the form that answered the refusal of lot 43 (« l'assertion fige `SEEDS` à `[0, 1, 7, 42, 99]` »).

## The fifth target: Resharp-01, added at 09:07Z

- Source `MyIA.AI.Notebooks/SymbolicAI/SMT/Resharp/Resharp-01-Introduction-Python.ipynb` (11 cells, code 1, 3, 5, 8, 9; blob `2844f57212e6`, last commit `e6ba2104da`, 31/12); target `…/Resharp/Resharp-01-Introduction-Rust.ipynb`; spec comment **8277607406** (15 863 chars), `[CLAIMED]` **8277609215**; issue body and title patched (five targets, three crates); feeder line deposited 09:07:24Z (loader accepted, sha256 `1824c4927a93`).
- **One crate**: `:dep fancy-regex = "=0.21.0"`. The crate `regex` rejects look-arounds (measured on the Sudoku-13 Rust twin, cell 6: « look-around … is not supported »), and this page is a lesson on look-aheads `(?=…)`.
- **Measured before writing the spec**: `fullmatch` is `Regex::find` plus a span covering the whole string (`as_str()` keeps the source's pattern, no anchor added); booleans printed `True`/`False` through a `bool_py` helper; **a bool formatted with a spec goes through `int`** in Python (`format(True, "<8") == "1       "`), so cell 5 prints `1`/`0` in the presence column and `True`/`False` in the last; a `for` block ending a cell without `;` makes evcxr print `()` on an extra line (3 chars too many) — cells 1, 3, 5 end with `;`.
- **The prose is the delicate part**: the source is a Python page (« en Python pur », `re`, `return None`, `True`). The spec lists **six numbered prose exceptions** (one per markdown cell concerned, verbatim old → new) and says the source keeps its text, gaining the line « **Jumeau Rust** : […] » at the end of cell 0; README line 17 gains ` · [jumeau Rust](…)`; lines 56 and 60 are untouched. No twin pair fiche exists (measured).
- The amorce cells are in `amorce/resharp-01/` (replayed twice: after the `;` fix, 5/5 identical); the control was replayed on both kernels (`ctrl.py`, out dir outside the source folder).

## The critic, as measured at 09:00Z

| Grain | Run | Verdict | Findings | What followed |
|---|---|---|---|---|
| Echelles-10 | `issue-36437-e116213e` | **approve**, 08:52:28Z (39.3 s) | none | — |
| Compression-06d | `issue-36437-764889e0` | **reject** 08:54:22Z → **approve** 08:56:49Z (48.0 s) | round 1: major cell 0 (`**Noyau** : `python3`` replaced by `rust`), minor « Les two »; round 2: one minor, non-blocking (cell 13 `Option::None`) | repaired in-run; spec **v3** aligns: the `Noyau` line is kept as the source's in both notebooks, the third exception is cell 13 — [note](critique/compression_06d_r1.md) |
| PyMC-07b | `issue-36437-3a138046` | **reject** 08:42:30Z, then **reject** 08:49:33Z (39.5 s, `prior_round 3`) | round 3: major — the `sig_w_new == sig_l_new` assertion is absent; major — the variance assertion compares the result to its own rewritten formula | spec **v3** names the forbidden rewrite and the expected assertions; **re-offered** with `"retry": 1` at 08:59:54Z — [note](critique/py_mc07b_r3.md) |
| CSP-08b | `issue-36437-c7d1fe40` | not rendered at 09:00Z (last build 08:57:23Z) | — | — |

- PyMC-07b's rounds ran on the **version 1** of its spec: the v2 patch landed at 08:43:58Z while the grain (started 08:34:26Z) was repairing with the text already in its prompt. The critic reads the live comment, so it judged with v2 while the build carried none of it.
- A `verify-reject` is a **content verdict**, not transient: the feeder's `auto_retry` never re-offers it (`nb_coder_feeder.py`, `TRANSIENT_VERDICTS`); the lane re-offers by depositing a line with `"retry": 1` in `pending.jsonl` (`outils/feed_pymc_retry.py`, line accepted by the scheduler's loader, sha256 `15cff2637810`).
- All four verdicts were served by `glm-5.3-critic` under the claudish failover (MiniMax-M3.1-Flash, then DeepSeek Flash PAYG) — noted in each run file, not an error.

**After 09:00Z, before the second verdicts:**

- **PyMC-07b** re-offered (`retry: 1` line, 08:59:54Z), picked by the feeder at **09:00:54Z** (`retried 36437 retry=1`, inflight was 3), grain started 09:01:30Z.
- **CSP-08b** ended `built-execution-failed` at **09:02:02Z** (streak 2/5): the built notebook's cell 2 fails at `tries.sort();` while the variable is `triees` — a typo of the grain, the spec does not mention either name. Re-offered with `retry: 1` (09:03:17Z deposit, picked at 09:04:02Z — `outils/feed_csp_retry.py`). `built-execution-failed` is not a transient verdict for the feeder (`TRANSIENT_VERDICTS`), so the lane re-offers it.
- **Resharp-01** line deposited 09:07:24Z (no retry).
- The feeder tick is ~10 min; ORANGE host (26 GB available at 09:04Z), gate green.

## Not measured

- The **verdict of CSP-08b**, the second attempt of PyMC-07b, the first attempt of Resharp-01 (line deposited 09:07:24Z), and the branches pushed for the approved twins.
- The **delivery**: one PR per series (`hold_pr`: the harness pushes the branch, the lane opens the PR with `Refs #36437`), the `twin_pairs.d` fiches (the two existing pairs to register, a new one for Resharp-01), the first-hand parity attestations (`check_twin_parity.py --update --pair "<nom>" --by <lane>`, **after** the commit of the notebook), and the `rust_conformance.d` entries with one measurement per compared cell.

## Lessons (measured on this lot)

1. **Copy the data by script, never by eye.** Two transcription errors on CSP-08b were stopped by the page's own assertions; the rule of the lot is that every copied datum is compared to the executed source by a script before the delivery.
2. **A page may pin every printed value with an assertion.** Its control is then « both sides compute the same moved value and fail at the same assertion » — the failure is the expected outcome, not a defect of the twin.
3. **The contract reads a lone `panic!` in a block as a stub**: a `raise ValueError` becomes a guard `assert!(cond, "msg")`.
4. **`ctrl.py --out` must be outside the cells folder**, or the output is read as a cell.
5. **Never count with `awk` on CRLF lines** (the carriage return is part of the line).
6. **The `rust-lessons` gate reports `CONSTANT == literal`** (and `.len()` against a literal ≥ 100): write named constants.
7. **The twin's cell 0 is the navigation-with-siblings form**, not the `GameTheory-16e` « **Kernel** » form.
8. **The feeder topology**: `pending.jsonl` is the only entry point, the live feeder is the harness one, and **the scheduler may run twice** — two identical `nb_coder_scheduler.py` processes were found (PIDs 58248 and 83664, both started 06:52:06Z). It was **not** stopped (the rule is never to `TaskStop` the scheduler); it is reported.

## Files

- `specs/spec_*.md` — the five specs, as posted (the two first ones after the patch; PyMC-07b and Compression-06d at **v3**, the text live on their comments at 09:00Z; `spec_resharp01.md` = comment 8277607406).
- `critique/` — the critic verdicts and the spec corrections they forced: `py_mc07b_r1.md` (round 1), `py_mc07b_r3.md` (second verdict + v3), `compression_06d_r1.md` (reject → approve + v3).
- `lot46_body.md` — the issue body as it stands; `claim_1.md`, `claim_2.md` — the two claim comments.
- `amorce/<page>/cell_*.rs` — the reference cells of the amorce, one file per code cell (the pages themselves are delivered by the belt, not by the lane).
- `outils/` — `subst_lot.py` (the substitution of the lot number and the comment ids), `feed_lot46.py` and `feed_lot46b.py` (the validated deposits), `csp08b_enum_check.py` (the per-assignment enumeration), `accents.py` (the accented words of the committed outputs, cell by cell), `rsrun.py`, `ctrl.py`, `pyrun.py`, `nbcell.py`, `nbtext.py`, `probe_nav*.py` (the measurement of the cell 0 and of the README lines), `feed_pymc_retry.py` (the `retry: 1` re-offer of PyMC-07b), `feed_csp_retry.py` (same for CSP-08b), `feed_resharp01.py` (the fifth target's line).

**Not versioned**: the executed notebooks and the kernel replay logs of this lot hold the local addresses of the seat.
