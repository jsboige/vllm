# Alpie Seed 9B Q4_K_M on the seat real-task bench — outcome (c105, 2026-12-20)

Played on 2026-12-20 from 03:47Z to 04:31Z by lane `myia-po-2026:Embeddings` (po-2026), under
`PREREGISTRATION.md` of this folder (commit `d3e9a498485ca324e3559050c7aa1ad7b46a0101`, PR #910).
Nothing in the pre-registration was changed after the first call.

## Door and pins

- D: door: 20,667 % free at 01:57:28Z (c104), **20,948 %** at 03:51:22Z (c105, 390,27 GiB of 1863,0 GiB).
  No (b) answer from po-2026:Maintenance was read before the download. Note: the *title* of the 02:08Z ask
  carried « sans réponse = (b) »; its body and the `global` registry entry (02:29Z, Q-P2026-5) announced the
  default that was played — body and registry entry are the reference.
- `alpie_seed-text-q4_k_m.gguf`: 5 629 111 232 bytes, sha256
  `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` — both match the pins.
  Downloaded 03:58:14Z → 04:07:07Z (http 200, 10.58 MB/s, 532 s) to `D:/Dev/vllm/.tmp/models/alpie-seed/`.
- `llama-b13526-bin-win-cpu-x64.zip` extracted to `D:/Dev/vllm/.tmp/llamacpp-b13526/` (zip sha256 verified
  at c104 preparation).

## Stop-condition readings

- Before the launch (04:07:43Z): host CPU 68 % (< 90 %), RAM free 13,87 GiB, commit 76,3 %, Mellum queue
  0 running / 0 waiting.
- During (04:17:53Z): CPU 86 %, RAM free 6,91 GiB, Mellum queue 0/0, public embeddings health 200 at 99 ms.
  (04:27:08Z): CPU 69 %, RAM free 5,82 GiB, Mellum queue 0/0. Free RAM stayed above the 4 GiB floor; no stop
  condition was hit, Mellum was never touched.
- After the stop (04:31:01Z) the vigie is VERT (exit 0): embeddings public first 137 ms warm 106 ms, LAN
  first 793 ms warm 30 ms, Mellum 123 tokens in 0,96 s, qdrant `roo_tasks` yellow `indexed=27399457` still
  frozen since 01:47:32Z (in the nocturnal snapshot window; INFO DM sent at 04:00Z).
- D: after: 382,87 GiB free, 20,551 % (04:31:18Z).

## Arm A — Alpie Seed 9B Q4_K_M, CPU only

- `llama-server.exe -m …\alpie_seed-text-q4_k_m.gguf -ngl 0 -t 8 -c 8192 --jinja --host 127.0.0.1 --port 5031 -a alpie-seed-q4`
- Smoke (04:08:01→04:08:30Z): 1 task, 8 tokens, `--thinking off`, `--strip-thinking`: HTTP 200, 8 tokens,
  cut by the 8-token budget (expected), first call 28,2 s.
- Full run 04:08:38Z → 04:29:52Z: `real_task_bench.py --url http://127.0.0.1:5031 --model alpie-seed-q4
  --label po2026-c105-alpie-off --pack myia_vllm/scripts/testing/corpus/real_tasks_pack.json --thinking off
  --max-tokens 400 --strip-thinking` → `real_bench_po2026-c105-alpie-off_20261220T042952Z.json`.
- Result: **30/40 = 0.750**, truncated 0/40, **failed calls 2** (HTTP client timeout at 120,01 s, `TimeoutError`,
  tasks 35 and 37, both cfg-diff), elapsed 1274,4 s, dt median 16,0 s, dt max 120,01 s, completion tokens sum
  1749 (median 31).
- By family: err-classify 12/12, num-fidelity 7/10, fail-extract 9/12, cfg-diff 2/6.
- Server log: prompt eval ≈ 21–26 tok/s, decode ≈ 2,6–5,3 tok/s on 8 threads (40 % of 20 logical CPUs).

## Arm B — Mellum 12B, served reference (GPU, untouched)

- Via a loopback proxy adding the key in process (engine on 127.0.0.1:5027, proxy 5032):
  `--label po2026-c105-mellum-off`, same pack, `--thinking off --max-tokens 400 --strip-thinking`
  → `real_bench_po2026-c105-mellum-off_20261220T035924Z.json`.
- Result: **21/40 = 0.525**, truncated 0/40, failed calls 0, elapsed 19,2 s, dt median 0,46 s, dt max 1,71 s,
  completion tokens sum 2173 (median 42,5).
- By family: err-classify 6/12, num-fidelity 7/10, fail-extract 5/12, cfg-diff 3/6.

## Reading rule applied (fixed before the first call)

```
A alpie po2026-c105-alpie-off | model=alpie-seed-q4 | ok=30/40=0.7500 | truncated=0 | err=2 | elapsed_s=1274.4 | thinking=off max_tokens=400 strip=True
B mellum po2026-c105-mellum-off | model=mellum-12b | ok=21/40=0.5250 | truncated=0 | err=0 | elapsed_s=19.2 | thinking=off max_tokens=400 strip=True
family delta (A ok - B ok):
   cfg-diff      A 2/6 = 0.333  B 3/6 = 0.500  delta -1
   err-classify  A 12/12 = 1.000  B 6/12 = 0.500  delta +6
   fail-extract  A 9/12 = 0.750  B 5/12 = 0.417  delta +4
   num-fidelity  A 7/10 = 0.700  B 7/10 = 0.700  delta +0
L_A=30 L_B=21 delta(A-B)=+9
VERDICT: A (Alpie) NOT READABLE as it stands (err=2 truncated=0)
```

**Verdict: arm A is « not readable » as it stands, and the result is not ranked.** The raw count
(30/40 against 21/40, both-ok 19, A-only 11, B-only 2, both-fail 8) is reported as a descriptive fact only.

Cause of the two failed calls: the bench script's fixed HTTP client timeout (`chat(..., timeout=120)`,
`urllib.request.urlopen`) on the two slowest cfg-diff prompts under CPU-only inference; the neighbouring
cfg-diff tasks finished in 107,4 s (226 tokens) and 91,6 s (193 tokens). The timeout is a harness limit,
not a model answer. No call was retried: the pre-registration allows one pass per arm.

## Not measured

- MiniCPM5-15B: weights were removed from scratch on 14/12 (≈ 9 GiB not covered by the pre-registration).
- GPU measure and vision tower: wait for a Mellum window (Q-P2026-5 (a)).
- Throughput: not compared (CPU-only arm against a GPU-served one).

## Per-task table

| i | family | A ok | B ok |
|---|---|---|---|
| 0 | err-classify | OK | fail |
| 1 | err-classify | OK | fail |
| 2 | err-classify | OK | OK |
| 3 | err-classify | OK | OK |
| 4 | err-classify | OK | fail |
| 5 | err-classify | OK | fail |
| 6 | err-classify | OK | OK |
| 7 | err-classify | OK | OK |
| 8 | err-classify | OK | fail |
| 9 | err-classify | OK | OK |
| 10 | err-classify | OK | fail |
| 11 | err-classify | OK | OK |
| 12 | num-fidelity | OK | OK |
| 13 | num-fidelity | OK | OK |
| 14 | num-fidelity | OK | OK |
| 15 | num-fidelity | OK | OK |
| 16 | num-fidelity | OK | OK |
| 17 | num-fidelity | OK | OK |
| 18 | num-fidelity | fail | fail |
| 19 | num-fidelity | fail | OK |
| 20 | num-fidelity | fail | fail |
| 21 | num-fidelity | OK | fail |
| 22 | fail-extract | fail | fail |
| 23 | fail-extract | OK | fail |
| 24 | fail-extract | OK | OK |
| 25 | fail-extract | fail | fail |
| 26 | fail-extract | OK | fail |
| 27 | fail-extract | OK | fail |
| 28 | fail-extract | OK | OK |
| 29 | fail-extract | OK | fail |
| 30 | fail-extract | OK | OK |
| 31 | fail-extract | fail | fail |
| 32 | fail-extract | OK | OK |
| 33 | fail-extract | OK | OK |
| 34 | cfg-diff | OK | OK |
| 35 | cfg-diff | TIMEOUT | fail |
| 36 | cfg-diff | fail | OK |
| 37 | cfg-diff | TIMEOUT | fail |
| 38 | cfg-diff | fail | fail |
| 39 | cfg-diff | OK | OK |

## What is left on disk

`D:/Dev/vllm/.tmp/models/alpie-seed/alpie_seed-text-q4_k_m.gguf` (5,24 GiB) and
`D:/Dev/vllm/.tmp/llamacpp-b13526/` (unpacked CPU binaries) — under the git-ignored `.tmp/`, removable and
re-downloadable from the pins above. The bench JSONs are under `myia_vllm/_logs/` (git-ignored).

## Next step, if any

A second attempt (e.g. the two cfg-diff prompts with a longer client timeout) needs a new pre-registration;
it is not part of this one.

## Pass 2 — registered at c106, not launched

- Registered at 06:26Z in `PREREGISTRATION-2.md` (commit `ab8bdd77e8`, pushed 06:28Z): client timeout 120 s →
  900 s for both arms, applied by `real_task_bench_timeout_driver.py`; two launch conditions on memory derived
  from the readings of pass 1 (free memory at least 12,1 GiB, commit at most 78 %).
- Launch reading of c106 (06:32:58Z): processor 3 %, Mellum queue 0 running / 0 waiting, no `lean` process —
  met; free memory 10,66 GiB, commit 78,8 % — **not met**. Nothing was started: the pass is paused, to be
  re-read at the next fire (07:47Z). The figures of the pre-registration were not adjusted.
- D: at the same reading: 373,60 GiB free (20,053 %) — not a condition of this pass (nothing to download).
