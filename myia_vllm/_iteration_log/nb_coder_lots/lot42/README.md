# C# lot 42 — five twins (ANALYSE-18, Argumentation-06g, Lean-47, GOL-10, LANGLANDS-07)

**Lot issue**: `jsboige/CoursIA#36382`, opened 2027-01-01 02:24:39Z — one issue per lot, one `[SPEC-DRAFT]` comment per notebook, one `[CLAIMED]` (the format in use since lot #36041). **Lane**: `myia-ai-01:vllm`. It answers the user's ask of 01/01 01:16Z: « Relance une campagne nb_coder stp ».

All times below are UTC, 01/01/2027.

## Published

| Notebook | Spec comment | Source output lines, word for word | Same numbers, .NET layout | Demonstration cells with a check that throws | Stubs |
|---|---:|---:|---:|---:|---:|

| ANALYSE-18 | 8271581812 | 16 / 17 | 1 | 5 / 5 | 3 |
| Argumentation-06g | 8271582929 | 10 / 33 | 23 | 6 / 6 | 3 |
| Lean-47 | 8271583986 | 47 / 71 | 24 | 6 / 6 | 3 |
| GOL-10 | 8271584990 | 49 / 54 | 5 | 11 / 11 | 3 |
| LANGLANDS-07 | 8271627269 | 129 / 131 | 2 | 11 / 11 | 12 (four exercises, as in the source) |

- `[CLAIMED]` comment 8271595148: posted with four paths at 02:57Z, completed in place with the fifth at 02:59Z (a patch that never drops a target; `publish42_20270101.py patch-claim`).
- Pinned harness (`harness-b348f6f3`), `nb_coder_leaf_check.py --issue 36382`: `feedable: true`, `last_marker: ["CLAIMED", "myia-ai-01:vllm"]`. Its `rust_on_main: false` is the same reading as on lot 41, whose four grains started at attempt 1: not a feed condition.
- Each posted comment was read again and compared with the local file: identical, LF only (`verify`).
- Feeder: four lines written to `pending.jsonl` at 02:57:54Z and taken by the feeder within two minutes; the fifth at 03:00:04Z.
- **First launch: ANALYSE-18 at 02:58:50Z, attempt 1** (run `issue-36382-6d66539d`). At 03:00Z: three grains pending, gate green, host ORANGE (27.7 GB available).
- The issue body's five placeholders `<id-…>` were replaced by the comment ids at 03:02Z.

## Selection, measured

Twelve candidates examined one by one (`select42_20270101.py`, kept in `../../nb_coder_claim_scan_20270101/`): three already taken by other lanes — found only by the claim search on the **exact target file name**, in bodies **and comments** — four free but excluded for a measured reason each, five kept (`lot42_body.md`). Before posting, the claim search was run again (02:55Z, four targets `unclaimed`; 02:58Z, the fifth `mine`, i.e. the lot's own issue) and the census too (no C# twin on `main`).

## What the lane's proofreading corrected before publication

The instrument is `proof42.py`: it reruns every amorce, compares its output word for word with the committed outputs of the source, checks the header and the footer against git and looks for banned patterns. **Every figure below comes from it or from reading the code; none from a writer's answer.** The reports are the `proof_*.out` files.

- **Printed forms.** The first "identical" figures of three pages came from rebuilt Python layout (`PairText`, `FmtCouples`/`FmtInts`/`Etiquette`, a `Fraction(…)` reconstruction) — the stale rule carried by the lot-41 models. All removed. The five specs state the coordinator's rule of 31/12: numbers and verdicts from Python, layout from C#, no utility that imitates Python.
- **`System.Diagnostics.Debug.Assert` checks nothing outside a debug build.** Measured (`dbgprobe_20270101.py`): `DEBUG` is not defined and a false assert lets the script continue. The ten second routes of GOL-10 were inert. Replaced by checks that throw.
- **A `// Exige :` comment with no check behind it**: eight of eleven on LANGLANDS-07. Refused; each now has a check that throws.
- **Checks that restate the formula they verify**: Lean-47 (a partition summed to its own total), Argumentation-06g (cells 6 and 9), GOL-10 (the printed expression evaluated twice; the same predicate counted twice). Replaced by another route or a mathematical property.
- **Value defects caught by the word-for-word comparison** (LANGLANDS-07): four concrete points printed for three — the point `(-1, 0)` was added twice, as `y` and as `-y` when `y = 0`; three rounding-noise gaps different from the source's — the polynomial was evaluated in another order than the source.
- **Constants copied from a Python output**: `Fraction.Of(1, 5)` (ANALYSE-18), `"… 546/546 configurations d'accord"` hard-coded while the independent oracle was not ported (Argumentation-06g), `== 3` (GOL-10). Replaced by computed routes.
- **Missing content**: no stub on two pages, no second route on three, one incomplete spec.
- **`#nullable enable`** at the head of each exercise cell that annotates a reference type with `?` — a cell compiles alone in the notebook and would emit CS8632.
- **A slip of mine**: I suggested the name `FormeExposant` for the exponent rewrite; a `Forme*` name reads as "Python-form imitation". Renamed `NotationScientifique`.

## Not measured

- The grains were running at 03:02Z: no critic verdict on this lot yet.
- What the producers will make of the specs; the replay of each twin in a fresh `.net-csharp` kernel, to be done on the series branch.

## Delivered (01/01, PR `jsboige/CoursIA#36423`)

Five twins C# approved by the critic (verdicts read in the `verify-36382.json` of each run folder: `approve` for ANALYSE-18, Argumentation-06g, GOL-10, LANGLANDS-07, Lean-47), delivered in one series PR — head `d197638fb482`, 26 files, `Refs #36382`.

- **Series branch** `ai01-vllm/series-csharp-42`, built in the worktree `D:/vllm/.tmp/cs_s42` from the read-only clone `D:/Production/nbcoder/coursia-tapis` (sparse cone of six folders). The five grain branches merged without a conflict; the branch was then levelled with `origin/main` (two unrelated commits), no conflict either.
- **Replay, per twin, in a fresh `.net-csharp` kernel on this seat**: 8, 9, 13, 16 and 9 code cells (ANALYSE-18, Argumentation-06g, GOL-10, LANGLANDS-07, Lean-47), 0 error, **0 difference** with the outputs the harness had committed — and the committed outputs are themselves identical, cell by cell, with the notebook the harness built (`nb_36382_built.ipynb`).
- **Harness gates, played locally on each replayed twin**: 17/17 green on the five (`series42_d.py`, the pinned harness imported read-only).
- **Pair registry, two cases.** ANALYSE-18 already had a fiche (python + rust, 30/12): the delivery grain does not register the C# side and its attestation 0002 is a measured reseal of the navigation link, with no C# imprint — the C# side is therefore declared here (path, engine, entry, delivery gap) and attested by hand (0003, `audit_kind: manual`). The four other pages had **no fiche at all**: it is born in the grain branch (python + csharp) with the harness's measured attestation 0001 (C# imprints included). Their Rust twin stays **unregistered** — it is on `main` without a fiche, before this PR, and this PR does not touch it.
- **Repository guards**: green except `check_notebook_nav_chain.py` and `check_notebook_navlinks.py`. Replayed in a second worktree on `origin/main` with the same cone: `navlinks` identical byte for byte; `nav chain` 82 findings in common, **one more** on the series — the C# twin of Lean-47 carries the same link to `VERIF-10-Conjecture-De-Vaught-Python.ipynb` as its Python and Rust twins, already flagged at the same place on `main`; the target exists on `origin/main` (`git ls-tree`) and its folder is outside the working cone.
- **Line endings**: measured per file against `origin/main` — **no CRLF added** on any of the 26 files (the `git commit -a` trap of #36083 avoided: named paths only).
- `[DELIVERED]` posted on the lot issue (comment 8275613077): nothing left to feed on this lot.

## Standby

`VERIF-10-Conjecture-De-Vaught` was written as a replacement in case LANGLANDS-07 had failed. It was not needed: kept in `standby/` of this folder, proofread once (34 of 34 source lines word for word), to be retitled before any offer. The folder of lot 43 is the Rust lot 43 (`CoursIA#36133`): the standby does not go there.

## Files

- `lot42_body.md` (the issue body as it stands), `claim42.md`, `spec_*.md` (as posted), `*_amorce.csx` and `*_amorce.out`.
- Tools: `proof42.py` (the proofreading), `publish42_20270101.py` (`targets`, `census`, `scan`, `post-specs`, `post-claim`, `patch-claim`, `patch-body`, `verify`; nothing posts without `--apply`, no spec posts without a green proofreading), `feed42.py`, `dbgprobe_20270101.py`, `runs36382.py`, `verdicts_lot.py`.
- Logs: `publish_*.out`, `post_*.out`, `feed42_wave*.out`, `leafcheck42_5.out`, `proof_*.out`.
- Series (01/01, PR #36423): `series42/` holds the series tooling (`series42_a.py` worktree and merges, `_b` registration of the C# side, `_c` replay and comparison with the tape, `_d` harness gates, `_e`/`_e2` attestation and seal, `_f` levelling with `main` and measurement of the touched cells, `_g` the inherited-red proof, `_h` the line-ending control), the PR body (`body42.md`), the `[DELIVERED]` poster (`post_delivered42.py`) and the logs of the push, of the PR and of the five replays.
