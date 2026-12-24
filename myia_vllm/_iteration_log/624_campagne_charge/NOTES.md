# Campaign #624 — `extract` under load on real material (seat po-2028, 2026-12-06)

Fills the gap left by jsboige/vllm#624: no throughput figure for `extract` under
concurrency on real material (the synthetic bench had its knee at N=48; the
pilot of issue #663 measured the sequential case at 1.81 items/s, one call in
flight).

**Status: pass 1 measured, then the campaign stopped itself** on its stage-c cap
after 575 s (10 min of load). Passes 2–3 and the 30-min soak did **not** happen.
Not relaunched: the stop reason is item-driven, not a transient, and a re-run
needs a stage-c budget agreed with ai-01:vllm (owner of Swift, stage c).

## Setup

| item | value |
|---|---|
| façade | `http://127.0.0.1:5029`, PID 80872, code `acc0e6b1e8`, chain a = voltron-1-mini (:5028) → b = frognano-4b (hub) → c = swift-1.5-27b (ai-01) |
| corpus | **372** unique headers, digest of 06/12 14:42:23Z (`D:/vllm-data/bench/seat-po2028/veille/digest.jsonl`) |
| contract | `extract` (`numero` integer, `genre` enum, `titre` free text), byte-identical to the #663 pilot |
| probe header | `X-Voltron-Probe: 1` — `/v1/usage` re-read before/after each wave: **unchanged** (`tasks_total` 6319, `po-2028:vllm:veille` 578) |
| driver | `campagne_624.py`, sha256 `1efe9725…`, archived **byte-identical** at `myia_vllm/scripts/testing/campagne_624.py` |
| bench module | `bench_voltron_contracts.py`, sha256 `8592864a…` (loaded from the repo copy) |
| plan | 3 passes spaced 60 min × N = 1/6/16/32/48/64, soak 30 min at N=16, buckets 300 s, stage-c cap 16, fail-cap 5 % |
| departure | 15:18:11Z (announced on workspace-vllm before the first call) |

## Pass 1 — the six waves (measured)

| N | tasks | wall | ok/s | p50 s | p95 s | fail | stages | prefix-hit | run-peak | kv-peak |
|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|
| 1 | 372 | 240.1 s | **1.55** | 0.487 | 1.046 | 0.0 % | a369 b2 c1 | 0.124 | 1 | 0.6 % |
| 6 | 372 | 57.5 s | **6.47** | 0.744 | 1.629 | 0.0 % | a368 b3 c1 | 0.103 | 6 | 2.8 % |
| 16 | 372 | 30.3 s | **12.26** | 1.043 | 2.393 | 0.0 % | a365 b6 c1 | 0.108 | 16 | 6.4 % |
| 32 | 372 | 21.5 s | **17.34** | 1.450 | 3.241 | 0.0 % | a366 b5 c1 | 0.109 | 32 | 12.9 % |
| 48 | 372 | 18.5 s | **20.06** | 1.878 | 4.116 | 0.0 % | a368 b4 | 0.104 | 48 (+3 waiting) | 19.4 % |
| 64 | 372 | 25.2 s | **14.77** | 2.115 | 4.504 | 0.0 % | a367 b4 c1 | 0.109 | 64 | 25.5 % |

Readings:

* **2 232 calls, 0.0 % failure.** The gate held on every call; throughput keeps
  rising to a maximum at **N=48 (20.06 ok/s)** and falls at N=64.
* p50 grows with N (0.487 → 2.115 s): concurrency buys aggregate throughput at
  the cost of per-call latency — the curve is capacity, not a latency win.
* the N=64 drop is **not explained by this run**: its wave lasted 25 s only
  (372 items / 64 workers = 5.8 per worker, tail-dominated), KV peaked at 25.5 %
  of the cache and memory was never the binding constraint (wait-peak 3 at N=48,
  0 at N=64). One 25 s wave cannot tell a genuine saturation from a ramp effect.
* prefix-hit stays 0.103–0.124 in every wave (cold, each wave is a full corpus
  sweep) — these are burst figures, not steady-state.

## Soak — 180 s at N=16 (one partial bucket)

| metric | value |
|---|---|
| calls | **2 620 in 180 s = 14.56 ok/s** (the report prints 8.73: 2 620/300 s, see D1) |
| p50 / p95 | **0.803 s / 1.783 s** |
| failure | 0.0 % |
| stages | a 2596 / b 11 / c 13, mean turns 1.18 |
| host | façade RSS 38.1 → 38.5 MB; GPU 7 173 MiB max / 69.8 % mean; run-peak 16, wait-peak 1, kv-peak 5.7 % |

The soak started at 15:24:46Z and ended at 15:27:46Z on the cap, after
~7 corpus passes. At N=16 the engine is ~14.6 gates/s with sub-second p50 and no
failure: the wave figure (12.26) was ramp-limited, the steady figure is higher.

## Why it stopped — verbatim

```
ARRET PROPRE : plafond etage c depasse : 17 > 16 appels
ARRET PROPRE : plafond etage c depasse : 18 > 16 appels
```

18 stage-c calls for a cap of 16 (5 in the waves, 13 in the soak; the 18th was
already in flight when the 17th tripped the stop). Elapsed 575 s. **The cap
premise was wrong**: the smoke run (16 items) and the #663 pilot (240 items) had
both seen 0 stage-c calls, so 16 looked generous for 2 h. The real rate is
**18 / 4 852 = 0.37 % of calls**, and one corpus item reaches c on *every*
sequential pass.

## Diagnostic — where the escalations come from (372 calls, 228 s, N=1)

A bounded re-run of the same corpus, one call at a time, every call recorded
(`work/diag_624_items.py`, `X-Voltron-Probe: 1`, `/v1/usage` unchanged, 1
stage-c call for a cap of 3):

| (stage, turns) | n |
|---|---:|
| a, 1 | 319 |
| a, 2 | 50 |
| b, 4 | 2 |
| c, 5 | **1** |

* the single stage-c call is **i=162, `PR #71980 : [Bugfix][Kernel][Qwen4Exp]
  Compute QSA Triton row and slot offsets in int64`**, 11.60 s, detail
  `second lecteur frognano-4b échoué: valeurs hors spec (type/enum/pattern):
  {"numero": {"type": "integer"}}` — the call failed its gate twice at stage a
  (field not recorded: only the final response was kept), frognano-4b returned a
  non-integer `numero` at stage b, and Swift's answer is right:
  `{"numero": 71980, "genre": "PR", "titre": …}`;
* the two stage-b calls succeed there: i=23 `PR #71840` (2.85 s), i=305
  `Issue #72123` (3.15 s);
* the distribution is the campaign's N=1 wave: a369/b2/c1, mean turns 1.16 —
  the diagnostic tallies exactly 432 turns over 372 items (319 + 100 + 8 + 5),
  identical to the campaign's `mean_turns 1.16`. The campaign's single c-call is
  therefore i=162 (**SUPPOSED**, near-certain: the campaign did not record
  per-item identity);
* the 50 two-turn items are long technical titles (`[ROCm]`, `[Perf]`,
  `[Bugfix]`, `[RFC]`): the stage-a gate rejects the first answer, the retry
  passes.

Under concurrency the c-count per pass varies: **0** in the N=48 wave, 1 in each
other wave, **13 in ~7 soak passes (1.85/pass)**. So frognano-4b's stage-b
failure has a sampling-dependent component; only at N=1 is it one stable item.

## What this establishes, and what it does not

Established (measured):

* real-material throughput curve **1.55 → 20.06 ok/s** (N=1 → N=48), 0 % gate
  failure, 2 232 calls;
* steady **14.56 ok/s at N=16**, p50 0.803 s, p95 1.783 s, 0 % failure over
  180 s;
* probe traffic leaves the adoption counter untouched (per-wave `/v1/usage`);
* the stage-c escalation is **item-driven** (0.37 % of calls), not load-driven
  in its cause — load only changes how often the same failure is sampled.

Not established:

* **correctness.** `ok` is the gate's verdict (shape + spec), not truth. #663
  measured 42.5 % exact `titre` on this same corpus: the gate is necessary for
  free text, not sufficient.
* a 2 h window: ~10 min of load ran; the pass-2/pass-3 recovery and the whole
  30-min soak are unmeasured, and inter-pass variance is unknown (one pass).
* the N=48 knee on a warm engine over hours; the soak at N=16 says nothing
  about N≥32 held for 30 min.
* the N=64 drop mechanism (ramp vs saturation), see above.

## Independent witness — the 5-min guard

`guard_5029.log` runs a real `extract` generation every 5 min: 0.75 s (15:19Z),
**1.90 s** (15:24Z, inside the peak waves), 0.59 s (15:29Z). No `GEN LENT`
(10 s budget). A single generation slowed ~2.5× under peak concurrency and
recovered at once — consistent with p50 1.878 s at N=48.

## Instrument defects — recorded, **not** fixed here

The archived driver is byte-identical to the one that produced these numbers, so
the record maps 1:1 to the instrument. The defects below are fixed with the
re-run PR, not in this one (a test must not pin a behaviour we want to change).

| # | defect | measured effect |
|---|---|---|
| D1 | `run_soak` bucket span: `min(time.time(), deadline) - b*bucket_s` mixes an absolute epoch with a relative offset, so `span` is always 300 s | the partial soak bucket prints 8.73 ok/s where 2 620/180 s = **14.56** |
| D2 | a stopped soak returns before attaching `_soak_rows`/`soak_total` | no `.soak.jsonl`, no per-call rows: finer per-minute buckets cannot be recomputed |
| D3 | a missing `--env-file` raises `FileNotFoundError` instead of the friendly exit (the env var path is checked first) | none in this run (key came from the environment) |
| D4 | the docstring lists `N = 6 / 16 / …` while the default includes N=1 | documentation only |
| D5 | `pass_runs[].started_utc` is evaluated when the run dict is built, i.e. **after** the wave | the per-wave times in the report are END times (N=1 ended 15:22:12Z, not started) |

## Next

A re-run needs a stage-c budget agreed with ai-01:vllm (opened as `[ASK]` on
workspace-vllm): (a) ~130–180 calls over 2 h ≈ 1/min; (b) a per-request stage
bound so probe traffic never reaches Swift; (c) no soak. Option (b) is the real
lever — the soak recycles the full corpus every ~40 s at 16 workers, so any
single c-item costs ~7 calls per 3 min.

## Files

* driver: `myia_vllm/scripts/testing/campagne_624.py` (sha256 `1efe9725…`)
* tests: `myia_vllm/scripts/testing/test_voltron_624_campagne.py` (24, no GPU,
  no engine; CI job `voltron-harness-tests`)
* campaign report: `D:\vllm-data\bench\seat-po2028\work\campagne_624_20261206T151810Z.{json,log}`
* diagnostic: `D:\vllm-data\bench\seat-po2028\work\diag_624_n1_20261206T1545Z.{json,log}`

---

# Re-run of 2026-12-07 — window 03:17Z → 05:25Z, under ai-01's stage-c budget

Budget (ai-01, 06/12 16:16Z, answer (a)): ≤ 180 stage-c calls on the window, ≤ 2 in flight
at Swift, prompt ≤ 32 K tokens, stop on `swift_capacity_gate.py` = `red`.

| item | value |
|---|---|
| driver | v2, PR #737, sha256 `0d74786e…`, D1–D6 fixed, 44 tests |
| corpus | **432** unique headers (digest of 07/12 02:44:21Z: the 372 of 06/12 + 60) |
| stage a | voltron-1.1-mini on `127.0.0.1:5028`, seat po-2028 |
| stage b / c | frognano-4b (hub) / swift-1.5-27b (ai-01) — reached **only** in A' and C |
| adoption counter | `/v1/usage` of prod re-read before/after: **unchanged** (6 424 / 6 385) |

## Two façades, because the façade has no per-request stage bound

A load at N=16…64 on the prod façade cannot promise "≤ 2 in flight at Swift": the
escalation a → b → c is decided per call inside `run_task`. So:

* **a-only** — a second instance of the *same code* as prod on `127.0.0.1:5031`, started
  by a seat-side wrapper (`work\campagne_facade_a_only.py`, not committed) that blanks
  the hub key, the hub URL and the second reader, and gives it its own jobs/usage
  directory. **0 call to frognano-4b, 0 to Swift**, by construction.
* **prod full chain** (`:5029`), sequential only, each step launched only if the gate is
  not `red`: A' (N=1, cap 12) and C (soak N=2, cap 60).

**Stage-c calls in the window: 0 (A' 0, C 0) for ≤ 180; never more than 2 in flight.**

## Stage a only — the wave passes (432 items per wave, ok/s)

| N | pass 1 (04:22–04:25Z) | pass 2 (04:42–04:43Z) | pass 3 (04:55–04:56Z) | spread |
|---:|---:|---:|---:|---:|
| 1 | **1.66** (259.0 s) — first run, 03:53Z | — | — | — |
| 6 | **5.76** (74.2 s) | — | — | — |
| 16 | **10.71** (39.8 s) | **13.29** (32.0 s) | **13.77** (31.2 s) | 22.2 % |
| 32 | **16.75** (25.5 s) | **16.47** (26.1 s) | **18.66** (22.8 s) | 11.7 % |
| 48 | **19.67** (21.7 s) | **20.27** (21.0 s) | **22.09** (19.2 s) | 11.0 % |
| 64 | **23.78** (18.0 s) | **22.80** (18.7 s) | **24.92** (17.2 s) | 8.5 % |

p50 / p95 (s), pass 1 → pass 3: N=16 1.248/2.815 → 0.991/2.213; N=32 1.562/3.580 →
1.410/3.174; N=48 2.003/4.469 → 1.774/3.908; N=64 2.142/4.767 → 2.026/4.440.
Failure 0.5–1.6 % per wave. KV peak 19.1–19.8 % at N=48, 25.2–25.8 % at N=64. The
engine's queue is touched from N=48 up (waiting peak 14 at N=48, 16 at N=64 in pass 3).

## Stage a only — the soaks (steady state)

| soak | N | load | calls | ok/s | p50 s | p95 s | fail | buckets of 300 s | GPU mem / util | KV peak |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|
| 1 | 16 | 1 020 s | 18 192 | **17.68** | 0.755 | 1.672 | 0.9 % | 17.42 / 16.03 / 19.10 / 18.88 (120 s) | 7 214 MiB / 65–77 % | 6.2 % |
| 2 | 48 | 360 s | 11 346 | **31.38** | 1.319 | 2.927 | 0.4 % | 31.49 / 30.83 (60 s) | 7 218 MiB / 55–59 % | 16.6 % |
| 3 | 64 | 300 s | 9 600 | **31.60** | 1.715 | 3.924 | 1.2 % | 31.60 | 7 221 MiB / 50 % | 22.6 % |

Façade RSS 32.0 → 35.1 MB across the three soaks. All three complete, none suspended.

**45 186 stage-a calls in the window** (13 waves × 432 + 39 138 soak calls + the 432 of
the first run), 0.9–1.2 % gate failure in the soaks.

## What this establishes, and what it does not

Established (measured):

* **the knee of stage a is N=48.** Sustained throughput goes 17.68 → 31.38 → 31.60 ok/s
  at N=16 / 48 / 64: N=64 adds +0.7 % for +30 % on p50 (1.319 → 1.715 s).
* GPU utilisation **falls** with N while memory stays flat at ~7.2 GiB: 65–77 % at N=16,
  55–59 % at N=48, 50 % at N=64. Past N=48 the engine is not GPU-bound.
* wave figures are ramp figures: the N=16 wave reads 10.71–13.77 ok/s where the soak
  holds 17.68 with a lower p50 (0.755 s).
* **the N=64 drop of 06/12 (14.77) is not reproduced**: 22.80–24.92 ok/s in three waves.
  One 25 s wave was not a measurement of N=64.
* pass-to-pass spread shrinks as N grows: 22.2 % at N=16 (pass 1 ran first), 8.5 % at
  N=64. Three passes 12 min apart, not "at different hours" as the issue asks.
* against 06/12 (372 items, full chain): same curve, slightly higher p50 on 07/12 at
  every N up to 48 (0.487 → 0.511 s at N=1, 1.878 → 2.003 s at N=48).

Not established:

* **what bounds stage a past N=48.** Measured: flat throughput, half-idle GPU, a queue
  that appears from N=48. The cause (CPU-side scheduling, the engine's running cap,
  decode step cost at large batch) is **not measured** — no profile was taken.
* **correctness**: `ok` is still the gate's verdict, not truth (#663: 42.5 % exact
  `titre` on this corpus).
* the 0.4–1.6 % stage-a failures are the items the gate refuses twice; on the full
  chain they are rescued upstream (06/12: 0.0 % failure). They are not losses for a
  caller, they are the escalation budget.
* the other contracts: this is `extract` only. `classify`, `numbers`, `diff`, the chat
  façade and the 50/50 mix are **still unmeasured under load**.

## Full chain on prod — A' and C (gated)

Gate during the a-only run (informational there, 35 readings): `yellow` 4, **`red` 30**,
`green` 1 — Swift was saturated by its own fleet for most of the window (waiting 1–4,
KV 80–96 %). The a-only run sends it nothing.

* **A' (04:56:19Z, gate `yellow` at departure)**: N=1, full chain, cap 12. **57 calls in
  ~29 s: 56 a, 1 b, 0 c**, then the gate read `red` and stayed there: load suspended,
  clean stop at 121 s (`gate red depuis plus de 120 s`), 375 items skipped.
* **C (04:58:53Z, gate `yellow` at departure)**: soak N=2, full chain, cap 60. **114 calls
  in 30 s of load: 113 a, 1 b, 0 c — 3.76 ok/s, p50 0.474 s, p95 1.034 s, 0.0 % failure**,
  then the gate read `red` again: suspension, clean stop at 121 s (05:01:25Z), soak
  incomplete. The time on hold is excluded from the load time (D1), which is why the two
  later buckets read 0 ok/s without being failures.

**0 call reached Swift in the window, for a budget of 180.** The budget was not what
limited the full chain tonight: the gate was. Of 171 full-chain calls, 169 resolved at
stage a and 2 at stage b.

## Instrument notes of this window

* **D6, found by the run and fixed in PR #737.** The first launch (03:53:21Z) stopped
  itself after its N=1 wave on `compteur d'adoption bouge : ['first']`: the façade
  rewrites `first` on every write of its usage file, probe calls included (`first`
  03:53:20 → 03:57:41 → 03:58:19 with `tasks_total` at 0). Invisible on prod, where
  `first` dates from 11/19. The stop rule now reads the counting keys only. That N=1
  wave had completed before the read that stopped the run: it is the N=1 line above.
* the second run started at 04:21:58Z for a 03:56Z target: 18 min of window went to D6
  and to the seat's tool latency (4–15 min per call). The soaks were cut accordingly
  (17 / 6 / 5 min for 25 / 12 / 8 planned).
* the same latency ruled out piloting A' and C call by call: a detached script
  (`work\chaine_624_after.ps1`, not committed) waited for the a-only driver, stopped the
  campaign instance after checking its command line, and launched each step only if the
  gate was not `red` and the hour allowed it.
* cosmetic: an em dash the driver prints comes out as `ÔÇö` in a redirected `.log`
  (console code page). The JSON report is clean UTF-8.
* measured once, worth knowing: the campaign instance refused `voltron-harness` as an
  engine model. That id is the one the prod façade *serves*; the engine's aliases are
  `voltron-1.1-mini` and `voltron-1-mini`.

## Files (07/12)

* plan and its amendments: `D:\vllm-data\bench\seat-po2028\work\plan_624_20261207.md`
* a-only: `work\campagne_624_20261207T0353ZB.{json,log}` (the N=1 wave) and
  `work\campagne_624_20261207T0413ZB2.{json,log}` (everything else)
* full chain: `work\campagne_624_20261207T0500ZA.{json,log}` (A') and
  `work\campagne_624_20261207T0505ZC.{json,log}` (C)
* chain log: `work\chaine_624_after.log`

## Next

* the issue's exit criterion — a table per contract, two passes at different hours,
  spreads recorded — is met for `extract` on stage a **up to this**: three passes 12 min
  apart, not at different hours, and one contract of five. `classify`, `numbers`, `diff`,
  the chat façade and the 50/50 mix are unmeasured under load. The a-only façade makes
  them measurable without any stage-c budget.
* the full chain was only sampled (171 calls): the gate was `red` at 30 of 35 readings.
  A sustained full-chain figure needs a quiet Swift, or a per-request stage bound in the
  façade — still the real lever.
* what bounds stage a past N=48 (flat throughput, half-idle GPU) needs a profile, not
  more load.

# Campaign of 2026-12-24 — the other contracts (00:06Z → 00:41Z, stage a only)

Fills the contracts left unmeasured by the two `extract` campaigns. **21 635 tasks,
all at stage a, 0 call to the hub.**

| item | value |
|---|---|
| façade | second instance of the served code on `127.0.0.1:5031` (`hub_key:false`, own usage and jobs directories), sha256 of the served server `2c236180a1f0…` |
| engine | `voltron-1.1-mini` on `127.0.0.1:5028`, `--max-num-seqs 64`, fp8 KV, 32 K context, no KV offload tier |
| payloads | `bench_voltron_contracts.py` with 0–3 neutral filler lines (**synthetic**, not real material) |
| plan | per contract and N: one wave of `max(24, 3N)` tasks, then one 45 s soak; the soak is what is tabulated |
| adoption counter | unchanged (`X-Voltron-Probe: 1` honoured in every window) |
| host | GPU 7 551 MiB max of 8 192 (+~290 MiB over idle), 71.6 °C max, 124.8 W max, 64 % mean utilisation |
| prod `:5029` during the load | guard green every 5 min; its one-shot latency rose from ~0.8 s to 6.5 s at the worst point |

## Sustained throughput (ok/s, soak windows)

| contract | N=1 | N=8 | N=16 | N=32 | N=48 | N=64 | N=96 | tasks/min at 1 / 8 / 16 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| classify | 3.78 | 15.03 | 18.44 | 25.22 | 27.52 | 29.58 | 28.14 | 227 / 902 / 1 106 |
| numbers | 1.31 | 4.93 | 7.20 | 8.63 | 10.12 | 11.63 | 10.54 | 79 / 296 / 432 |
| chat façade | 1.93 | 7.70 | 10.67 | 13.10 | 19.67 | 18.81 | 21.06 | 116 / 462 / 640 |
| mix 50/50 (classify + numbers) | 1.97 | 6.92 | 8.92 | 10.80 | 14.25 | 12.96 | 12.39 | 118 / 415 / 535 |

## p50 / p95 (s) of the same soaks, and gate failures

| contract | N=1 | N=16 | N=48 | N=96 | gate failures over the soaks |
|---|---|---|---|---|---|
| classify | 0.21 / 0.43 | 0.65 / 1.36 | 1.30 / 2.67 | 2.63 / 5.06 | 3.8–4.5 %, **same at N=1 as at N=96** |
| numbers | 0.70 / 1.12 | 1.77 / 4.70 | 3.39 / 9.84 | 6.62 / 17.34 | 0 % at N≤8, 4.7–9.4 % at N≥16 |
| chat façade | 0.53 / 0.66 | 1.51 / 2.01 | 2.42 / 3.31 | 4.60 / 5.58 | 0.0 % |
| mix 50/50 | 0.60 / 1.04 | 1.55 / 4.04 | 3.24 / 8.24 | 6.54 / 13.34 | 1.1–4.6 % |

`diff` (soak, N=8 / 16 / 48): **0.15 / 0.29 / 0.60 ok/s**, p50 20.4 / 19.7 / 27.4 s,
p95 31.7 / 33.6 / 48.9 s, **gate failures 54.5 / 59.2 / 50.9 %**. One task in two
is lost: `diff` is not servable at stage a.

## Readings

* **The engine's running cap is the ceiling past N=64.** At N=96 the peaks are
  64 running and 32–39 waiting on classify, numbers, façade and mix: the extra
  concurrency only queues. That is one bound of stage a; it does not explain the
  plateau already visible between N=48 and N=64.
* Knee reported by the driver (first N after which the soak gains less than 10 %):
  classify 32, numbers 64, façade 48, mix 48. It is **a single pass**, and the
  classify "32" rests on a 9 % step from N=32 to N=48 against a 10 % threshold: read
  all four as "flat past ~32–64", not as precise figures. The issue asks for N=6;
  these runs used N=8.
* KV peak stays at 30–32 % (numbers N=96, diff N=48): memory never bound.
* **classify failures are content, not load**, and have two causes. Of the 413
  class refusals counted on classify and mix, **250 are a service name returned as
  the class** (`facturation`) and **163 are the right class written with an accent**
  (`réclamation` for `reclamation`). The second is a defect of the harness's
  comparison, not of the classification: fixed by jsboige/vllm#960 (merged 24/12
  04:38Z). The figures of this first pass were measured before it.
* `numbers` failures follow the generator's index, not the load (the 08/12 control
  at a shifted index found 13 % at N=1): larger N means more tasks, so higher
  indices. No load effect is claimed.

## Against 08/12 (other day, other hour)

Soak ok/s at N=1 / 8 / 16 / 48, stage a only, same generator:

| contract | 08/12 15:07Z | 24/12 00:06Z | change | comparable? |
|---|---|---|---|---|
| classify | 1.75 / 5.96 / 8.51 / 17.89 | 3.78 / 15.03 / 18.44 / 27.52 | +54 to +152 % | **no** — the proof step changed (`5b19d5d446`, line pointer instead of copy) |
| numbers | 1.32 / 6.03 / 7.62 / 11.81 | 1.31 / 4.93 / 7.20 / 10.12 | −1 to −18 % | yes |
| chat façade | 2.00 / 9.09 / 11.55 / 19.97 | 1.93 / 7.70 / 10.67 / 19.67 | −1 to −15 % | yes |
| diff (8 / 16 / 48) | 0.13 / 0.64 / 0.97 | 0.15 / 0.29 / 0.60 | +15 to −55 % | yes, on small samples (22–110 tasks) |
| mix 50/50 | 1.59 / 5.76 / 7.52 / 13.19 | 1.97 / 6.92 / 8.92 / 14.25 | +8 to +24 % | **no** — contains classify |

The spreads of `numbers`, façade and `diff` between the two dates are not explained
by these runs (same engine, same generator; the host's other load was not recorded).

## The issue's envelope: 50 % classify + 50 % extract (00:43Z → 00:46Z)

| N | 16 | 32 | 48 | 64 | 96 |
|---|---:|---:|---:|---:|---:|
| soak ok/s | 9.27 | 9.80 | 15.74 | **20.99** | 13.73 |
| wave ok/s | 9.02 | 12.77 | 12.91 | 23.37 | 20.60 |
| soak p50 / p95 (s) | 1.38 / 3.63 | 2.37 / 7.76 | 2.58 / 5.54 | 2.81 / 5.59 | 5.77 / 11.16 |
| soak gate failures | 2.5 % | 1.5 % | 1.6 % | 1.9 % | 1.6 % |

The best window is N=64, and N=96 loses a third of it while doubling p50. The curve
is not monotonic below 64 (N=16 and 32 nearly equal, then +60 %): single 45 s soaks,
not explained. The driver names a knee at 16; this table does not support one.

## Chat façade against `/v1/task` on the same 20 prompts (N=1, `extract`)

| path | gate ok | items exact | fields exact | p50 | p95 |
|---|---:|---:|---:|---:|---:|
| `/v1/task` | 20/20 | **10/20** | 78/90 | 0.75 s | 1.16 s |
| `/v1/chat/completions` | 20/20 | **10/20** | 78/90 | 0.54 s | 0.69 s |

`exact` is checked against the generator's ground truth, not the gate.

* The two paths returned the **same wrong values on the same items**: the façade
  is faster, not less accurate.
* **The gate passed 10 wrong items out of 20.** All ten are the time window: for
  `Fenetre 7h -> 9h` the model returns `7h`. One of them (i=2) also shifts `lignes`
  and `erreurs`. The ten ticket items are fully right.
* For a caller: `ok=true` on `extract` does not mean a range was kept whole. Ask for
  the two bounds as two fields, or verify.

## Limits of this campaign

* synthetic payloads; 45 s soaks; `classify` and the mixes got their second pass
  six hours later (next section), `numbers`, façade and `diff` have 08/12 and 24/12
  at N=1/8/16/48;
* stage a only: stages b and c are not measured here;
* files: `D:\vllm-data\bench\seat-po2028\work\campagne_624_20261224_{main,diff,mixce,qualite}.json`,
  `campagne_624_gpu_20261224.csv`, driver `campagne_624_v4.py` / `v5.py` (outside git).

## Second pass for `classify` and the two mixes (24/12, 06:04Z → 06:22Z)

Same engine, same generator, same façade recipe (`:5031`, `hub_key:false`), served
code at main `7da3831293` (includes jsboige/vllm#960), server sha256
`9fb5817d448b`. Every run restarts its payload index at 0, in both passes.
Adoption counter unchanged. GPU 7 633 MiB max, 71.2 °C, 125 W, 73 % mean
utilisation. The 5-min guard on prod `:5029` stayed green; its one-shot took
7.7 s at 06:09Z, 2.7 s at 06:14Z, 1.3 s at 06:19Z, 0.7 s after the load.

### Soak ok/s, pass 1 (00:06Z) → pass 2 (06:04Z)

| contract | N=1 | N=8 | N=16 | N=32 | N=48 | N=64 | N=96 |
|---|---|---|---|---|---|---|---|
| classify | 3.78 → 3.84 | 15.03 → 16.25 | 18.44 → 21.57 | 25.22 → 26.87 | 27.52 → 29.05 | 29.58 → 31.86 | 28.14 → 29.83 |
| mix classify + numbers | 1.97 → 2.04 | 6.92 → 7.14 | 8.92 → 10.16 | 10.80 → 13.83 | 14.25 → 18.18 | 12.96 → 21.70 | 12.39 → 20.69 |
| mix classify + extract | — | — | 9.27 → 15.09 | 9.80 → 20.96 | 15.74 → 27.33 | 20.99 → 29.35 | 13.73 → 28.69 |

Driver knees, pass 1 → pass 2: classify 32 → 32, c+numbers 48 → 64, c+extract
16 → 48. A knee read from one pass is not a property of the seat.

### Pass 2 latency and tasks per minute

| contract | N=1 p50 / p95 (s), tasks/min | N=8 | N=16 | N=48 | N=96 |
|---|---|---|---|---|---|
| classify | 0.25 / 0.38, 230 | 0.44 / 0.69, 975 | 0.67 / 0.98, 1 294 | 1.46 / 1.98, 1 743 | 2.81 / 3.75, 1 790 |
| mix c + numbers | 0.62 / 1.01, 122 | 0.95 / 2.55, 428 | 1.44 / 2.99, 610 | 2.00 / 6.68, 1 091 | 3.97 / 9.42, 1 241 |
| mix c + extract | — | — | 0.96 / 2.02, 905 | 1.49 / 3.21, 1 640 | 3.18 / 4.92, 1 721 |

### Gate failures over all runs of each pass, and what #960 changed

| contract | pass 1 | pass 2 | `réclamation` refused (top 4 causes per run) |
|---|---:|---:|---:|
| classify | 325 / 8 124 = 4.00 % | 200 / 8 445 = 2.37 % | 131 → **0** |
| mix c + extract | 77 / 4 182 = 1.84 % | 74 / 6 437 = 1.15 % | 27 → **0** |
| mix c + numbers | 125 / 4 330 = 2.89 % | 210 / 5 584 = 3.76 % | 32 → **0** |

The class refusals that remain are all `facturation` (a service name returned as
the class). c + numbers went **up** although the accent refusals are gone: what
grew are `numbers` refusals, which follow the payload index (see above), and the
faster pass reaches higher indices (**supposed**: per-task identity is not
recorded).

### The two passes do not agree, and the cause is not established

classify: +2 to +17 %. Mixes: up to +67 % (c + numbers) and +114 % (c + extract).

* Measured: during the c + numbers soaks at N≥16 the GPU was 58 % busy in pass 1
  and 74 % in pass 2, so in pass 1 the card was waiting on something else.
* Ruled out: #960 only rewrites class labels; this session ran nothing heavy
  during the pass-1 mixes (one 13 s test at 00:10:43Z, inside the classify phase).
* Not ruled out: other load on this laptop (host CPU was recorded in neither
  pass), and the pass-1 façade having served `numbers` and chat façade before the
  mixes.

**For planning, take the lower figure of each pair.**

### Where the issue's exit criterion stands

* **Two passes at different hours: done** — `classify` and both mixes (24/12
  00:06Z and 06:04Z), `numbers` / façade / `diff` (08/12 and 24/12, N=1/8/16/48),
  `extract` (06/12 and 07/12).
* **Not met:** "real payloads" (only `extract` was measured on real material),
  N=6 (N=8 was run), stages b and c under load for these contracts.

Files: `work\campagne_624_20261224b_{main,mixce}.json`,
`work\campagne_624_gpu_20261224b.csv`, `work\campagne_624_run_20261224b.log`.

## Real payloads, stage a only (24/12, 06:56Z and 07:23Z)

Driver `work\campagne_624_reel.py` (outside git). Façade on :5031 without a hub
key (stage a only, own jobs and usage directories), same engine as the service.
186 distinct payloads built per contract (`diff`: 131 changes from git history,
20 sibling pairs), none reused inside a run. **One pass only.**

* `classify`: GitHub tickets as the deployed upstream watch fetches and formats
  them (median 1 586 characters).
* `numbers`: 16-line windows of the seat's own logs (service guard, upstream
  watch), asking for the first and last values (median 1 458 characters).
* `diff`: real changes of our compose profiles taken from git history, flattened
  to one level, secrets redacted (median 14 291 characters).
* `diff_large`: pairs of sibling profiles (median 12 718 characters).

"Refused" = the mechanical gate still rejected after the stage-a retries. It is
not an accuracy figure: a gate can accept a wrong answer.

| contract | N | tasks | ok tasks/min | p50 / p95 (s) | refused |
|---|---:|---:|---:|---|---|
| classify | 1 | 30 | 151 | 0.28 / 0.57 | 16.7 % (5) |
| classify | 6 | 60 | 373 | 0.81 / 1.72 | 5.0 % (3) |
| classify | 16 | 96 | 415 | 1.93 / 2.88 | 5.2 % (5) |
| numbers | 1 | 30 | 61 | 0.77 / 2.25 | 6.7 % (2) |
| numbers | 6 | 60 | 270 | 0.78 / 2.63 | 5.0 % (3) |
| numbers | 16 | 96 | 423 | 1.49 / 5.07 | 3.1 % (3) |
| diff | 1 | 20 | 6.0 | 10.4 / 20.7 | 0 % |
| diff | 6 | 40 | 22.8 | 12.7 / 26.5 | 2.5 % (1) |
| diff | 16 | 64 | 34.2 | 15.8 / 30.5 | 17.2 % (11) |
| diff_large | 1 | 20 | 3.0 | 11.4 / 32.1 | 15.0 % (3) |

(`ok tasks/min` for `classify` and `numbers` N=1 waves rests on 30 tasks, a few
seconds of run: an order of magnitude, not a sustained rate.)

### What the refusals are

* `classify`, 13/186: evidence line not found word for word, or a class outside
  the taxonomy (`perf`, `perf[kernel]`, `security`). Model errors.
* `numbers`, 8/186: 6 model errors (wrong last ticket number ×5, one missed
  latency) and **2 false refusals by the gate** (`0.84` copied from `0.84s`,
  `0.58` from `0.58s`).
* `diff`, 12/124 on history changes. By number of changed keys: 1 key 2/61,
  2–3 keys 5/38, 4 or more 5/25.

### `diff` refusals: the cases, not the load

The N=16 window refused 11/64 against 0/20 at N=1, and the number of changed
keys does not explain it. Control (07:39Z–07:51Z): the same 64 cases replayed
one at a time through the same façade process refused **11/64 too**. So the
difference between windows comes from the cases.

The outcome of one case is not stable: 5 were refused in both runs, 6 only at
N=16, 6 only one at a time (temperature 0). One run of 64 cases; why the output
varies was not established. A refused `diff` task is worth one more try.

### Gate defect found on `numbers`

On `main`, the gate refused a correct value glued to a unit (`0.84` in `0.84s`,
`126` in `126car`) and **accepted an invented number carrying a unit**
(`9999ms`). Fixed in jsboige/vllm#969 (not merged, not deployed at the time of
writing). The `numbers` refusal figures above were measured before the fix.

The same PR fixes a second defect seen on the way: the `diff` prompt listed the
keys in `set` order, which changes from one process to the next, so the same
request got a different prompt after each restart.

### This corrects the earlier `diff` conclusion

The synthetic passes above found `diff` refused in 50–59 % of tasks and called
it not servable at stage a. On real changes of our own profiles the refusal rate
is about 10 % (12/124). The synthetic figure does not carry over to this use
(why was not examined). What stays true: `diff` is slow at stage a, p50 above
10 s.

A first `diff` run of this campaign was discarded: the driver's flattener turned
whole shell commands into key names. Its figures appear nowhere here.

### Not measured

Stages b and c on these payloads, a second pass at another hour, accuracy of the
accepted answers.

Files: `work\campagne_624_reel_20261224.json` (`classify`, `numbers`),
`work\campagne_624_reel_diff_20261224.json` (`diff`).
