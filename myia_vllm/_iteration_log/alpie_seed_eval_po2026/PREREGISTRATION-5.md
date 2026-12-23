# Alpie Seed Q4_K_M on the seat real-task bench — pre-registration 5: SmolSwarm-9B pass in a Mellum window (po-2026)

Registered at 2026-12-23T11:38Z (seat clock read at 11:38:40Z, just before writing), lane
`myia-po-2026:vllm`, before any model call of this pass. It follows `PREREGISTRATION.md` (pass 1),
`PREREGISTRATION-2.md` (pass 2, CPU, never launched), `PREREGISTRATION-3.md` (pass 3, Alpie Seed on
GPU, 33/40 against Mellum 20/40, PR #944 / #945) and `PREREGISTRATION-4.md` (pass 4, loyal-6gb on GPU,
33/40 against Mellum 22/40, PR #947 / #948). The user answered Q-P2026-5 on 23/12 (relevé 07:23Z,
RAPPORTÉ par ai-01:CoursIA, DM `msg-20261223T073048-ukzsdv`): stop Mellum to measure loyal-6gb, Alpie
Seed and SmolSwarm-9B, and keep the best; a short interruption announced in advance no longer needs his
accord. This pass is the measure of **SmolSwarm-9B**, the third and last named candidate.

## What changes against pass 4 — and what does not

- **Changes**
  1. Arm A is **SmolSwarm-9B Q4_K_M** — the **official quantization** published by the authors
     (`HuggingFaceSwarms/SmolSwarm-9B-GGUF`), **not** a local quantization of the BF16 checkpoint:
     pre-registrations 3 and 4 assumed a local quantization step; the official GGUF repo (17/12) makes
     that step unnecessary. No imatrix, no conversion, no local `llama-quantize` run.
  2. Arm A runs on the **same Windows CUDA llama-server as pass 3** (release `b13526`, extracted
     binaries under `.tmp/llamacpp-b13526-cuda/`), not on the patched WSL build of pass 4 (that patch is
     loyal-6gb-specific). The model card of the GGUF repo recommends llama.cpp `b9354` (commit
     `9777256c…`) for its commands; **b13526 is the build actually used here**, and the first two probes
     of arm A check that this build accepts the file (load + smoke). If the load fails, arm A is
     « not readable », the pass stops and the window closes; no second build is fetched in this pass.
  3. Server flags follow the official GGUF card: `-ngl 99 -c 8192 --jinja --reasoning off --temp 1.0
     --top-p 1.0 --top-k 40 --min-p 0.0`, alias `smolswarm-q4`, host `127.0.0.1`, port 5031 (no mmproj:
     text only, as in passes 3 and 4). The card states the model was trained and evaluated with thinking
     disabled, and that these sampling flags match every result of the model card.
- **Unchanged**: the bench script and the pack (same pins), the regime (`--thinking off --max-tokens 400
  --strip-thinking`, one pass of the 40 tasks per arm), the smoke call of 8 tokens before each arm, the
  mechanical oracles, the reading rule, the stop conditions and the shape of the Mellum window (arm B
  first, announced cut, arm A, `docker start`, `/health` 200).
- **Not measured here**: the vision tower (no `mmproj`), swarm / multi-agent behaviour (this pack is
  single-agent), throughput under concurrency, other quants (Q5_K_M, Q6_K, Mixed-*). Each needs its own
  pre-registration before any call.

## Objects (pinned, checked before the first call)

| Object | Pin |
|---|---|
| SmolSwarm GGUF | `HuggingFaceSwarms/SmolSwarm-9B-GGUF`, rev `610fb7db8056e97f54ee9ade9e97d038504cda4b` (lastModified 2026-12-17T16:01:30Z), file `SmolSwarm-9B-Q4_K_M.gguf`, **5 680 522 464 bytes** (HEAD Content-Length, read 11:36Z), **sha256 `325e01002d8832098c6ef927afe2831ef1dc217112c166993389a0975ed84a10`** (published in the repo README; the file's ETag is `78eff31ba853c262bb5237cc43936de8b7462055f839fa2ffe735340b195310b`). Downloaded to `.tmp/s6/smolswarm/SmolSwarm-9B-Q4_K_M.gguf`; size and sha256 are compared to these two values before the first call — a mismatch stops the arm |
| Source checkpoint (reference only, not downloaded) | `HuggingFaceSwarms/SmolSwarm-9B` rev `b1806ca30730ab7103f9f7b78767d674b42a9b75` (the GGUF repo's conversion source); `config.json`: `Qwen3_5ForConditionalGeneration`, 32 blocks (24 linear-attention + 8 full-attention), vocab 248 320 |
| llama-server build | pass 3's release `b13526` CUDA 12.4 binaries, `.tmp/llamacpp-b13526-cuda/llama-server.exe` (same file, same directory as pass 3; `llama-server.exe --version` re-read before the run) |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py`, 26 437 bytes, sha256 `258f443b01f206a083814c0a8d728c6b402a0cc5880da30e8d7e46c2524083a2` (same pin as passes 3 and 4) |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5` (same pin as passes 2, 3 and 4), 40 tasks |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, arm B through the pass-1 loopback proxy adding the key in process (`127.0.0.1:5032`, scratch script `.tmp/s6/mellum_proxy_c105.py`) |

Card (read 11:34Z): NVIDIA GeForce RTX 3080 Ti Laptop GPU, 16 384 MiB. A size or sha256 mismatch stops
the arm before any call.

## Arms

- **B — Mellum as served** (first, ≈ 20 s, before any cut): pass-1 proxy, same pack, `--thinking off
  --max-tokens 400 --strip-thinking`.
- **A — SmolSwarm-9B Q4_K_M on GPU**, started after `docker stop po2026-mellum-awq`:
  `llama-server.exe -m .tmp/s6/smolswarm/SmolSwarm-9B-Q4_K_M.gguf -ngl 99 -c 8192 --jinja
  --reasoning off --temp 1.0 --top-p 1.0 --top-k 40 --min-p 0.0 --host 127.0.0.1 --port 5031
  --alias smolswarm-q4` run from `.tmp/llamacpp-b13526-cuda/`; health probe, 8-token smoke, then the
  bench with `--url http://127.0.0.1:5031 --model smolswarm-q4 --thinking off --max-tokens 400
  --strip-thinking`.
- Order: B, then the window (stop, A smoke, A full run), then `docker start` and `/health` 200.

## The window (announced before the stop)

- Announcement on `global`, cross-posted to workspace vllm: start time, expected length ≈ 5 min, relay =
  none (the only caller measured is this lane; the hub path `mellum@po2026-mellum-awq` is a secondary
  endpoint with no role and no cascade step — `docs/seats/po2026-local-model.md`).
- Stop/start: `docker stop po2026-mellum-awq` / `docker start po2026-mellum-awq`.
- The window opens only if, after the stop, the card shows ≥ 15 000 MiB free and host free RAM
  ≥ 2.5 GiB; else `docker start` at once and the pass is reported « window not opened ».
- End of the window: whatever the outcome of arm A, `docker start` as soon as llama-server is stopped or
  on any stop condition below; `/health` 200 and the vigie VERT are the end-of-window proof.

## Limits written in advance

- Calls: 2 × (40 + 1) = 82, all local. No external model API, no judge model. Reads of the Hub API
  (metadata, README, HEAD of the file) are not model calls.
- Downloads: `SmolSwarm-9B-Q4_K_M.gguf`, 5 680 522 464 bytes (5.29 GiB) to `.tmp/s6/smolswarm/`. No
  other download: no new llama.cpp build, no imatrix, no calibration data.
- Disk policy in force since 23/12 09:25Z (ai-01:Maintenance): work allowed at ≥ 100 GB free. D:
  190.69 Gio free at 11:34Z, ≈ 185.4 Gio expected after the download.
- Time: the cut ≤ 10 min; the whole pass ≤ 30 min (download excluded; it runs in the background before
  the window).
- Disk: two bench result files under `myia_vllm/_logs/` (git-ignored, under 1 MiB).

## Stop conditions

1. During arm A: free RAM < 2 GiB, or the card loses the model, or the embeddings vigie degrades → stop
   llama-server, `docker start po2026-mellum-awq`, write it. A stopped arm is « not readable » and not
   ranked.
2. The `b13526` build cannot load the file (unsupported architecture, OOM at load) → same end of
   window, arm A « not readable », no substitute build in this pass.
3. Never: touch a container other than `po2026-mellum-awq`, or a disk space that is not this lane's
   scratch.
4. Readings (free RAM, commit, card, D:) before the stop, after the stop, after the run, after the
   restart; vigie after the restart.

## Reading rule (fixed before the first call)

- Per arm L = ok/40; A against B: |LA − LB| ≤ 2 → « at parity on this pack »; LA − LB ≥ 3 → « above »;
  LB − LA ≥ 3 → « below ».
- An arm with at least one failed call or at least 5 truncated answers is « not readable » as it stands.
- The result is reported to the three-seat bench and to the user registry. Adoption (keeping the best of
  the candidates) is a separate announced step — serving on the card, hub entry — not decided by this
  bench.

## Outcome

Filled after the play — a « Pass 5 » section in `NOTES.md`.
