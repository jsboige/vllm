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
