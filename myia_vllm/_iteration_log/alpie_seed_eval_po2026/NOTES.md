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

## Pass 3 — GPU pass in a Mellum window (played 2026-12-23, 08:30Z → 08:40Z)

- Registered at 08:30Z in `PREREGISTRATION-3.md` (commit `61cf90fd23`, PR #944 merged 08:31Z as
  `1b67e86a5d`), before any call. The user answered Q-P2026-5 on 23/12 (relevé 07:23Z, RAPPORTÉ par
  ai-01:CoursIA): stop Mellum to measure loyal-6gb, Alpie Seed and SmolSwarm-9B and keep the best;
  a short announced interruption with the relay no longer needs his accord.
- Objects checked before the first call: GGUF sha256 `6395c97d…` (5 629 111 232 bytes); CUDA 12.4
  zips of release `b13526`, sha256 `4e184bd7…` (408 259 842 bytes) and `8c79a9b2…` (391 443 627
  bytes), extracted to `.tmp/llamacpp-b13526-cuda/`; bench script 26 437 bytes sha256 `258f443b…`;
  pack 105 112 bytes sha256 `71f21b99…`; `llama-server.exe --version` → build 13526.
- **Window**: announced on `global` at 08:32Z (cross-post workspace vllm) for 08:36Z → 08:41Z.
  `docker stop po2026-mellum-awq` 08:35:41Z (card free 15 135 MiB, free RAM 4,61 GiB);
  `llama-server.exe -m …\alpie_seed-text-q4_k_m.gguf -ngl 99 -c 8192 --jinja --host 127.0.0.1 --port 5031 -a alpie-seed-q4`
  (log `.tmp/s6/llamasrv-c136.out`); health 200 at 08:36:00Z (card 6 606 MiB used). llama-server
  stopped, `docker start po2026-mellum-awq` 08:37:14Z, `/health` 200 at 08:40:21Z → **4 min 40 s
  down**. Vigie after the restart: VERT (exit 0), Mellum 130 tokens in 1,39 s.
- **Arm B — Mellum as served** (pass-1 proxy 5032; smoke 08:31:48Z, full run 08:32:28Z): **20/40 =
  0.500**, 0 failed call, 2/40 cut, 39.9 s, dt median 0.795 s, dt max 3.83 s, completion tokens sum
  2 639; err-classify 7/12, num-fidelity 7/10, fail-extract 3/12, cfg-diff 3/6.
- **Arm A — Alpie Seed Q4_K_M on GPU** (smoke 08:36:06Z in 1.5 s; full run 08:36:59Z): **33/40 =
  0.825**, 0 failed call, 2/40 cut, 47.3 s, dt median 0.910 s, dt max 6.29 s, completion tokens sum
  2 408; err-classify 12/12, num-fidelity 9/10, fail-extract 9/12, cfg-diff 3/6.
- **Reading rule applied**: both arms readable (0 failed call; 2 < 5 cut); L_A − L_B = +13 ≥ 3 → A
  « above » on this pack. Pass 1 stays « not readable » (30/40 raw, 2 timeouts); on the GPU the
  same 40 tasks give 33/40, readable.
- **Not measured**: throughput under concurrency, the vision tower, loyal-6gb (needs a patched
  llama.cpp build: base `1f1e6cb2…` + `runtime/llama-cpp-explicit-post.patch`, CUDA), SmolSwarm-9B
  (BF16 17.56 GiB, larger than the card: needs a quantisation). This bench decides no adoption:
  the served choice is a separate announced step.
- **Left on disk**: `.tmp/llamacpp-b13526-cuda/` (extracted) and `.tmp/llamacpp-b13526-cuda-dl/`
  (the two zips, 0.74 GiB, re-downloadable from the pins above); the two bench JSON files under
  `myia_vllm/_logs/` (git-ignored). D: 207.53 GiB free (11.14 %) at 08:40Z.

## Pass 4 — loyal-6gb on the card in a Mellum window (played 2026-12-23, 10:10Z → 10:19Z)

- Registered at 10:09Z in `PREREGISTRATION-4.md` (commit `85f9f44bb3`, PR #947 merged 10:10Z as
  `d956caa621`), before any call, under the same Q-P2026-5 answer (third model: loyal-6gb).
- Objects checked before the first call: GGUF `LoyalAI/loyal-6gb` rev `5a1e0aad…`, `loyal-6gb.gguf`
  6 163 839 520 bytes, sha256 `fd6c4ab8…` (verified twice after the download, 09:36-09:53Z); llama.cpp
  cloned at base `1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c` + `runtime/llama-cpp-explicit-post.patch`
  (16 336 bytes, sha256 `ca5c760c…`), built in WSL Ubuntu 24.04.3 (CUDA toolkit 12.0.140, g++-12,
  `-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=86`, built 10:08Z) → `llama-server` sha256 `2bd7f7ca…`,
  `libllama.so` sha256 `e61b5f53…`, version `1.1.0-dev (build 12886, commit 1f1e6cb26)`; bench script
  26 437 bytes sha256 `258f443b…`; pack 105 112 bytes sha256 `71f21b99…`.
- **Window**: announced on `global` 10:11Z (cross-post workspace vllm).
  `docker stop po2026-mellum-awq` 10:11:09Z (after the stop: card 1 035 MiB used / 15 139 free, free
  RAM 9,3 GiB, commit 79,88 % — both launch conditions met); `llama-server` (WSL, `--ctx-size 8192
  --gpu-layers 99 --flash-attn on --jinja --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k
  20 --min-p 0 --presence-penalty 1.5`, log `.tmp/s6/llamasrv-loyal-c137.out`), model loaded, card
  8 017 MiB used; health 200 at 10:13:57Z; server stopped 10:16:50Z, `docker start po2026-mellum-awq`
  10:16:51Z, `/health` 200 at 10:18:49Z → **7 min 40 s down**. Vigie after the restart: VERT (exit 0),
  Mellum 148 tokens in 1,27 s (LAN) / 0,92 s (loopback).
- **Deviation, transport only**: Windows could not reach `127.0.0.1:5031` (WSL loopback forwarding
  silent, curl 000); the arm A bench called the WSL address `http://172.22.159.213:5031` (health 200
  from Windows). Same server, same flags.
- **Arm B — Mellum as served** (pass-1 proxy 5032; smoke 10:10:3xZ, full run 10:10:48Z): **22/40 =
  0.550**, 0 failed call, 0/40 cut, 17.0 s, dt median 0.365 s, dt max 1.77 s, completion tokens sum
  2 089; err-classify 7/12, num-fidelity 8/10, fail-extract 4/12, cfg-diff 3/6.
- **Arm A — loyal-6gb on GPU** (smoke 10:14:03Z, 8 tokens, 1/1 cut at the 8-token cap as expected;
  full run 10:14:03Z → 10:16:18Z): **33/40 = 0.825**, 0 failed call, 0/40 cut, 134.9 s, dt median
  2.68 s, dt max 14.12 s, completion tokens sum 2 167; err-classify 12/12, fail-extract 10/12,
  num-fidelity 8/10, cfg-diff 3/6.
- **Reading rule applied**: both arms readable (0 failed call, 0 cut); L_A − L_B = +11 ≥ 3 → A
  « above » on this pack. Against pass 3: same score as Alpie Seed Q4_K_M (33/40), 2.85× slower
  (134.9 s vs 47.3 s); Mellum 22/40 here vs 20/40 in pass 3.
- **Not measured**: throughput under concurrency, thinking on (off per the pre-registration), the
  quality of the tool-call format, SmolSwarm-9B (BF16 17.56 GiB, needs a quantisation). This bench
  decides no adoption: the served choice is a separate announced step.
- **Left on disk**: `.tmp/s6/loyal-6gb/loyal-6gb.gguf` (6.16 GB) and `.tmp/s6/loyal-meta/` under the
  git-ignored `.tmp/` (re-downloadable from the pins above); WSL `/root/loyal-build/llama.cpp` (source
  and CUDA build) and the apt packages `nvidia-cuda-toolkit` + `g++-12`; the two bench JSON files under
  `myia_vllm/_logs/` (git-ignored). D: 198.14 GiB free (10.636 %) at 10:19Z.

## Pass 5 — SmolSwarm-9B Q4_K_M on the card in a Mellum window (played 2026-12-23, 11:42Z → 12:10Z)

- Registered at 11:38Z in `PREREGISTRATION-5.md` (commit `2e8e138384`, PR #949 merged 11:41Z as
  `f7c344bf4b`), before any call, under the same Q-P2026-5 answer (third and last named model).
- **No local quantisation**: the authors publish official GGUFs (`HuggingFaceSwarms/SmolSwarm-9B-GGUF`).
  Objects checked before the first call: `SmolSwarm-9B-Q4_K_M.gguf`, rev `610fb7db…`, 5 680 522 464 bytes,
  sha256 `325e0100…` (published in the repo README) — downloaded 11:42:38Z → 12:05:44Z in 23 min 11 s
  (the Hub CDN answered 504 on six 256 MiB chunks, each resumed by range), size and sha256 equal to the
  pins; server = pass 3's release `b13526` (`llama-server.exe --version` → build 13526, commit `d2413cefa`);
  bench script 26 437 bytes sha256 `258f443b…`; pack 105 112 bytes sha256 `71f21b99…`.
- **Window**: announced on `global` 11:44Z for 11:45-11:55Z, corrected at 12:06Z to 12:07Z (the download
  ran longer than expected; Mellum stayed up meanwhile). `docker stop po2026-mellum-awq` 12:06:37Z
  (after the stop: card 997 MiB used / 15 177 free, free RAM 8.15 GiB, commit 80.58 % — both launch
  conditions met); `llama-server.exe -ngl 99 -c 8192 --jinja --reasoning off --temp 1.0 --top-p 1.0
  --top-k 40 --min-p 0.0 --host 127.0.0.1 --port 5031` (log `.tmp/s6/llamasrv-smol-c138.out`), health 200
  at 12:07:00Z (card 6 612 MiB used); server stopped 12:08:23Z, `docker start po2026-mellum-awq` 12:08:24Z,
  `/health` 200 at 12:10:07Z → **3 min 30 s down**. Vigie after the restart (12:10:07Z): VERT (exit 0),
  Mellum 146 tokens in 1.24 s (LAN) / 0.85 s (loopback).
- **Stop condition met at the end of arm A**: the reading taken 2 s after the full run (12:08:05Z) shows
  free RAM at **1.23 GiB**, below the 2 GiB threshold. The run had just completed (exit 0); the server was
  stopped at the next action (18 s later) and free RAM read 10.84 GiB once it was gone — the dip was the
  server's own memory, not another process. Whether the threshold was crossed *during* the run is **not
  measured** (no reading was taken mid-run).
- **Arm B — Mellum as served** (pass-1 proxy 5032; smoke 11:43:09Z, full run 11:43:26Z, 23 min before
  the cut): **19/40 = 0.475**, 0 failed call, 1/40 cut, 17.7 s, dt median 0.33 s, dt max 2.89 s, completion
  tokens sum 2 209; err-classify 6/12, num-fidelity 6/10, fail-extract 4/12, cfg-diff 3/6.
- **Arm A — SmolSwarm-9B Q4_K_M on GPU** (smoke 12:07:19Z, 8 tokens, 1/1 cut at the 8-token cap as
  expected; full run 12:07:19Z → 12:08:03Z): **29/40 = 0.725**, 0 failed call, 1/40 cut, 39.4 s, dt median
  0.655 s, dt max 5.79 s, completion tokens sum 2 233; err-classify 11/12, fail-extract 9/12, num-fidelity
  6/10, cfg-diff 3/6. Card while loaded: 6 612-6 649 MiB.
- **Reading rule applied**: both arms readable (0 failed call, 1 < 5 cut); L_A − L_B = +10 ≥ 3 → A
  « above » on this pack, with the RAM caveat above.
- **The three candidates on this pack (40 tasks, thinking off, same pins)**:

  | pass  | candidate on the card  | score           | time     | Mellum the same day  | card       |
  | ----- | ---------------------- | --------------- | -------- | -------------------- | ---------- |
  | 3     | Alpie Seed Q4_K_M      | 33/40 = 0.825   | 47.3 s   | 20/40                | 6 606 MiB  |
  | 4     | loyal-6gb (TQ1_0)      | 33/40 = 0.825   | 134.9 s  | 22/40                | 8 017 MiB  |
  | 5     | SmolSwarm-9B Q4_K_M    | 29/40 = 0.725   | 39.4 s   | 19/40                | 6 612 MiB  |

  Mellum reads 19, 20 and 22 on three runs of the same pack; each candidate was compared with the run
  of its own pass. All three are « above » Mellum by the rule. Alpie Seed and loyal-6gb tie on score;
  Alpie Seed is 2.85× faster on less card memory.
- **Not measured**: throughput under concurrency, the tool-call format, the vision tower (no `mmproj`),
  swarm / multi-agent behaviour (SmolSwarm's stated purpose), the other quants, thinking on. The free-RAM
  threshold of 2 GiB is tight for a server that holds a host copy of its weights: a later pre-registration
  should take a reading mid-run or set the threshold against the reading taken after the stop.
- **Not decided here**: adoption. The bench measures; serving a candidate on the card (replacing Mellum or
  beside it), its hub entry and its callers are a separate announced step.
- **Left on disk**: `.tmp/s6/smolswarm/SmolSwarm-9B-Q4_K_M.gguf` (5.68 GB) and `.tmp/s6/smol-meta/` under
  the git-ignored `.tmp/` (re-downloadable from the pins above); the two bench JSON files under
  `myia_vllm/_logs/` (git-ignored). D: 185.37 GiB free (9.95 %) at 12:10Z.
