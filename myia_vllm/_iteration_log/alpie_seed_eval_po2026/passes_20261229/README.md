# Pass 7 (29/12) — the two Alpie Seed passes on the frozen 91-item bench are PARTIAL; replay 7b (budget 75 min) is COMPLETE and readable

Pre-registration 7 (PR #1043) played both seeds on 29/12 04:02:14Z → 04:56:30Z against a second
loopback instance (`:5031`, pid 45096, `n_slots = 1, n_ctx_slot = 32768, kv_unified = 'false'`,
same shape as the MiniCPM5 llama.cpp passes of 06/12). **Neither seed completed**, so under the
pre-registered rule **Pass 7 is « not readable »**: M and T were not computed and no verdict
category applies. These two files are published as context only, never as a score.

## Why the passes stopped

The pre-registration set `--budget-minutes 25` per pass. Alpie Seed under the reference profile
(`sense_fleet`, thinking on) writes long reasoning: on the `code` section, **3 511 completion
tokens per item on average** (seed 42; 3 295 at seed 43) for prompts of ~329 tokens — 375 404
reasoning characters for 30 items. At the steady 72–80 tok/s of this card (log of 115 requests:
median 80.9 tok/s over total time, min 72.3; no slowdown with length), the `code` section alone
takes ≈ 23–24 min (derived from the two wall times), so the budget ran out inside `tools` (seed
42, after 7 items) and inside `fr` (seed 43, after 10 items).

The frozen bench then **crashes on the first budget-skipped item** — `mech_bench_v3b_20261203.py`
line 1323 prints `rec['seconds']`, which the `skipped_budget` record does not carry
(`KeyError: 'seconds'`, exit 1, no summary line, the remaining sections are never played). The
reference passes of 06/12 never saw it: they used the bench default budget (75 min) and finished
in 4–9 min. Reported to the bench's owner on `jsboige/vllm` #583.

## What the 37 / 55 played items do say (descriptive, no threshold)

| file | seed | played | ok | code | tools | fr | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | --- | --- |
| `alpie-s42.jsonl` | 42 | 37 | 33 | 28/30 (c19 truncated at 8 192) | 5/7 (t05 truncated, t07 skipped) | — | 25.3 min (budget) | 115 106 |
| `alpie-s43.jsonl` | 43 | 55 | 51 | 29/30 (c22 failed) | 13/15 (t05, t12 failed) | 9/9 (f10 skipped) | 28.6 min | 126 691 |

`c22` fails on both seeds with the same wrong assertion (`is_valid_date("2024-4-01")` accepted).
On the sections actually played, the partials sit at the level of the references of 06/12
(code 28–30/30, tools 11–14/15). Pair readings over the 37 items common to seed 42
(`bench_headroom.py --mode pair`, no threshold):

- Alpie s42 × MiniCPM5 llama.cpp s42: union 35/37, intersection 33; MiniCPM5 alone gets `c22`,
  `t07`; both miss `c19` (truncated), `t05` (truncated);
- Alpie s42 × MiniCPM5 vLLM s42: union 35/37, intersection 32; Alpie alone gets `c27`;
- Alpie s42 × Mellum s42: union 36/37, intersection 33; Mellum alone gets `c19`, `c22`, `t07`;
- self s42 × s43 (37 common items): union 35/37; s43 alone completes `c19` and `t07`; both fail
  `c22`, `t05`.

Caveat: in these lists a truncated or budget-skipped item counts as "not passed"; only `c22`
and `t05`/`t12` are real failures.

## Next step

`PREREGISTRATION-7b.md` in the parent folder: same arm, same pins, budget 75 min per seed (the
bench default), one seed per cycle. Exported with `bench_pass_export.py` (verdicts only, no model
text; the full passes stay in the lane's scratch, `.tmp/alpie91/`).

## Replay 7b (budget 75 min) — seed 42: COMPLETE, readable

Played 29/12 05:25Z → 06:06Z on the second loopback instance (`:5031`, one slot, 32 768 tokens),
under `PREREGISTRATION-7b.md`.

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `alpie-7b-s42.jsonl` | 42 | 82/91 | 28/30 | 9/15 | 14/15 | 20/20 | 11/11 | 3 (`c19`, `f07`, `t05`) | 0 | 40.9 min | 179 589 |

- Not passed (9): `c19`, `f07` and `t05` truncated at 8 192 tokens; `c22` failed on the same
  wrong assertion as in pass 7; `t09`, `t10`, `t11`, `t12`, `t15` (tools) failed.
- Token cost: 2 190 completion tokens per passed item against 540–855 for the eight 06/12
  reference passes (mean 712), ×3.1.
- Pair readings against the eight reference passes and the full reading: `../NOTES.md`, section
  « Replay 7b, seed 42 ». Against the four MiniCPM5 passes: union 89/91, intersection 78–79;
  against the four Mellum passes: union 88–89/91, intersection 75–78.
- Seed 43 (c206 window) runs on the versioned bench v3c (amendment A1 in
  `PREREGISTRATION-7b.md`); its export will be `alpie-7b-s43.jsonl`.

## Replay 7b — seed 43: COMPLETE, readable — verdict of replay 7b

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `alpie-7b-s43.jsonl` | 43 | 87/91 | 29/30 | 13/15 | 14/15 | 20/20 | 11/11 | 0 | 0 | 41.4 min | 173 081 |

Played 29/12 09:29Z → 10:11Z (cycle of the 09:25Z tir; the c206 window did not open) on the
versioned bench v3c (`:5031`, pid 39180), under `PREREGISTRATION-7b.md` with amendments A1 and A2.
Not passed (4): `c22`, `f15`, `t05`, `t12`.

**Verdict, under the registered rule** (cycle reading of the dated end, kept by A2): both passes
readable, M = (82 + 87)/2 = 84.5/91, T = (9 + 13)/2 = 11.0/15 → M ≥ 84.2 and T < 13 →
**« clears on text, not on tools »**. Under the strict-hour reading of A2, seed 43 is played
after the dated end and seed 42 alone gives M = 82/91, T = 9/15 → « below both references on the
same ruler ». Both readings are on #583. This pass decides no adoption. Full reading: `../NOTES.md`,
section « Replay 7b, seed 43 ».

## Replay 7c — seeds 44 and 45 in one launch (played 2026-12-30, 16:39Z → 18:01Z): COMPLETE, 84/91 and 85/91

Under `PREREGISTRATION-7c.md` (commit `02d314fb13`), same arm and pins as replay 7b.

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `alpie-7c-s44.jsonl` | 44 | **84** | 26/30 | 12/15 | 15/15 | 20/20 | 11/11 | 3 | 0 | 39.2 min | 172 365 |
| `alpie-7c-s45.jsonl` | 45 | **85** | 27/30 | 12/15 | 15/15 | 20/20 | 11/11 | 1 | 0 | 41.8 min | 183 418 |

**At four seeds: M = 84.5/91, T = 11.5/15 → « clears on text, not on tools »**; the first
reading (two seeds) stays: M = 84.5/91, T = 11.0/15 → « clears on text, not on tools ». This
pass decides no adoption. Files and full reading: `../passes_20261230/README.md`,
`../NOTES.md` section « Replay 7c, seeds 44 and 45 ».
