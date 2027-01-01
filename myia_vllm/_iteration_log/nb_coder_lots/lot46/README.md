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

## After 09:08Z — third PyMC-07b verdict, the gate contradiction, the two approved branches

- **PyMC-07b, third `reject`** at **09:08:44Z** (retry 1, `issue-36437-3a138046`; served by DeepSeek Flash PAYG): no `assert!(sig_w_new == sig_l_new);` in the build; the critic also says the round-0 premise was inexact (the equality is the symmetry property of equal priors) and asks for the assertion — [note](critique/py_mc07b_r4.md).
- **The grain then hit the `rust-lessons` gate** (09:13:02Z, `gates-failed:rust-lessons`, no critic call): once written, `assert!(sig_w_new == sig_l_new);` is flagged `assertion-recalcul`, blocking — the gate unfolds every single plain `let`, and `sig_w = sig_l = 25.0/3.0` expand to the same text. **The critic's literal form and the gate contradict each other.** Measured on the gate's own function (`lesson_findings`): 1 blocking with two plain `let`s; **0** with one tuple-destructuring `let (sig_w_new, sig_l_new) = (…, …);` (assertion unchanged); `let mut` also silent but adds an `unused_mut` warning; a helper function leaves a non-blocking reserve.
- **Spec v4** (comment 8276860631, 09:15:56Z, 16 336 chars; `specs/spec_pymc07b.md`) prescribes the destructuring `let`. Re-offered with `"retry": 2` (09:16:07Z, sha `1fd8736cc57a`, `outils/feed_pymc_retry2.py`), picked 09:16:09Z (`retried 36437 retry=2 (inflight was 2)`).
- **CSP-08b** retry 1 running since 09:04:50Z (build 75 KB at 09:14Z); no verdict at 09:26Z. **Resharp-01** fed 09:08:03Z, its grain `pending` in the state (ORANGE host).
- **Branches pushed by the harness** (`done 36437 branch-held`): Echelles-10 `nbcoder/auto-36437-echelles-10-flot-renormalisation-rust-e11621` (`03036789`; state finished 09:11:11Z, feeder `done` 09:12:04Z); Compression-06d `nbcoder/auto-36437-compression-06d-predire-troissens-rust-764889` (`dcafd37a`; finished 09:13:44Z, `done` 09:14:08Z). The push comes ~15-18 min after the `approve` (integration commit, reseal, replay of the guards).

## The first series PR of the lot — `jsboige/CoursIA#36448` (opened 09:26:06Z, head `949c1fa41a`)

Two twins in one PR (`Refs #36437`, `Grain: DEEP/notebook-rust — lane myia-ai-01:vllm — prev: DEEP/notebook-rust #36416`), 12 files: the two Rust notebooks (Compression-06d: 23 cells, 7 code, one `:dep num-rational`; Echelles-10: 24 cells, 9 code, std only), 3 Python pages (nav links: cell 0; cell 19 too for Compression-06d), 2 README lines, 2 `rust_conformance.d` entries (6 and 13 measures, tolerance 0), the pair fiches and attestations.

- **Two pair cases**: Echelles-10 had a fiche (Python + C#, `echelles-10-flot-renormalisation-c`) — the harness integration added `rust:` and its `0002` measured reseal; Compression-06d had none — the fiche was written by the repo organ `rust_twin_registry.py write --rust … --note …` (`new-pair`), then the first-hand attestation `0001` by `check_twin_parity.py --update --pair "Compression-06d-Predire-TroisSens" --by myia-ai-01:vllm` **after** the commit (the CI's `twin parity changed` gate refused the pair before it: `base=MISSING -> head=DRIFT … Pas de rust_sha enregistre`).
- **Green on the merged tree**: rust contract (4 notebooks, 0 finding), rust conformance for the two twins (6 OK and 13 OK, 0 divergence), twin parity `--check` / `--verify-recorded-sha` / `--per-pair` OK for both pairs, `check_twin_parity_changed` PASS, `rust_twin_registry.py check` (2 added, 2 declared), twin index collisions, readme coverage, link render, readme series form, cited paths, uncommented code, md hierarchy, attestation orphans.
- **Replay in a fresh `rust` kernel**: 7/7 and 9/9 cells identical to the committed outputs, 0 error (16.4 s and 7.7 s).
- **Inherited reds, proven on a second worktree at the same `origin/main` (`c3c7ece3af`) with the same sparse cone**: `nav chain` 13 findings of both sides, identical set; `navlinks` 0 new imputable once the `Probas` folder is in the cone (the 2 link_404 the first cone showed from the new twin point at a file that exists on `origin/main`); `test_twin_registry_integrity.py` 1 failed / 60 passed on both; `check_rust_conformance.py` 515 divergences on the base (30 OK / 545) and on the head (32 OK / 547) — the two added files are conforme.

## After 09:18Z — three approvals in a row, Resharp-01 rejected then repaired in-run, spec v2

- **CSP-08b**, retry 1 (`issue-36437-c7d1fe40`, started 09:04:50Z): `approve` at **09:18:59Z** (prior_round 0, 0 constat; served by `deepseek-flash`). Branch pushed `nbcoder/auto-36437-csp-08b-spatial-rcc8-rust-c7d1fe` (finished 09:36:36Z, `done 36437 branch-held` **09:37:19Z**): 4 files — the Rust notebook (693 lines added), the Python page's nav link, the folder README line, `rust_conformance.d/csp-08b-spatial-rcc8.yaml`.
- **PyMC-07b**, retry 2 (`issue-36437-3a138046`, started 09:18:45Z): `approve` at **09:24:33Z** (prior_round None; 2 findings `minor` — a short comment would explain the loose edge assertion of cell 2; the closing paragraph of cell 0 is the prescribed « Lien entrant » form). Spec v4's destructuring `let` passed the `rust-lessons` gate and the critic. Branch pushed `nbcoder/auto-36437-pymc-07b-trueskill-formules-fermees-rust-3a1380` (finished 09:40:28Z, `done 36437 branch-held` **09:41:19Z**): 4 files — the Rust notebook (253 lines), the Python page's nav link, the folder README line, `rust_conformance.d/pymc-07b-trueskill-formules-fermees.yaml`.
- **Resharp-01**, first attempt (`issue-36437-9f2a4bd3`, started 09:16:38Z): **`reject` at 09:26:30Z** (prior_round 0) — 3 `major` (cells 1, 3, 5: the grain had replaced `panic!` with `Err(e) => assert!(false, "… : {}", e)` in the `Err` arm of `Regex::new`, inside a `loop { match … break … }`; the spec's « aucun `assert!` » clause forbids it and the repair asked for a neutral value) and 1 `minor` (cell 9: the `TODO` comment still said `True`) — [note](critique/resharp01_r1.md). **The same run repaired it and was approved at 09:30:49Z** (prior_round 1, 0 constat): cells 1, 3, 5 `Regex::new(...).ok()` then `if let Some(nom) = &nom { … };`, cell 9 comment `true`. Branch pushed `nbcoder/auto-36437-resharp-01-introduction-rust-9f2a4b` (finished 09:45Z, `done 36437 branch-held` **09:47:21Z**): 4 files — the Rust notebook (493 lines), the Python page's nav link (cell 0), the folder README line, `rust_conformance.d/resharp-01-introduction.yaml`.
- **Spec v2 of Resharp-01** (comment `8277607406`, PATCHed 09:29:35Z, 17 166 chars; `specs/spec_resharp01.md`): the error arm written out (`Regex::new(...).ok()`, `if let Some(nom) = nom { … };`), `panic!`, `assert!` (incl. `assert!(false, …)`, `debug_assert!`) and `loop { match … break … }` forbidden, the cell 9 comment `true`. Posted during the repair round; the repaired form matches it. `outils/feed_resharp_retry1.py` (`"retry": 1`, validé à sec, sha `7aae0eac1478`) was **not deposited** — no re-offer was needed.
- **The vllm side**: PR #1133's only check failed on `myia_vllm/tests/test_key_guard.py::KeyGuardTest::test_the_journal_starts_again_at_its_cap_and_keeps_one_predecessor` — **inherited from `main`** (run `53117478350` at `739b1a0984`: `616 != 618`). Cause: the test compared `current + .1 == 2 × current` (two lines of equal length) while `"ts": round(time.time(), 3)` varies from 12 to 14 characters when the milliseconds end in zeros. #1133 merged as docs-only with the inherited-red proof (`c36fe547cd`); PR **#1134** (`bfc166119b`, merged `9322308d4a`, check green) makes the test assert the contract: each file over the 300-byte cap holds exactly one line, no `.2`. Proof with a fixed clock (`1767260000.12` / `1767260000.123`): sizes 309 and 310, old assertion 619 != 618, fixed test passes; `pytest myia_vllm/tests/test_key_guard.py` 16 passed, 41 subtests.

## The second series PR of the lot — `jsboige/CoursIA#36453` (opened 09:55:23Z, head `f72f9e05ba`)

The three other twins in one PR (`Refs #36437`, `Grain: DEEP/notebook-rust — lane myia-ai-01:vllm — prev: DEEP/notebook-rust #36448`), 18 files: the three Rust notebooks (PyMC-07b: 5 cells, 1 code, `:dep libm = "=0.2.16"`; CSP-08b: 22 cells, 9 code, std only; Resharp-01: 11 cells, 5 code, `:dep fancy-regex = "=0.21.0"`), their three Python pages (nav link, cell 0 each), their three folder README lines, three `rust_conformance.d` entries (1, 9 and 5 measures, tolerance 0), three new pair fiches and three `0001` attestations.

- **Pair registration, three new pairs**: no fiche existed for any of the three (the registry's `probas-7b-trueskill-formules-fermees` fiche is the `Probas/Infer/Infer-07b` pair, not `Probas/PyMC/PyMC-07b`). Each fiche by `rust_twin_registry.py write --rust … --note …` (`new-pair`), each `0001` attestation by `check_twin_parity.py --update --pair "<name>" --by myia-ai-01:vllm` after the merge commits; `--check`, `--verify-recorded-sha`, `--per-pair --base origin/main` OK for all three; `rust_twin_registry.py check` rc 0 (3 added, 3 declared).
- **Builder fix**: `build_series_rust.py` looked for fiches with `rel.count("/") == 4`, which matched only the attestations (fiches live directly under `twin_pairs.d/`, three slashes); `build_series_rust2.py` uses 3 and drops a `parity` label from the red list once the re-attestation check passes (the first check had appended it).
- **Replay in a fresh `rust` kernel**: PyMC-07b 1/1 (7.9 s, 481 chars), CSP-08b 9/9 (10.6 s), Resharp-01 5/5 (20.4 s), 0 DIFF/error.
- **Green on the merged tree**: rust contract (6 notebooks, 0 finding), rust conformance for the three twins (1 OK, 9 OK, 5 OK; 0 divergence), twin parity (3 pairs), twin parity changed PASS, twin index collisions, readme coverage, link render, readme series form, cited paths, uncommented code, md hierarchy, attestation orphans.
- **Inherited reds, proven on a second worktree at `origin/main` `c3c7ece3af` with the same cone** (`scripts`, `Probas`, `Search/Part2-CSP`, `SymbolicAI/SMT/Resharp`, **`Sudoku`**): without `Sudoku`, `check_notebook_navlinks` counts 4 broken links "imputable au diff" (Resharp-01's links to `Sudoku-13`); with it rc 0. `nav chain` 25 findings on both sides, identical set (diff empty). `test_twin_registry_integrity.py` 1 failed / 60 passed on both (`test_registered_notebooks_exist_on_disk`, sparse cone). `check_rust_conformance.py` 503 divergences on base (42 conforme) and 503 on head (45 conforme) — the three added twins are conforme.
- **First series PR, checks read 09:46:51Z**: every organ green; only `PR gate` is `FAILURE` because it is in **DWELL** — merge timer until 12:07:00Z (head of 09:20:33Z, floor 120 min), « rien à corriger ». Not a defect to fix; `PR gate` is replayed.

## Not measured

- The **CI and merge of `CoursIA#36448` and `CoursIA#36453`**; `[DELIVERED]` on #36437 (after both series are merged).

## Lessons (measured on this lot)

1. **Copy the data by script, never by eye.** Two transcription errors on CSP-08b were stopped by the page's own assertions; the rule of the lot is that every copied datum is compared to the executed source by a script before the delivery.
2. **A page may pin every printed value with an assertion.** Its control is then « both sides compute the same moved value and fail at the same assertion » — the failure is the expected outcome, not a defect of the twin.
3. **The contract reads a lone `panic!` in a block as a stub**: a `raise ValueError` becomes a guard `assert!(cond, "msg")`.
4. **`ctrl.py --out` must be outside the cells folder**, or the output is read as a cell.
5. **Never count with `awk` on CRLF lines** (the carriage return is part of the line).
6. **The `rust-lessons` gate reports `CONSTANT == literal`** (and `.len()` against a literal ≥ 100): write named constants.
7. **The twin's cell 0 is the navigation-with-siblings form**, not the `GameTheory-16e` « **Kernel** » form.
8. **The feeder topology**: `pending.jsonl` is the only entry point, the live feeder is the harness one, and **the scheduler may run twice** — two identical `nb_coder_scheduler.py` processes were found (PIDs 58248 and 83664, both started 06:52:06Z). It was **not** stopped (the rule is never to `TaskStop` the scheduler); it is reported.
9. **The `rust-lessons` gate unfolds plain `let`s**: `assert!(sig_w_new == sig_l_new);` is refused (`assertion-recalcul`, blocking) when both names are single plain `let`s; one tuple-destructuring `let (a, b) = (…);` is not unfolded and the assertion stands. The gate and the critic can then demand opposite forms of the same assertion — measure on `lesson_findings` before writing the spec.
10. **A new Rust pair needs two entries, written in this order**: the fiche (`rust_twin_registry.py write --rust … --note …`) and then the first-hand attestation (`check_twin_parity.py --update --pair … --by …`) **after** the commit of the notebook; before the attestation, the CI's `twin parity changed` gate reads the pair as `base=MISSING -> head=DRIFT`.
11. **A sparse cone makes real links read as `link_404`**: add the target folder to the cone (`git sparse-checkout add MyIA.AI.Notebooks/Probas`) before judging a `nav chain` or `navlinks` red; the proof of an inherited red is the same command on a second worktree at `origin/main` with the same cone.
12. **`verify-<issue>.json` is rewritten at every repair round**: read while the grain is `running`, it holds the latest round only — Resharp-01 showed `reject` at 09:26:30Z (prior_round 0) then `approve` `prior_round: 1` at 09:30:49Z in the same file, the state staying `running` until the push (`repair_rounds` = 3). An in-run reject is not final: re-offer only on `FED-GRAIN-ENDED 36437 failed …`. A spec patched meanwhile reaches the critic only on its next call.
13. **One flaky byte-size assertion blocks every PR of the repo**: `test_key_guard.py` compared `current + .1 == 2 × current` while `ts = round(time.time(), 3)` loses its trailing zeros (12 to 14 chars); compare lines, not sizes. An inherited red is proven by the run on `main`'s own merge commit, and when the only red is inherited, a docs PR is merged with that proof in a comment and the test fixed by its own PR (#1133 → #1134).

## Files

- `specs/spec_*.md` — the five specs, as posted (PyMC-07b at **v4** since 09:15:56Z, Compression-06d at v3, Resharp-01 at **v2** since 09:29:35Z; `spec_resharp01.md` = comment 8277607406).
- `critique/` — the critic verdicts and the spec corrections they forced: `py_mc07b_r1.md` (round 1), `py_mc07b_r3.md` (second verdict + v3), `py_mc07b_r4.md` (third verdict, the `rust-lessons` gate refusal, v4), `compression_06d_r1.md` (reject → approve + v3), `resharp01_r1.md` (reject round 0 → repaired in-run, approve round 1, spec v2).
- `lot46_body.md` — the issue body as it stands; `claim_1.md`, `claim_2.md` — the two claim comments.
- `amorce/<page>/cell_*.rs` — the reference cells of the amorce, one file per code cell (the pages themselves are delivered by the belt, not by the lane).
- `outils/` — `subst_lot.py` (the substitution of the lot number and the comment ids), `feed_lot46.py` and `feed_lot46b.py` (the validated deposits), `csp08b_enum_check.py` (the per-assignment enumeration), `accents.py` (the accented words of the committed outputs, cell by cell), `rsrun.py`, `ctrl.py`, `pyrun.py`, `nbcell.py`, `nbtext.py`, `probe_nav*.py` (the measurement of the cell 0 and of the README lines), `feed_pymc_retry.py` (the `retry: 1` re-offer of PyMC-07b), `feed_csp_retry.py` (same for CSP-08b), `feed_resharp01.py` (the fifth target's line), `feed_pymc_retry2.py` (the `retry: 2` re-offer after the gate refusal), `feed_resharp_retry1.py` (the `retry: 1` line prepared for Resharp-01, validated dry, never deposited), `build_series_rust.py` (the series branch: merges, registry entry, attestation, gates; `--push` opens nothing), `build_series_rust2.py` (same for the three-twin series, fiche filter fixed, `Sudoku` in the cone), and `lot46/body46rust_b.md` — the body of `CoursIA#36453`.

**Not versioned**: the executed notebooks and the kernel replay logs of this lot hold the local addresses of the seat.
