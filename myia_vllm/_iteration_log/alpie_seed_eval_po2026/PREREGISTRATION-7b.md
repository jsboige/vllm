# Pre-registration 7b: replay of pass 7 — same arm, budget 75 min per seed, one seed per cycle

Registered at 2026-12-29T05:10Z, lane `myia-po-2026:vllm`, before any model call of the replay.
It amends `PREREGISTRATION-7.md` on **one point only, the time budget**, for a reason measured and
written in `passes_20261229/README.md`: with the pre-registered `--budget-minutes 25`, both seeds
of pass 7 stopped before the end (37 and 55 of 91 items played) and the pass is « not readable »
under its own rule. Nothing of pass 7 was scored, so nothing is being re-fitted: the arm, the
objects, the stop conditions and the reading rule are those of pre-registration 7.

## What pass 7 measured, and what changes

| measure (pass 7, 29/12) | value | consequence |
| --- | --- | --- |
| completion tokens per `code` item | 3 511 (seed 42), 3 295 (seed 43) for prompts of ~329 tokens | the volume, not the speed, sets the wall |
| generation speed (115 requests) | 72–81 tok/s, no slowdown with length | a pass is linear in its tokens |
| `code` section on one slot | ≈ 23–24 min | 25 min could not hold 91 items |
| whole pass, derived | ≈ 230 K completion tokens ≈ 55 min | 75 min holds it |

**Change**: `--budget-minutes 75` (the bench's default, the one the reference passes ran with).
**Unchanged**: `--profile sense_fleet`, `--max-tokens 8192`, `--niah-max-tokens 4096`,
`--workers 4`, the second loopback instance `-ngl 99 -c 32768 -np 1 --jinja --host 127.0.0.1
--port 5031 -a alpie-seed-q4 --reasoning-format deepseek`, the pins of pre-registration 7 (GGUF
sha256 `6395c97dd47c072f…`, `llama-server.exe` build 13526, bench sha256 `5f165ea4f5f06df3…`,
wrapper sha256 `b3b14e8a14577930…`, runner sha256 `8426c155b55bd801…`), the smoke before the
first pass.

The frozen bench is not touched. Its crash on the first budget-skipped item (line 1323,
`KeyError: 'seconds'`) is known: if a seed reaches 75 min, that seed ends there without a summary
line and is « not readable ». No retry of that seed.

## Windows

One seed per cycle, one launch per cycle, in the background, never two at once:

| seed | window | launch |
| :--: | --- | --- |
| 42 | cycle c205 (tir of 29/12 05:25Z) | `bench91_alpie.ps1 -Seeds @(42) -BudgetMinutes 75 -OutDir D:\Dev\vllm\.tmp\alpie91b-s42` |
| 43 | cycle c206 (tir of 29/12 07:25Z) | `bench91_alpie.ps1 -Seeds @(43) -BudgetMinutes 75 -OutDir D:\Dev\vllm\.tmp\alpie91b-s43` |

The output files of pass 7 stay under `.tmp/alpie91/` as they are; each replay writes to its own
folder given by `-OutDir` (`.tmp/alpie91b-s42/`, then `.tmp/alpie91b-s43/`), since the bench
refuses an existing output path and each window begins with its own smoke.
A window that does not open (incident on the seat, host guard, port busy) shifts its seed to the
next cycle and says so on the dashboard. **Dated end**: if by the c208 tir (29/12 09:25Z) a seed
has not been played, pass 7 stops there, « not readable », and is not replayed before the end of
the trial (02/01) without new evidence.

## Limits written in advance

- Calls: per window 1 smoke + 91 = **92 local calls** to the 9B model on this seat; **184** at
  most for the two. No external model API, no hub call, no judge model, no call to the prod engine.
- Downloads: none. No new build, no other quant, no other model.
- Time: ≤ 75 min per seed by the bench's own budget (expected ≈ 55–60 min).
- Disk: three result files per window under the lane's scratch (under 250 KiB each).
- Host: before each pass, commit charge < 96 % and ≥ 1.5 GiB of RAM free, else the runner stops.
- Not touched: the trial service on `:5027` (pass 7 left it up, pid 8432, health 200, 401 without
  key, re-read at 05:07Z), the Mellum container (stopped), any other port.

## Stop conditions

Those of pre-registration 7: no `/health` 200 within 240 s → « window not opened »; host guard
→ the pass is not played; the trial service stops answering → the runner's instance is stopped at
once, the service is relaunched, the pass is « stopped ». Plus: **budget reached at 75 min → that
seed is « not readable », no retry**.

## Reading rule (that of pre-registration 7, unchanged)

- Per pass: ok/91, by section, truncated, skipped, failed calls, wall, completion tokens.
- M = mean of the two passes, T = mean of their `tools` scores. A pass with one failed call or
  five skipped items or more is « not readable »; with one pass unreadable, M and T are those of
  the other pass and it is said.
  - M ≥ 84.2 and T ≥ 13 → « clears po-2025's re-opening bar on the common ruler, at the level of
    MiniCPM5 and Mellum »;
  - M ≥ 84.2 and T < 13 → « clears on text, not on tools »;
  - 80 ≤ M < 84.2 → « below both references on the same ruler »;
  - M < 80 → « far below both references on the same ruler ».
- Pair readings, descriptive and with no threshold: `bench_headroom.py --mode pair`, Alpie seed 42
  against each MiniCPM5 and Mellum pass of `minicpm5_eval_po2026/passes_20261206/`;
  `--mode self` over the two Alpie passes.
- Token cost, descriptive: completion tokens per passed item, against the same quotient of the
  references — the measure pass 7 already suggests is where Alpie Seed differs most.
- The partial passes of pass 7 (`passes_20261229/`) never enter M or T.
- A measure not obtained is « not measured » and never counts as passing. The result goes to
  `NOTES.md`, to `jsboige/vllm` #583 and to the seat's dashboard. **This pass decides no adoption.**

## Not measured here

Thinking off (the trial service's default), more than one call in flight, the 131 K context,
the vision tower, behaviour over hours, token efficiency on real `nb_coder` grains, any other
candidate.

## Amendment A1: seed 43 runs on the versioned bench v3c; the verdict rule does not change

Registered at 2026-12-29T06:09Z, before the seed 43 launch and before any scored record of the
replay was read. At that time this lane had received one thing only about the seed 42 pass: the
completion signal of its runner. Its output file was not opened.

**What changed in the repository.** The owner of the bench versioned it on `main` (PR #1047,
merged `bb687b9048`, commit `a2f76ba2f5`), under `myia_vllm/scripts/testing/bench/`:

| file | sha256 | checked by this lane, 29 Dec 06:05–06:08Z |
| :-- | --- | --- |
| `mech_bench_v3b_20261203.py` | `5f165ea4f5f06df3e04d6403aac8a4d80c8bd86684047448791e4132de5bdc1c` | byte-identical to the bench pinned by pre-registration 7: same fingerprint, on disk and in the committed blob |
| `mech_bench_v3c_20261203.py` | `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` | `git diff --no-index -U0` against v3b: one hunk, line 1323 only |

Line 1323 is the per-item print: `rec['seconds']` becomes `rec.get('seconds')`. The folder's
`*.py -text` attribute keeps both files byte-exact on disk. The bench reads nothing else from its
folder: standard-library imports only, and `BENCH_API_KEY_ENV` is unset by the runner, so the
`.env` path built from `__file__` is never opened.

**What seed 43 runs.** The instrument is v3c from that folder, through a new wrapper,
`scripts/bench91_wrap_v3c.py`: the code of the pinned `bench91_wrap.py` with another file name and
another fingerprint to check. The runner `bench91_alpie.ps1` is not modified; its two paths are
given at launch.

| file | sha256 of the committed bytes (LF) |
| :-- | --- |
| `mech_bench_v3c_20261203.py` | `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` |
| `scripts/bench91_wrap_v3c.py` | `2b47a01638ea5acffa1d43ff910451af00d9fd4e6d89fda60269c89fb56d494c` |
| `scripts/bench91_alpie.ps1` (unchanged) | `8426c155b55bd8017b5cd1726542a3d5246f34ad8153be77be2dc86ff96c3aea` |

This clone has `core.autocrlf=true`: a checkout writes CRLF into the `.ps1` and the `.py`, so the
bytes on disk of the runner and of the first wrapper hash otherwise (06:08Z). The pins above are
those of the committed bytes; normalised to LF, the files on disk give the same values. The seed 42
launch (05:25:18Z) ran on files never re-checked-out since they were written: the reflog shows the
branch checked out from 03:50:12Z to 05:26:58Z without a switch, so they had their pinned bytes.
The bench file itself is byte-exact in both cases.

Launch line, from a checkout that holds the bench folder and the wrapper (this branch, merged with
`main` `bb687b9048` in `4f72a9207e`):

```powershell
bench91_alpie.ps1 -Seeds @(43) -BudgetMinutes 75 -OutDir D:\Dev\vllm\.tmp\alpie91b-s43 `
    -BenchDir D:\Dev\vllm\myia_vllm\scripts\testing\bench `
    -Wrap D:\Dev\vllm\myia_vllm\_iteration_log\alpie_seed_eval_po2026\scripts\bench91_wrap_v3c.py
```

Unchanged: `--profile sense_fleet`, `--max-tokens 8192`, `--niah-max-tokens 4096`, `--workers 4`,
the second loopback instance (port 5031, one slot, 32768 tokens, alias `alpie-seed-q4`), the GGUF
and `llama-server.exe` pins of pre-registration 7, the smoke before the pass (it goes through the
same wrapper, so it runs v3c too), the host guard, the limits, the stop conditions, the windows and
the dated end.

**What the fix changes in what can be read: nothing in a verdict.** With v3b, a pass stops on its
first record `skipped_budget`: the print of that record raises, the items after it in the section
are not written, there is no summary line. With v3c the pass writes that record, goes on with the
following items and ends with its summary line. So that the two passes keep one rule, this
amendment writes out what v3b did in fact:

- A pass with **one record `skipped_budget` or more** is « not readable » (budget reached), no
  retry. That is the verdict a v3b pass gets when it stops on that record: the only skipped
  records v3b writes without stopping are those of a whole section, eleven items at the least.
- A pass with one failed call or five skipped items or more is « not readable ». This is the rule
  of 7b, unchanged; « skipped » is the bench's own count, the records `skipped_budget`.
- A truncated item (a record `ok: null` with another detail) is read as in pre-registration 7:
  reported in the `truncated` count, neither a pass nor a fail. It counts in `total`, so it
  lowers the quotient like a failed item. It does not make a pass « not readable ».
- The seed 42 pass keeps the reading of 7b as registered. If it stopped on a `skipped_budget`
  record it is « not readable », no retry.
- M and T, the bars, the pair readings and the token readings are those of pre-registration 7.

The fix cannot raise a score: it only lets a pass that reaches its budget leave a complete file
instead of a cut one.

## Amendment A2: the c206 window did not open — seed 43 shifts to the cycle of the 09:25Z tir

Written at 2026-12-29T09:30Z, before any launch of seed 43 and before any record of it exists.

**What happened.** The c206 window (tir of 29/12 07:25Z) did not open: the lane's turn for that tir
executed nothing, because the model provider returned an empty response (the seat had been switched
to a substitute model). No command ran: no seed was launched, and no surveillance either. The
lane's first gesture after it is a `git fetch` at 09:26Z, on the tir of 09:25Z. This is the case the
registration names: « a window that does not open (incident on the seat …) shifts its seed to the
next cycle and says so on the dashboard ». Seed 43 is therefore launched in the cycle of the 09:25Z
tir.

**A disagreement in the dated end, read here before the launch.** The registration says: « if by
the c208 tir (29/12 09:25Z) a seed has not been played, pass 7 stops there ». Its two labels
disagree by one cycle: by the cron (`17 */2 * * *`, local time) the tirs of 29/12 are 05:25Z (c205),
07:25Z (c206), 09:25Z (c207) and 11:25Z (c208). The hour in parentheses is this lane's mislabel.
The cycle label is the one kept: the last window is c207 and the pass ends at the c208 tir. Read
strictly by the hour (09:25Z), seed 43 would be « not played in time » and pass 7 would stop « not
readable ». A reader who takes that reading should read the seed 43 result as « played after the
dated end » and keep M and T from seed 42 alone, as 7b says for one unreadable pass. Both readings
go to #583 with the result.

**Nothing else changes**: the instrument (v3c through `scripts/bench91_wrap_v3c.py`; read on disk at
09:28Z: bench `21c1a2ad…` byte-exact, wrapper and runner equal to their pins once normalised to
LF), the budget (75 min), the limits, the stop conditions and the reading rule are those of 7b and
A1. Preconditions read at 09:28:20Z: port 5031 free, trial service `:5027` up (pid 8432), GPU
7 085 / 9 089 MiB, RAM free 18,12 GiB, commit charge 73 %.
