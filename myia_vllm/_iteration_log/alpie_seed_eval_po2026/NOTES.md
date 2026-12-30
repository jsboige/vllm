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

```text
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
| --- | --- | --- | --- |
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
Both have left `.tmp/` since: the GGUF on 26/12 (adoption) and the CPU build on 27/12 (c180); their pins and
the way back are in `SCRATCH-OBJECTS.md`.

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

## Pass 6 — service qualification of the bench winner (played 2026-12-23, 13:47Z → 13:57Z)

- Registered at 13:47Z in `PREREGISTRATION-6.md` (commit `4d458eb5f4`, PR #952 merged 13:52Z as
  `02b34b645b`), before any model call of this pass. Why it exists: passes 3-5 measure 40 short text
  tasks, while **Mellum as served is built for tools** — read on the container at 13:43Z
  (whitelisted arguments only, no key printed): image `vllm/vllm-openai:v0.23.0`,
  `--enable-auto-tool-choice --tool-call-parser hermes --reasoning-parser qwen3`, a custom
  `/chat_template.jinja` and the plugin `mellum_tool_turn.ToolTurnThinkingOff`, `--max-num-seqs 4`,
  `--max-model-len 131072`, `--max-num-batched-tokens 8192`, `--gpu-memory-utilization 0.8`,
  `--kv-cache-dtype auto`, restart policy `unless-stopped`. With Mellum up the card shows ≈ 14.1 GiB
  used / 2.0 GiB free, so **Alpie Seed does not fit beside it**: the comparison is a replacement.
- **Objects**: same GGUF (size and sha256 re-read at 13:45Z), same `b13526` build (version re-read),
  same bench and pack pins; the runner `scripts/service_qual.py` is committed with the
  pre-registration, 17 871 bytes, sha256 `30c087e909d28000ff928c1d4ea6fca1cf95e5406183ae524bde757670c9459b`.
  Its `--selftest` and `--mem` ran without any model call (pack 40 tasks, 8 tool tasks, no malformed
  task); ruff and markdownlint clean.
- **Arm B — Mellum as served** (proxy 5032, played 13:51:51Z → 13:52:14Z, 41 s before the stop):
  S1 **20/40 = 0.500**, 0 failed call, 1 cut, 19.4 s (err-classify 6/12, fail-extract 4/12,
  num-fidelity 7/10, cfg-diff 3/6); S3 **163.9 tokens/s** (200 tokens in 1.22 s, prompt 32 tokens);
  S4 **8/8 exact** tool calls, 0 HTTP failure; S2 **20/40** with 4 calls in flight, **9.5 s**
  (0 failed, 2 cut, median 0.495 s, max 4.79 s, 2 550 completion tokens = 269.7 tokens/s aggregate).
  Sampled memory during B: available ≥ 10.77 GiB, commit ≤ 91.12 %.
- **Window**: announced on `global` 13:50Z (cross-post workspace vllm) for ≈ 13:57Z, opened earlier —
  `docker stop po2026-mellum-awq` **13:52:55Z** (after the stop: card 1 028 MiB used / 15 146 free,
  commit 81.70 %, available 10.58 GiB — both launch conditions met);
  `llama-server.exe -m …\alpie_seed-text-q4_k_m.gguf -ngl 99 -c 32768 -np 4 --jinja --host 127.0.0.1
  --port 5031 --alias alpie-seed-q4` (log `.tmp/s6/llamasrv-pass6-c139.out`; server log confirms
  `n_slots = 4, n_ctx_slot = 8192`); health 200 at 13:53:21Z (card 7 373 MiB used); server stopped
  13:55:23Z, `docker start po2026-mellum-awq` 13:55:26Z, `/health` 200 at **13:57:12Z** →
  **4 min 17 s down**. Vigie after the restart (13:57:13Z): VERT (exit 0), Mellum 157 tokens in
  1.40 s (LAN) / 0.92 s (loopback); one vector search at 7.47 s (below the 20 s threshold).
- **Arm A — Alpie Seed Q4_K_M on GPU, 4 slots** (smoke 13:53:33Z, 8 tokens, cut at the cap as
  expected; S1 13:53:33Z → 13:54:15Z; runner 13:54:17Z → 13:54:56Z): S1 **33/40 = 0.825**, 0 failed
  call, 2 cut, **42.3 s** (err-classify 12/12, fail-extract 9/12, num-fidelity 9/10, cfg-diff 3/6);
  S3 **68.1 tokens/s** (200 tokens in 2.94 s); S4 **8/8 exact** tool calls, 0 HTTP failure, through
  the server flag `--jinja` alone; S2 **32/40** with 4 calls in flight, **19.1 s** (0 failed, 2 cut,
  median 1.225 s, max 6.98 s, 2 385 completion tokens = 124.7 tokens/s aggregate). Card while loaded:
  7 373-7 407 MiB.

  | measure | B — Mellum as served | A — Alpie Seed Q4_K_M (4 slots) |
  | --- | --- | --- |
  | S1 sequential score | 20/40 in 19.4 s, 1 cut | **33/40** in 42.3 s, 2 cut |
  | S2 same pack, 4 in flight | 20/40 in **9.5 s**, 0 failed, 2 cut | 32/40 in 19.1 s, 0 failed, 2 cut |
  | S2 aggregate output | 269.7 tokens/s | 124.7 tokens/s |
  | S3 one-call rate | **163.9 tokens/s** | 68.1 tokens/s |
  | S4 tool calls exact | **8/8** | **8/8** |
  | Card memory | 14 212 MiB before the stop (container) | 7 373-7 407 MiB |
  | Context served | 131 072, `--max-num-seqs 4` | 4 × 8 192 = 32 768 |

- **Reading rule applied**: S1 readable on both arms, +13 ≥ 3 → A « above » on the pack (same score
  as pass 3, 42.3 s against 47.3 s there; pass 3 used one slot of 8192 tokens). S4: **both arms are
  « tool-capable »** on these 8 tasks (exact ≥ 6, no HTTP failure). S2: score loss 33 − 32 = 1 ≤ 3,
  0 failed call → passes; aggregate 124.7 tokens/s against Mellum's 269.7. S3: 68.1 ≥ 10 tokens/s →
  passes, but **2.4× slower per call** than Mellum as served. **Arm A is therefore « qualified as a
  service candidate on this seat » by this pass's rule** — better score, equal tool score, stable
  under 4 calls, slower per call and in aggregate, 16× less context.
- **Memory: what pass 5 called a dip is the server's own memory.** Pass 6 reads three counters.
  Available memory (`GlobalMemoryStatusEx`) and free memory (`FreePhysicalMemory`) move together here:
  10.35 GiB free before the stop, 10.52 after it, 6.92 once the model was loaded, 4.05 after S1,
  **minimum 1.99 GiB available sampled during S2** (0.5 s sampler, 57 samples, commit ≤ 90.33 %),
  2.13 GiB free at the end of the runner, **13.30 GiB once the server was stopped**, 12.97 GiB with
  Mellum back. Pass 5's 1.23 GiB was therefore this effect, not another process; the pass-6 stop
  conditions (commit ≥ 96 %, available < 1.5 GiB) were **not** met. Commit charge 91.49 % before the
  stop, 86.16 % after the load, 88.45 % after S1, 90.07 % after S2, 80.20 % after the stop, 90.23 %
  with Mellum back.
- **Not measured**: behaviour over hours; a context longer than 8192 tokens per slot; the vision
  tower; a permanent launcher (start at boot, restart after a crash — the llama-server was started
  by hand here and has no restart policy); exposure beyond the loopback (arm A ran without
  `--api-key`, loopback only, unlike the served container which requires a key on `0.0.0.0:5027`);
  tool calls of the fleet's real shapes (long schemas, multi-turn, parallel calls); token efficiency
  on real workloads; loyal-6gb and SmolSwarm-9B on the same four measures. The 8 tool tasks are
  simple single-call cases: 8/8 does not establish equivalence with the fleet's tools.
- **Not decided here**: adoption. The definitive stop of Mellum is the user's decision; the question
  goes to the `global` registry with this table.
- **Left on disk**: the two bench JSON files under `myia_vllm/_logs/` and the two runner results
  under `.tmp/s6/` (all git-ignored). D: 185.27 GiB free (9.945 %) at 13:57Z.

## Scratch objects after pass 6 (2026-12-23, c139)

The GGUFs of passes 4 and 5 (11.03 GiB) were removed from `.tmp/` after this pass, D: being at
9.945 % free; the Alpie Seed GGUF and the `b13526` CUDA build stay until the adoption question
asked at c139 is answered. The full pins of each object (repository, revision, size, sha256) and
the reason are in `SCRATCH-OBJECTS.md` in this folder — the pins printed in passes 3 to 5 are
truncated and do not replace it.

## Adopted for a 7-day trial (2026-12-26, c172)

User answer to Q-P2026-10 (relevé 08:35Z, relayed by ai-01:CoursIA 09:40Z): the models-to-test
table (candidate queue of `jsboige/vllm#583`) was re-read — Dory2.0 4B GGUF (BF16, vLLM
support unmerged) and Fermion Neutrino-2 (Fermion format, own licence) are not better
qualified; quality wins ⇒ option (a), 26/12 → 02/01. Served since **2026-12-26 09:33:44Z** by
`myia_vllm/scripts/deploy/start-alpie-po2026.ps1` (llama.cpp `b13526` CUDA, port 5027,
4 slots × 8 192, aliases `alpie-seed-q4,po2026-mellum-awq,mellum-12b`, thinking off through
`LLAMA_ARG_CHAT_TEMPLATE_KWARGS`). The GGUF and the build were **moved out of scratch** to
`C:\Production\vllm-po2026\alpie-seed\` (GGUF sha256 re-read after the move:
`6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7`). Mellum is stopped, its
container kept: rollback is `docker start po2026-mellum-awq` after stopping the server. Live
measures 26/12 09:34–09:36Z: thinking off → two-digit addition 6/6, `a*b+c` 0/10; thinking
on (per request) `a*b+c` 3/3 in 7.9 s; one tool call 200; vigie VERTE once its seat check
became a two-digit addition. Service doc: `docs/seats/po2026-local-model.md`, § "Alpie Seed".

## Pass 7 — Alpie Seed on po-2025's frozen 91-item bench (played 2026-12-29, 04:02Z → 04:56Z): NOT READABLE

Pre-registration: `PREREGISTRATION-7.md` (PR #1043, commit `bbaee7fb4c`, written before the first
call). Purpose: put the seat's trial model on the fleet's common ruler, where MiniCPM5 (85.5) and
Mellum (83.5) were measured on 06/12 and Alpie Seed never was. **This pass decides no adoption.**

**Played**: second loopback llama-server `127.0.0.1:5031` (pid 45096, `n_slots = 1,
n_ctx_slot = 32768, kv_unified = 'false'` — the shape of the MiniCPM5 llama.cpp passes), profile
`sense_fleet`, seeds 42 and 43, `--budget-minutes 25`. Smoke `q01` ok in 7.9 s (555 tokens, 1 804
reasoning characters kept out of `content`). With both instances on the card: 13 403 of 16 174 MiB
used. The trial service `:5027` was neither stopped nor touched (after the pass: same pid 8432,
health 200, 401 without key, 05:07Z; GPU back to 7 190 / 8 984 MiB; nothing left on `:5031`).

**Outcome — « not readable » under the pre-registered rule** (a pass with five skipped items or
more): neither seed reached the end of the 91 items.

| seed | wall | played | ok | code | tools | fr | qa | niah | completion tokens |
| :--: | --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- |
| 42 | 25.3 min | 37 | 33 | 28/30 | 5/7 | — | — | — | 115 106 |
| 43 | 28.6 min | 55 | 51 | 29/30 | 13/15 | 9/9 | — | — | 126 691 |

- `c22` fails on both seeds (same wrong assertion, `is_valid_date("2024-4-01")` accepted); `c19`
  truncated at 8 192 tokens on seed 42, passed on seed 43; `t05` fails on both (truncated at seed
  42, a tool not called at seed 43); `t12` fails at seed 43.
- **Why it stopped**: with thinking on, Alpie Seed writes **3 511 completion tokens per `code`
  item on average** (3 295 at seed 43) for prompts of ~329 tokens — 375 404 reasoning characters
  for 30 items. The speed is steady (115 requests: 72–81 tok/s, no slowdown with length; the
  `code` section takes ≈ 23–24 min on one slot), so the 25-minute budget ran out inside `tools`
  (seed 42) and inside `fr` (seed 43).
- **A defect of the instrument, reported to its owner**: the frozen bench
  `mech_bench_v3b_20261203.py` crashes on the first budget-skipped item (line 1323 prints
  `rec['seconds']`, absent from the `skipped_budget` record → `KeyError: 'seconds'`, exit 1, no
  summary line, the later sections never played). The reference passes never met it: they ran
  under the bench's 75-minute default and finished in 4–9 min.
- **What is said, without threshold**: on the sections played, the partials sit at the level of
  the 06/12 references (code 28–30/30 there, tools 11–14/15). Pair readings over the 37 items
  common to seed 42 and descriptive token figures are in `passes_20261229/README.md`; the
  verdict-only partial passes are in `passes_20261229/`. They never enter a mean.
- **Where Alpie Seed differs from the references**: token volume and wall. MiniCPM5 finished 91
  items in 9.3 min; Alpie Seed needed 25 min for 37. On a mini tier meant to be cheap, long
  default reasoning is a cost in latency, not in money (the card is local).
- **Next**: `PREREGISTRATION-7b.md` — same arm, `--budget-minutes 75`, one seed per cycle
  (c205: seed 42; c206: seed 43); dated end at c208.
- **Left on disk**: `.tmp/alpie91/` (two partial passes ≈ 25 KiB each, logs, server log 224 KiB,
  pid file), git-ignored.

## Replay 7b, seed 42 — 75-minute budget (played 2026-12-29, 05:25Z → 06:06Z): COMPLETE, 82/91

Pre-registration: `PREREGISTRATION-7b.md` (commit `91b32e3ee2`, registered 05:10Z, before the
launch). Amendment A1 (`c06c5aab21`, 06:11Z) was registered before any record of this pass was
read. Same arm and pins as pass 7, `--budget-minutes 75`. **This pass decides no adoption**; M
and T wait for seed 43.

**Played**: second loopback llama-server `127.0.0.1:5031` (pid 10896, one slot, 32 768 tokens),
profile `sense_fleet`, seed 42. Smoke `q01` ok (555 tokens, 7.72 s). With both instances on the
card: 13 399 of 16 174 MiB used. The trial service `:5027` was not touched: after the pass
(06:19Z) same pid 8432, health 200, 401 without key; GPU back to 7 182 / 8 992 MiB; nothing
listens on `:5031`.

**Outcome of the pass — readable** (91 records, 0 skipped, 0 failed call, summary line, exit 0):

| wall | ok | code | tools | fr | qa | niah | truncated | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- |
| 40.9 min (2 456.8 s) | **82** | 28/30 | 9/15 | 14/15 | 20/20 | 11/11 | 3 | 179 589 |

- Not passed, 9 items. Truncated at 8 192 tokens (3): `c19`, `f07`, and `t05` (tools, several
  turns, 9 017 completion tokens in all). Failed (6): `c22` (same wrong assertion as in pass 7:
  `is_valid_date("2024-4-01")` accepted) and five `tools` items: `t09`, `t10`, `t11`, `t12`,
  `t15`.
- **Tools are where it loses**: 9/15 against 11–14/15 for the 06/12 references. In pass 7's
  partials, on the items played before the budget, the section read 5/7 (seed 42) and 13/15
  (seed 43).
- **Token cost, descriptive**: 2 190 completion tokens per passed item (all items' completion
  tokens ÷ passed count) against 540–855 for the eight reference passes (mean 712): ×3.1 for
  fewer items passed. By section, per item: `code` 3 511 (references 654–1 472), `tools` 1 179
  (243–541), `fr` 2 558 (812–1 895), `qa` 492 (164–272), `niah` 761 (67–679).
- **Pair readings** (`bench_headroom.py --mode pair`, no threshold; Alpie s42 first): against the
  four MiniCPM5 passes, union 89/91 each time, intersection 78–79; against the four Mellum
  passes, union 88–89/91, intersection 75–78. Alpie alone passes 3–7 items per pair (`f08` in
  seven pairs of eight, `f15` in the four Mellum pairs); the reference alone passes 6–7 items
  each time (against MiniCPM5: `c22`, `f07`, `t09`, `t10`, `t11`, `t12`, `t15`, with `c19` for
  `f07` on llama.cpp seed 43; against Mellum: `c19`, `c22`, `f07` and three or four `tools`
  items); `t05` fails in both members of all eight pairs.
- **Next**: seed 43 at the c206 tir (29/12 07:25Z) on the versioned bench v3c under amendment
  A1; dated end at the c208 tir. M and T are computed after it.
- **Left on disk**: `.tmp/alpie91b-s42/` (`bench91-s42.jsonl`, log, server logs, pid file,
  `smoke.jsonl`), git-ignored; the verdict-only export is `passes_20261229/alpie-7b-s42.jsonl`.

## Replay 7b, seed 43 — on the versioned bench v3c (played 2026-12-29, 09:29Z → 10:11Z): COMPLETE, 87/91 — verdict of replay 7b

Pre-registration `PREREGISTRATION-7b.md` with amendments A1 (`c06c5aab21`) and A2 (`3c20a28c17`);
launched in the cycle of the 09:25Z tir (c207), the c206 window not having opened. Same arm and
pins as seed 42, bench `mech_bench_v3c_20261203.py` (v3b + the line-1323 crash fix) through
`scripts/bench91_wrap_v3c.py`, `--budget-minutes 75`. **This pass decides no adoption.**

**Played**: second loopback llama-server `127.0.0.1:5031` (pid 39180, one slot, 32 768 tokens),
profile `sense_fleet`, seed 43. Smoke `q01` ok (555 tokens, 7.94 s). With the trial service on the
card: 13 304 of 16 174 MiB used at ready. The trial service `:5027` was not touched (same pid
8432, health 200 before and after; nothing listens on `:5031` after 10:11:37Z).

**Outcome of the pass — readable** (91 records, 0 skipped, 0 failed call, summary line, exit 0):

| wall | ok | code | tools | fr | qa | niah | truncated | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- |
| 41.4 min (2 484.3 s) | **87** | 29/30 | 13/15 | 14/15 | 20/20 | 11/11 | 0 | 173 081 |

- Not passed, 4 items: `c22` (same wrong assertion as on seed 42 and pass 7:
  `is_valid_date("2024-4-01")` accepted), `f15` (answer « clientes »), `t05` (detail
  `no tool + 21 | calls=get_weather`) and `t12` (detail
  `2 weather + 8+11 + 19 | calls=get_weather,get_weather,calculator`).
- **Token cost, descriptive**: 1 989 completion tokens per passed item (173 081 ÷ 87); the two
  passes give 2 090 on average against 540–855 for the eight 06/12 reference passes (mean 712),
  ×2.9. By section, per item (seed 43): `code` 3 295 (references 654–1 472), `tools` 200
  (243–541), `fr` 2 601 (812–1 895), `qa` 1 013 (164–272), `niah` 1 087 (67–679).
- **M and T, cycle reading of the dated end (kept by A2)**: both passes readable,
  M = (82 + 87)/2 = **84.5/91** (92.9 %), T = (9 + 13)/2 = **11.0/15**. M ≥ 84.2 and T < 13 →
  **« clears on text, not on tools »**. On the text sections the two passes sit in the range of
  the references (code 28–29/30, fr 14/15, qa 20/20, niah 11/11 against MiniCPM5 28–29/30,
  12–13/15, 20/20, 11/11 and Mellum 28–30/30, 12–13/15, 19–20/20, 9–11/11; descriptive, no bar).
  Tools stay below MiniCPM5 (mean 11.0 against 13–14 for the four MiniCPM5 passes; inside the
  Mellum range of 11–12).
- **Second reading, strict hour (amendment A2)**: read at the hour 09:25Z (the dated end's
  mislabel), seed 43 was played after the dated end and M and T come from seed 42 alone:
  M = 82/91, T = 9/15 → « below both references on the same ruler » (80 ≤ M < 84.2). Both go to
  #583.
- **Pair readings** (`bench_headroom.py --mode pair`, no threshold; Alpie seed 43 first): against
  the four MiniCPM5 passes, union 90/91 each time, intersection 82–83; against the four Mellum
  passes, union 88–89/91, intersection 80–83. Alpie s43 alone passes 4–7 items per pair (`f08` in
  seven of eight pairs); the reference alone passes 1–3 items (`c22`, `f15`, `t12` against
  MiniCPM5; `c22` alone or with `t12` against Mellum); both miss `t05` in all eight pairs (`f15`
  and `t12` too in both Mellum s42/s43 pairs). Seed 42 first, for the record: against MiniCPM5
  union 89/91, intersection 78–79; against Mellum union 88–89/91, intersection 75–78.
- **Self reading over the two Alpie passes** (`--mode self`, 91 items): k=1 88/91, k=2 81/91;
  always pass 81, never 3 (`c22`, `t05`, `t12`), flaky 7 (`c19:1`, `f07:1`, `f15:1`, `t09:1`,
  `t10:1`, `t11:1`, `t15:1`) — six of the seven flaky items pass on seed 43 only.
- **Left on disk**: `.tmp/alpie91b-s43/` (`bench91-s43.jsonl`, log, server logs, pid file,
  `smoke.jsonl`), git-ignored; the verdict-only export is `passes_20261229/alpie-7b-s43.jsonl`.

## Replay 7c, seeds 44 and 45 — one launch on the bench v3c (played 2026-12-30, 16:39Z → 18:01Z): COMPLETE, 84/91 and 85/91 — verdict at four seeds

Pre-registration `PREREGISTRATION-7c.md` (commit `02d314fb13`, pushed 30/12 16:37Z, before
the launch). Same arm and pins as replay 7b, bench `mech_bench_v3c_20261203.py` (v3b + the
line-1323 crash fix) through `bench91_wrap_v3c.py`, `--budget-minutes 75`. **This pass
decides no adoption.**

**Played**: second loopback llama-server `127.0.0.1:5031` (pid 40416, one slot, 32 768
tokens), profile `sense_fleet`, seeds 44 then 45 in one launch (wall 39.17 and 41.79 min
each). Smoke `q01` ok (555 tokens, 7.5 s). With the trial service on the card: 13 419 of
16 174 MiB used at ready. The trial service `:5027` was not touched: it answered at the
cycle's first reading (16:11:10Z, before the launch) and after the launch (18:11Z) it still
listens under pid 8432 (`llama-server`), 401 without key; nothing listens on `:5031`; GPU
back to 7 177 / 8 997 MiB used / free right after the stop, 7 189 / 8 985 at that reading).

**Outcome of the two passes — readable** (91 records, 0 skipped, 0 failed call, a summary
line, exit 0 for each seed):

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `alpie-7c-s44.jsonl` | 44 | **84** | 26/30 | 12/15 | 15/15 | 20/20 | 11/11 | 3 | 0 | 39.2 min | 172 365 |
| `alpie-7c-s45.jsonl` | 45 | **85** | 27/30 | 12/15 | 15/15 | 20/20 | 11/11 | 1 | 0 | 41.8 min | 183 418 |

- Not passed, 7 items, seed 44: `c05` (code, cut by the engine at 8 192 tokens, 8 192
  completion tokens); `c22` (code, failed: is_valid_date("2024-4-01") == False, 4 593
  completion tokens); `c26` (code, cut by the engine at 8 192 tokens, 8 192 completion
  tokens); `c30` (code, cut by the engine at 8 192 tokens, 8 192 completion tokens); `t09`
  (tools, failed: marseille then nice, no toulon, + 14 and 20 |
  calls=get_weather,get_weather, 166 completion tokens); `t12` (tools, failed: 2 weather +
  8+11 + 19 | calls=get_weather,get_weather,calculator, 218 completion tokens); `t13`
  (tools, failed: lookup + reports missing | calls=lookup, 134 completion tokens).
- Not passed, 6 items, seed 45: `c05` (code, failed: count_vowels("AOÛT") == 3, 5 817
  completion tokens); `c22` (code, failed: is_valid_date("2024-4-01") == False, 3 932
  completion tokens); `c29` (code, cut by the engine at 8 192 tokens, 8 192 completion
  tokens); `t10` (tools, failed: gamma then 36/4 + 9 | calls=lookup,calculator, 187
  completion tokens); `t12` (tools, failed: 2 weather + 8+11 + 19 |
  calls=get_weather,get_weather,calculator, 248 completion tokens); `t13` (tools, failed:
  lookup + reports missing | calls=lookup, 212 completion tokens).
- **Verdict under the registered rule**: both passes readable. At four seeds M = (82 + 87 +
  84 + 85)/four = **84.5/91** (92.9 %), T = (9 + 13 + 12 + 12)/four = **11.5/15**. M ≥ 84.2
  and T < 13 → **« clears on text, not on tools »**.
- **First reading (replay 7b, seeds 42 and 43), kept as the first reading**: M = 84.5/91, T
  = 11.0/15 → « clears on text, not on tools ». Both readings go to `jsboige/vllm` #583.
  **This pass decides no adoption.**
- **Spread, descriptive (no threshold)**: ok/91 of the four readable passes (seeds 42, 43,
  44, 45) = [82, 87, 84, 85]; min 82, max 87, range 5, mean 84.5, sample standard deviation
  2.08.
- **Items over the four passes**: union 89/91; 76 always pass; never pass 2 (`c22`, `t12`);
  flaky 13 (`c05` in 2 of 4, `c19` in 3 of 4, `c26` in 3 of 4, `c29` in 3 of 4, `c30` in 3
  of 4, `f07` in 3 of 4, `f15` in 3 of 4, `t05` in 2 of 4, `t09` in 2 of 4, `t10` in 2 of 4,
  `t11` in 3 of 4, `t13` in 2 of 4, `t15` in 3 of 4).
- **Pair readings, seed 44 first** (`bench_headroom.py --mode pair`, no threshold): against
  the four MiniCPM5 passes, union 90–91/91, intersection 78–80; against the four Mellum
  passes, union 88–90/91, intersection 77–79; against the two Alpie passes of 7b, union
  88–89/91, intersection 78–82. Alpie s44 alone passes 4–6 items per MiniCPM5 pair (`f08` in
  4 of 4, `t05` in 4 of 4, `c19` in 3 of 4, `c27` in 2 of 4, `f09` in 2 of 4, `f14` in 2 of
  4, `f07` in 1 of 4, `f12` in 1 of 4, `t08` in 1 of 4); MiniCPM5 alone passes 6–7 per pair
  (`c05` in 4 of 4, `c22` in 4 of 4, `c30` in 4 of 4, `t09` in 4 of 4, `t12` in 4 of 4,
  `t13` in 4 of 4, `c26` in 3 of 4); both fail in the four pairs: none. Against Mellum:
  Alpie s44 alone 5–7 items per pair (`f15` in 4 of 4, `t05` in 4 of 4, `f08` in 3 of 4,
  `n10` in 2 of 4, `t15` in 2 of 4, `c08` in 1 of 4, `f01` in 1 of 4, `f09` in 1 of 4, `f11`
  in 1 of 4, `n02` in 1 of 4, `q07` in 1 of 4, `t14` in 1 of 4); Mellum alone 4–6 per pair
  (`c22` in 4 of 4, `c26` in 4 of 4, `c30` in 4 of 4, `c05` in 3 of 4, `t09` in 2 of 4,
  `t12` in 2 of 4, `t13` in 1 of 4); both fail in the four pairs: none.
- **Pair readings, seed 45 first** (`bench_headroom.py --mode pair`, no threshold): against
  the four MiniCPM5 passes, union 91/91, intersection 79–80; against the four Mellum passes,
  union 89–90/91, intersection 78–80; against the two Alpie passes of 7b, union 88–89/91,
  intersection 79–83. Alpie s45 alone passes 5–6 items per MiniCPM5 pair (`f08` in 4 of 4,
  `t05` in 4 of 4, `c19` in 3 of 4, `c27` in 2 of 4, `f09` in 2 of 4, `f14` in 2 of 4, `c26`
  in 1 of 4, `f07` in 1 of 4, `f12` in 1 of 4, `t08` in 1 of 4); MiniCPM5 alone passes 6 per
  pair (`c05` in 4 of 4, `c22` in 4 of 4, `c29` in 4 of 4, `t10` in 4 of 4, `t12` in 4 of 4,
  `t13` in 4 of 4); both fail in the four pairs: none. Against Mellum: Alpie s45 alone 5–7
  items per pair (`f15` in 4 of 4, `t05` in 4 of 4, `f08` in 3 of 4, `n10` in 2 of 4, `t09`
  in 2 of 4, `t15` in 2 of 4, `c08` in 1 of 4, `f01` in 1 of 4, `f09` in 1 of 4, `f11` in 1
  of 4, `n02` in 1 of 4, `q07` in 1 of 4, `t14` in 1 of 4); Mellum alone 4–5 per pair (`c22`
  in 4 of 4, `c29` in 4 of 4, `t10` in 4 of 4, `c05` in 3 of 4, `t12` in 2 of 4, `t13` in 1
  of 4); both fail in the four pairs: none.
- **Self reading over the four Alpie passes** (`--mode self`, 91 items): k=1 89/91, k=2
  89/91, k=3 84/91, k=4 76/91; always pass 76, never pass 2 (`c22`, `t12`), flaky 13 (`c05`
  in 2 of 4, `c19` in 3 of 4, `c26` in 3 of 4, `c29` in 3 of 4, `c30` in 3 of 4, `f07` in 3
  of 4, `f15` in 3 of 4, `t05` in 2 of 4, `t09` in 2 of 4, `t10` in 2 of 4, `t11` in 3 of 4,
  `t13` in 2 of 4, `t15` in 3 of 4).
- **Token cost, descriptive**: 2 052 on seed 44 (172 365 ÷ 84) and 2 158 on seed 45 (183 418
  ÷ 85) completion tokens per passed item; the four passes give 2 097 on average against
  540–855 for the eight 06/12 reference passes (mean 712): ×2.9 at 84.5 items passed on
  average for Alpie Seed, 84.6 for the references. By section, per item (seed 44 / seed 45):
  `code` 3 548 / 3 728 (references 654–1 472), `tools` 185 / 183 (references 243–541), `fr`
  2 463 / 2 878 (references 812–1 895), `qa` 835 / 746 (references 164–272), `niah` 864 /
  975 (references 67–679).
- **Host during the launch** (one reading per minute, 2026-12-30T17:45:52Z →
  2026-12-30T18:00:59Z, 16 readings; the first 66 minutes of the launch, 16:39Z → 17:45Z,
  are not sampled): RAM available 2,09–4,01 GiB, commit 85,03–86,32 % of the limit, GPU used
  13 410–13 454 MiB with both instances on the card; before the launch (16:13:03): 14,60 GiB
  available, commit 74,04 %.
- **Left on disk**: `.tmp/alpie91c/` (`bench91-s44.jsonl`, `bench91-s45.jsonl`, logs),
  git-ignored; the verdict-only exports are `passes_20261230/alpie-7c-s44.jsonl` and
  `alpie-7c-s45.jsonl`.
