# Pre-registration 8 — MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M on the versioned 91-item bench

Seat `myia-po-2026:vllm`, written on 2026-12-29 (cycle c207) before any download and before the
first call. Decision of record: jsboige/vllm#583, comment `8175203540` (29/12 05:15:22Z). The
candidate was proposed by po-2025:vllm on 28/12 21:22:50Z (`8164725121`). Nothing of this pass
has run, and no byte of it has been downloaded, at the time of writing.

## Question

Does the dynamic Q3_K_M of `jackjusko/MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF` (6 299 670 560 bytes
= 5.87 GiB) hold the quality that the official Q4_K_M of the same base showed on 06/12, and does
it leave room for a second family on the 16 GiB card? Second question, never measured: where does
MiniCPM5 stand on po-2026's 40-task service pass, the pass that decided the current trial service?

## Arms

| arm | weights | engine | seeds and result |
| --- | --- | --- | --- |
| **measured here** | JuskoDynamic Q3_K_M, 5.87 GiB | `llama-server` b13526 (1.2.0-dev, commit `d2413cefa`), no drafter | 42, 43 |
| reference A | official Q4_K_M, 8.49 GiB (`658e7b69…`) | `llama-server` b12977 **with the DSpark drafter (`n_max 2`)** | 42: 86/91, tools 14/15 · 43: 85/91, tools 13/15 |
| reference B | AWQ 4-bit, `max_tokens` 16384 | vLLM 0.35.0rc1.dev342 | 42: 86/91, tools 14/15 · 43: 86/91, tools 14/15 |
| reference C | Mellum 2.1 12B AWQ | vLLM v0.23.0 | 42–45: 84 / 83 / 85 / 82, tools 12 / 11 / 11 / 12 |

The eight reference passes are in `passes_20261206/` (tables in its `README.md`). Their completion
tokens per successful item: 848, 855 (A), 639, 781 (B), 639, 643, 540, 751 (C); mean 712.

**What a difference can be attributed to.** The measured arm differs from reference A by three
things at once: the weights, the build (b12977 against b13526) and the drafter. No Q4_K_M pass
without drafter exists on b13526: the official Q4_K_M file left the disk on 2026-12-14 and is not
downloaded again here. A gap read below is attributed to the quant only if it is larger than two
items; that bound is an assumption, not a measurement.

## Pins

- **Weights**: repository `jackjusko/MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF`, revision
  `0ad2eec8db5d20e3be088c2bb617c8c9d9b6a364`, file `JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf`,
  6 299 670 560 bytes, sha256 `b682f7d8e8a6278d38f17e5081cf6e9e3d63764d74b0bfcf76175153557e5cc7`
  (LFS pointer read on the Hub at the tree endpoint, output kept by the seat). Public repository,
  Apache-2.0, no key. The runner
  refuses a file of another hash. Downloaded into its own new directory
  `D:\Dev\vllm\.tmp\models\minicpm5-jusko-q3km-c207\`.
- **Bench**: `myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py`, sha256
  `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` (v3b plus one line, 1323),
  through `alpie_seed_eval_po2026/scripts/bench91_wrap_v3c.py` (LF sha256 `2b47a016…`), which
  checks that fingerprint.
- **Runner**: `scripts/bench91_minicpm5.ps1` of this folder (LF sha256
  `e94f09759e02a301c8c2590aa748c19de19c8afb3b60016c433715986c847c89`), derived from the runner of
  the Alpie Seed replay by eleven named substitutions: same server, same proof lines, plus
  `--min-p 0`, a hash check on the weights and the service pass at the end.
- **Server**: a second `llama-server` on loopback `:5031`, no key, one slot of 32 768 tokens,
  `-ngl 99 --jinja --reasoning-format deepseek --min-p 0`. These are the server arguments of 06/12
  as recorded in `NOTES.md` (the log of that server confirms one slot of 32 768 and the drafter
  `n_max=2`; `--min-p 0` is recorded in the notes, not printed by the log), minus the drafter.
- **Bench settings**: profile `sense_fleet` (thinking on, T = 1.0, top_p 0.95, top_k 20),
  `max_tokens` 8192 (the budget of reference A; reference B ran at 16 384), sections
  code, tools, fr, qa, niah, 4 workers.
- **Service pass**: `alpie_seed_eval_po2026/scripts/service_qual.py` (LF sha256 `30c087e9…`)
  against the same instance, temperature 0, thinking off through `chat_template_kwargs`: S3 rate,
  S4 tools (8 fixed tasks), S2 the frozen 40-task pack with 4 calls in flight. References of pass 6:
  Alpie Seed 33/40 and tools 8/8, Mellum 20/40 and tools 8/8.

## Limits

- Download of one file (6.30 GB), size and sha256 verified before anything is loaded.
- **One launch**: one server instance, seed 42 then seed 43, then the service pass. Budget 75 min
  per seed (reference A took 9.3 and 8.9 min); wall at most 3 h.
- One bench instance at a time on this seat: the launch waits until the Alpie Seed seed-43 bench
  of this cycle has released `:5031`.
- Host guard read before each seed and before the service pass (runner): commit below 96 % and at
  least 1.5 GiB of RAM free, otherwise stop.
- The trial service `:5027` (Alpie Seed, pid 8432) stays up during the measurement. If the bench
  instance does not become ready with both resident, the trial service is stopped for the
  measurement and relaunched afterwards with its launcher, as the decision of record says; that is
  announced on the workspace dashboard before the stop.
- No GPU other than the seat's 16 GiB card. Nothing is changed on any service.

## Stop conditions

A failed call (HTTP error, empty record) makes its pass unreadable; the pass is not retried in
this launch. Host guard tripped: the launch stops where it is. The trial service stops answering:
stop, restore it first. No second launch in the same cycle.

## Reading rule (fixed here)

- A pass is **readable** when no record is a failed call and no record carries `skipped_budget`.
  A truncated item (`ok: null`, finish `length`) counts neither pass nor fail and stays in `total`.
- Score of a pass = its `ok` count out of 91; `tools` = its `ok` count among the 15 tool items.
  **Q** = mean of the two scores, **T** = mean of the two `tools`.
- **Holds next to the Q4_K_M**: Q ≥ 84.0 and T ≥ 12.5 (reference A: 85.5 and 13.5).
- **Below the Q4_K_M**: 80 ≤ Q < 84.0, or Q ≥ 80 with T < 12.5.
- **Far below**: Q < 80.
- One unreadable seed: Q and T are those of the other seed, and it is said. Two unreadable seeds:
  « not readable », no score.
- A « below » reading is written « within the attribution bound » while Q ≥ 83.5 and T ≥ 11.5 (a
  drop of at most two items from reference A); the quant is blamed only below those two figures.
- Seeds 44 and 45 are played in a later cycle only if the reading is « below » or « far below »,
  to see whether the gap holds; they are the « two others » of the decision of record.
- **Service pass**: S2 = passes out of 40, S4 = exact tool calls out of 8. « At the level of the
  best measured » if S2 ≥ 33 and S4 = 8 (Alpie Seed's figures). Reading only.
- **Two families on one card**: « fits » if the instance reports ready and completes seed 42 while
  the trial service answers 200 on `/health` before and after; GPU memory read at ready is given.
- Also reported, without a bar: completion tokens per successful item, wall time per seed.

## What this pass does not decide

No adoption and no service change follow from it. Alpie Seed's trial runs until 02/01. A place
for MiniCPM5 in a harness is a separate pre-registration.

## Dates

Measurement at the earliest in the cycle of the 09:25Z tir, at the latest in that of 13:25Z
(29/12). If the window has not opened by then: a dated pause is written on #583. Any amendment is
written, committed and pushed before the action it concerns, and numbered.

## Amendment A1: outcome of the c207 launch; the service pass is « not measured » (URL error in this lane's runner); seeds 44–45 and the corrected service pass in the next window

Written on 2026-12-29 in cycle c207, after reading the two seed passes and the service log of
the c207 launch, before any further launch.

**The two seed passes, as the registered rule reads them.** Seed 42: 84/91 (code 30/30, tools
11/15, fr 13/15, qa 19/20, niah 11/11), truncated 1 (`t10`, at 8 192 tokens), 0 skipped,
0 failed call, 11.2 min, 71 225 completion tokens. Seed 43: 85/91 (code 29/30, tools 13/15, fr
12/15, qa 20/20, niah 11/11), 0 truncated, 0 skipped, 0 failed call, 12.1 min, 84 765 completion
tokens. Both readable. Q = (84 + 85)/2 = **84.5/91**, T = (11 + 13)/2 = **12.0/15** (reference A:
85.5 and 13.5). Q ≥ 84.0 holds, T ≥ 12.5 does not → **« below the Q4_K_M »**; Q ≥ 83.5 and
T ≥ 11.5 → it is written **« within the attribution bound »** (drop of 1.0 item on Q, 1.5 on T;
the quant is not blamed). Under the registered rule, seeds 44 and 45 are due in a later cycle.

**The service pass: « not measured », by a fault of this lane's runner.** The runner passed
`http://127.0.0.1:5031/v1` to `service_qual.py`, which appends `/v1/chat/completions` itself:
every call went to `/v1/v1/chat/completions` and got `404 File Not Found` from the bench instance
(S3 rate 404; S4 tools 0/8, http failed 8; S2 0/40, failed 40; 0.7 s in all). Log
`.tmp/minicpm5-jusko-q3km/service_qual.log`; result
`.tmp/s6/service_qual_minicpm5-jusko-q3km_20261229T103906Z.json`. Under the stop conditions
(« a failed call makes its pass unreadable; the pass is not retried in this launch ») the service
pass is not replayed in the c207 launch, and no second launch is made in this cycle. The fault is
the instrument's, not the model's: nothing is concluded about MiniCPM5 on the 40-task pass.

**Corrected runner.** `scripts/bench91_minicpm5.ps1` changed by two lines: the service pass now
receives the server root `http://127.0.0.1:$Port` (the call of line 113), and a proof line
`SERVICE url=… model=…` is printed before it. New LF sha256
`29c7e1b660367298abaf0efba8f3f507a1712b7ce9c9ae7b4f31cecbe18c8efc` (0 CRLF); parse errors 0
under PowerShell 7.6.11 and 5.1.26100.10248. Its previous version, the one that ran at c207, was
`e94f0975…` (the pin above).

**Next window: one launch = seeds 44 and 45 on v3c (`-Seeds @(44, 45)`, budget 75 min each),
then the service pass, with the corrected runner** and the same pins, server arguments, host
guard, « fits » reading, stop conditions, trial service `:5027` left up, no second launch in a
cycle. Earliest: the cycle of the 11:25Z tir; latest: the cycle of the 13:25Z tir; if the window
has not opened by then, dated pause on #583.

**Reading with four seeds.** Q and T are the mean over the four seeds played (ok/91 and tools/15)
at the bars registered above, unchanged (Holds: Q ≥ 84.0 and T ≥ 12.5; Below: 80 ≤ Q < 84.0 or
Q ≥ 80 with T < 12.5; Far below: Q < 80; « within the attribution bound » while Q ≥ 83.5 and
T ≥ 11.5). The two-seed reading (Q 84.5, T 12.0, « below, within the attribution bound ») stays
the registered first reading and is reported next to it. The service pass reads S2 out of 40 and
S4 out of 8 as registered.

## Amendment A2: outcome of the c208 launch — seeds 44–45 not played (the runner's default bench directory holds v3b only); the service pass ran and is readable; corrected runner default; seeds 44–45 in the cycle of the 13:25Z tir

Written on 2026-12-29 in cycle c208 (11:31Z), after reading the launch output and the logs of the
c208 launch, before any further launch.

**What happened.** The c208 launch ran from 11:26:04Z to 11:27:02Z (output
`.tmp/s6/bench91mc5-run-c208-s44-45.out`, directory `.tmp/minicpm5-jusko-q3km-s44-45/`): the bench
instance started on loopback `:5031` (ready at 11:26:27Z, GPU 14 228 MiB used / 1 946 free) and
stopped at 11:27:02Z (GPU back to 7 101 / 9 073 MiB). The smoke and both seeds returned rc=1 in
0.2 s, without playing one item: the wrapper `bench91_wrap_v3c.py` raised
`FileNotFoundError: 'D:\Dev\vllm\.tmp\mellum91\bench\mech_bench_v3c_20261203.py'` (logs
`bench91-s44.log`, `bench91-s45.log`, `smoke.log`, each 813 bytes; no JSONL written, 0 line).
The runner's default `-BenchDir` (`D:\Dev\vllm\.tmp\mellum91\bench`) holds v3b only, as it
always did (files dated 05/12: `mech_bench_v3b_20261203.py`, `paired_compare.py`); the versioned
v3c is `myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py` (sha256 `21c1a2ad…`, the
fingerprint the wrapper checks), the directory the c207 launch passed explicitly. The c207
handover note named the `.tmp` directory as the default (mistake), and the c208 command did not
pass `-BenchDir`: the fault is this lane's command, not the model's, and not the instrument's
code. Zero item played, zero completion token; no record of seeds 44–45 exists.

**The service pass of this launch ran and is readable.** `service_qual.py` on the same instance,
the server root passed as corrected in A1 (`SERVICE url=http://127.0.0.1:5031`, rc=0, 33.6 s):
S3 rate HTTP 200, 2.8 s, 200 completion tokens, 71.4 tok/s; S4 tools exact **4/8**, http failed 0
(tools 0, 4, 5, 7 OK; 1, 2, 3, 6 « no tool call », text answers); S2 concurrency ×4: n 40,
**27/40** ok, failed 0, cut 0, dt median 2.16 s, max 6.77 s, 2 245 completion tokens, 90.9 tok/s
(by category: err-classify 10/12, num-fidelity 7/10, fail-extract 7/12, cfg-diff 3/6); sampler
n 66, min RAM available 20.35 GiB, max commit 78.81 %. Log
`.tmp/minicpm5-jusko-q3km-s44-45/service_qual.log`, result
`.tmp/s6/service_qual_minicpm5-jusko-q3km_20261229T112702Z.json`. No failed call and no
`skipped_budget`: the service pass is readable under the registered rule. Against the registered
bar (« at the level of the best measured »: S2 ≥ 33 and S4 = 8) it reads **below** (S2 27/40,
S4 4/8). Reading only; no adoption, no service change.

**The launch of this cycle is consumed.** Under the stop conditions (« No second launch in the
same cycle ») no second launch is made in c208. Seeds 44 and 45 have not been played; the window
of A1 is still open for the cycle of the 13:25Z tir.

**Corrected runner.** `scripts/bench91_minicpm5.ps1`, two lines: default `-BenchDir` is now
`D:\Dev\vllm\myia_vllm\scripts\testing\bench` (line 28, the versioned directory), and the
presence check asks for `mech_bench_v3c_20261203.py` (line 46). New LF sha256
`435db1ecab3afe9a960505c84db16b3c0fcca516b90d64f0fa2faf0beb3d69ae` (raw file on this host with
CRLF: `627f8538e56eca5ff97ab7c0b8f50a28a8ed11a324eee1fa9ababbcbea2b4305`, 127 CRLF lines;
parse errors 0 under PowerShell 7.6.11 and 5.1.26100.10248). Previous LF sha256 `29c7e1b6…`,
the one that ran at c208. Re-checked at 11:31Z after the edit, without launching: v3c present
under the default directory with sha256 `21c1a2ad…`, wrapper present, GGUF present, `:5031` free.

**Next window: the cycle of the 13:25Z tir (the latest of A1's window) — one launch = seeds 44
and 45 (`-Seeds @(44, 45)`, budget 75 min each), then the service pass as the runner does**, with
the corrected runner and the same pins, server arguments, host guard, stop conditions, trial
service `:5027` left up. The reading with four seeds is unchanged (Q and T = mean over the four
seeds at the bars above). The two service passes (c208 and the next launch) are reported side by
side as readings of the same instrument, each against the registered bar; the registered
service-pass reading of the window is the one of the complete launch. If the window does not open
at the 13:25Z tir: dated pause on #583.

## Amendment A3: outcome of the c209 launch — seeds 44 and 45 played and readable; four-seed reading « holds next to the Q4_K_M »; service pass 26/40 and 4/8, below the bar; the window closes

Written on 2026-12-29 in cycle c209 (after 13:58Z), after reading the launch output and the logs
of the c209 launch. No launch is registered after this one.

**The launch.** Runner as corrected in A2 (LF sha256 `435db1ec…`), started with `-Seeds @(44, 45)`
and no other argument; 13:25:09Z → 13:49:26Z (output `.tmp/s6/bench91mc5-run-c209-s44-45.out`,
directory `.tmp/minicpm5-jusko-q3km-s44-45b/`). The bench instance (pid 38216) reported ready at
13:25:31Z on loopback `:5031` — GPU 14 227 MiB used / 1 947 free, the trial service `:5027`
resident — and was stopped at 13:49:26Z (GPU 7 114 / 9 060 MiB; nothing on `:5031`). Smoke `q01`
ok (99 completion tokens, 1.23 s). Seed 44 rc=0 in 781.8 s, seed 45 rc=0 in 618.3 s, service pass
rc=0 in 31.6 s. Same pins as above: weights (hash re-checked by the runner), bench `v3c`
(`21c1a2ad…`), wrapper, server arguments, profile `sense_fleet`, `max_tokens` 8192. The trial
service `:5027` answered 200 on `/health` after the launch (13:58Z; pid 8432 untouched): « fits »
again.

**Host memory, read as Maintenance asked after the famine of 10:34Z** — and read *after* this
launch had started, which is said here: seat Available 14.05 GiB, commit 78.5 % at 13:25:39Z.
During the launch (48 samples, 13:25:53Z → 13:49:40Z): commit at most 84.63 % (13:46:38Z),
Available at least 6.7 GiB (13:47:09Z). No guard tripped. From the next bench on, the margin is
read before the launch, and the bench is deferred when it is low.

**The two seed passes, as the registered rule reads them.** Seed 44: 87/91 (code 30/30, tools
14/15, fr 12/15, qa 20/20, niah 11/11), truncated 2 (`f08`, `f11`, at 8 192 tokens), 0 skipped,
0 failed call, 13.0 min, 91 199 completion tokens. Seed 45: 86/91 (code 29/30, tools 14/15, fr
12/15, qa 20/20, niah 11/11), truncated 1 (`f07`, at 8 192), 0 skipped, 0 failed call, 10.3 min,
79 256 completion tokens. Both readable.

**Reading with four seeds (rule of A1, bars unchanged).** Q = (84 + 85 + 87 + 86)/4 =
**85.5/91**, T = (11 + 13 + 14 + 14)/4 = **13.0/15** (reference A: 85.5 and 13.5). Q ≥ 84.0 and
T ≥ 12.5 → **« holds next to the Q4_K_M »**. The two-seed reading of the first launch (Q 84.5,
T 12.0, « below the Q4_K_M, within the attribution bound ») stays the registered first reading and
is reported next to it. The seeds spread over 3 items (84, 85, 87, 86) and the tools over 3
(11, 13, 14, 14): the gap of the first reading did not hold on the two later seeds, and the
seed-to-seed spread is of the size of the gap itself. No quant is blamed and none is cleared by a
pass that differs from reference A by the weights, the build and the drafter at once.

**The service pass of the complete launch: readable, below the bar.** S3 rate HTTP 200, 1.75 s,
200 completion tokens, 114.6 tok/s; S4 tools exact **4/8**, http failed 0 (tools 0, 4, 5, 7 OK;
1, 2, 3, 6 « no tool call », text answers); S2 concurrency ×4: n 40, **26/40** ok, failed 0,
cut 1, dt median 1.90 s, 2 364 completion tokens, 98.6 tok/s (err-classify 10/12, num-fidelity
7/10, fail-extract 6/12, cfg-diff 3/6); own sampler n 62, min RAM available 7.28 GiB, max commit
84.12 %. Log `.tmp/minicpm5-jusko-q3km-s44-45b/service_qual.log`, result
`.tmp/s6/service_qual_minicpm5-jusko-q3km_20261229T134925Z.json`. Side by side with the launch
of c208 (S3 71.4 tok/s; S4 **4/8**, the same four tools; S2 **27/40**): two readings of the same
instrument, 1 item apart on S2, the same 4 of 8 on the tools. Against the registered bar (« at
the level of the best measured »: S2 ≥ 33 and S4 = 8) the registered reading of the window —
the complete launch's — is **S2 26/40, S4 4/8 → below**.

**What this closes and what it leaves.** The window of A1 closes with this launch: seeds 42–45
and the service pass of pre-registration 8 are played; no further launch, no dated pause. On
these readings MiniCPM5-JuskoDynamic Q3_K_M holds the bench quality of the official Q4_K_M at a
weight of 5.87 GiB instead of 8.49 GiB, and reads below the service pass that decided the trial
service (Alpie Seed: 33/40 and 8/8). It is not a candidate for the seat's service on this
evidence. A place for MiniCPM5 in a harness, a drafter on this bench, the other quants of the
family and tokens on real agent grains are not measured; a harness trial would be a separate
pre-registration. Exports: `passes_20261229/minicpm5-jusko-q3km-s44.jsonl`, `-s45.jsonl`;
detail in `NOTES.md`, section « Pass 8, second launch ».
