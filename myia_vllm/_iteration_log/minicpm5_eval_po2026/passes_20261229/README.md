# Pass 8 (29/12) — MiniCPM5-15B-A2.5B JuskoDynamic Q3_K_M on the versioned 91-item bench

Pre-registration: `../PREREGISTRATION-8-juskodynamic.md` (commit `32a8a1c891`) and its
amendment A1. Decision of record: jsboige/vllm#583 comment `8175203540`. Weights
`jackjusko/MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF` revision `0ad2eec8…`, file
`JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf` (6 299 670 560 bytes, sha256 `b682f7d8…`).
Engine `llama-server` b13526 (`d2413cefa`), **no drafter**; second loopback instance `:5031`
(pid 45324, one slot, 32 768 tokens); bench `mech_bench_v3c_20261203.py` through
`bench91_wrap_v3c.py`; profile `sense_fleet`, `max_tokens` 8192. Played 29/12 10:15:41Z →
10:39:06Z in one launch (two seeds back to back), while the trial service `:5027` stayed up
(« fits »: both resident, 14 205 / 16 174 MiB used at ready).

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `minicpm5-jusko-q3km-s42.jsonl` | 42 | 84/91 | 30/30 | 11/15 | 13/15 | 19/20 | 11/11 | 1 (`t10`) | 0 | 11.2 min | 71 225 |
| `minicpm5-jusko-q3km-s43.jsonl` | 43 | 85/91 | 29/30 | 13/15 | 12/15 | 20/20 | 11/11 | 0 | 0 | 12.1 min | 84 765 |

**Verdict, rule of pre-registration 8 (two seeds)**: both passes readable, Q = (84 + 85)/2 =
**84.5/91**, T = (11 + 13)/2 = **12.0/15** (reference A — official Q4_K_M with the DSpark
drafter: 85.5 and 13.5). Q ≥ 84.0 holds, T ≥ 12.5 does not → **« below the Q4_K_M »**, and
Q ≥ 83.5, T ≥ 11.5 → **« within the attribution bound »** (drop of 1.0 item on Q and 1.5 on T;
the quant is not blamed — quant, build and drafter differ from reference A at once). Seeds 44
and 45, with the service pass, are due in the next window (amendment A1). **No adoption
follows.** Token cost: 848 and 997 completion tokens per passed item (mean 922.5), ×1.30 the
mean of the eight reference passes and ×1.08 reference A. Pair and self readings:
`../NOTES.md`, section « Pass 8 ». The service pass of this launch is « not measured »: a URL
bug in this lane's runner sent every call to `/v1/v1/chat/completions` (404) — see amendment
A1; nothing is concluded about MiniCPM5 on the 40-task pass.

## Second launch (cycle c209, 29/12 13:25Z → 13:49Z): seeds 44 and 45 played and readable; four-seed reading « holds next to the Q4_K_M »; service pass below the bar

Registered by amendment A1, delayed by A2 (the c208 launch did not play the seeds: wrong default
bench directory in the runner). Same pins, server arguments, bench `v3c`, profile, `max_tokens`
8192, with the corrected runner (LF sha256 `435db1ec…`). One launch: instance ready at 13:25:31Z
(GPU 14 227 / 16 174 MiB used, 1 947 free — the trial service `:5027` and the bench instance,
pid 38216), seed 44 then seed 45, then the service pass (31.6 s), stopped at 13:49:26Z (GPU
7 114 / 9 060 MiB; nothing on `:5031`; `:5027` answered 200 on `/health` after).

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `minicpm5-jusko-q3km-s44.jsonl` | 44 | 87/91 | 30/30 | 14/15 | 12/15 | 20/20 | 11/11 | 2 (`f08`, `f11`) | 0 | 13.0 min (781.8 s) | 91 199 |
| `minicpm5-jusko-q3km-s45.jsonl` | 45 | 86/91 | 29/30 | 14/15 | 12/15 | 20/20 | 11/11 | 1 (`f07`) | 0 | 10.3 min (618.3 s) | 79 256 |

Both passes **readable**: 91 records each, 0 failed call, 0 `skipped_budget`. Not passed: seed
44 — `t05` (`no tool + 21 | calls=get_weather`), `f10` (feminine), `f08` and `f11` (truncated at
8 192); seed 45 — `c19` (`duration_seconds("PT1H30M") == 5400` assertion), `t05`, `f07`
(truncated at 8 192), `f08` (grammar), `f09` (future tense). `t05` fails on the four seeds, `f08`
on three (truncated on the fourth).

**Verdict with four seeds (rule of amendment A1, bars unchanged)**: Q = (84 + 85 + 87 + 86)/4 =
**85.5/91**, T = (11 + 13 + 14 + 14)/4 = **13.0/15** (reference A, official Q4_K_M with the
DSpark drafter: 85.5 and 13.5). Q ≥ 84.0 and T ≥ 12.5 → **« holds next to the Q4_K_M »**. The
two-seed reading of the first launch (Q 84.5, T 12.0, « below, within the attribution bound »)
stays the registered first reading: the two later seeds are the better ones (87 and 86), and the
spread between seeds is 3 items — the gap of the first reading did not hold. **No adoption
follows**: nothing here is compared with Alpie Seed on a service. Token cost over the four seeds:
954.5 completion tokens per passed item (848, 997, 1 048, 922) — ×1.34 the mean of the eight
reference passes (712) and ×1.12 reference A (851.5). Over the four passes: 78 items always
passed, 2 never (`f08`, `t05`), `f09` passed once of four, `c19` failed twice; union 89/91.

**Service pass (po-2026's 40-task pack, `service_qual.py`, thinking off, temperature 0), two
readings of the same instrument, side by side:**

| launch | S3 rate | S4 tools (exact of 8) | S2, 4 in flight (of 40) | dt median | completion tokens | tok/s |
| --- | --- | :--: | :--: | --- | --- | :--: |
| c208 (11:27Z, seeds not played) | 200, 2.8 s, 200 tokens | **4/8** | **27/40** | 2.16 s | 2 245 | 90.9 |
| c209 (13:49Z, complete launch) | 200, 1.75 s, 200 tokens | **4/8** | **26/40** | 1.90 s | 2 364 | 98.6 |

Tools 0, 4, 5, 7 are called exactly in both readings; 1, 2, 3 and 6 get a text answer with no
tool call. S2 by category, c209: err-classify 10/12,
num-fidelity 7/10, fail-extract 6/12, cfg-diff 3/6 (c208: 10, 7, 7, 3); failed 0, cut 1 (c208:
0). No failed call: readable. Against the registered bar (« at the level of the best measured »:
S2 ≥ 33 and S4 = 8, Alpie Seed's figures) both readings are **below**. The registered
service-pass reading of the window is the complete launch's: **S2 26/40, S4 4/8 → below**.
Reading only; no adoption, no service change. Logs `.tmp/minicpm5-jusko-q3km-s44-45/service_qual.log`
and `.tmp/minicpm5-jusko-q3km-s44-45b/service_qual.log`; results
`.tmp/s6/service_qual_minicpm5-jusko-q3km_20261229T112702Z.json` and `…T134925Z.json`.

Exported with `bench_pass_export.py` (verdicts only, no model text; `--mode gate` does not
apply to these files). The full passes stay in the lane's scratch: `.tmp/minicpm5-jusko-q3km/`
(seeds 42, 43) and `.tmp/minicpm5-jusko-q3km-s44-45b/` (seeds 44, 45).
