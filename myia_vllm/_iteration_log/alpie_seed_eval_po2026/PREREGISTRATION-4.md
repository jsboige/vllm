# Alpie Seed Q4_K_M on the seat real-task bench — pre-registration 4: loyal-6gb pass in a Mellum window (po-2026)

Registered at 2026-12-23T10:09Z (seat clock read at 10:08:49Z, just before writing), lane `myia-po-2026:vllm`,
before any model call of this pass. It follows `PREREGISTRATION.md` (pass 1), `PREREGISTRATION-2.md`
(pass 2, CPU, never launched) and `PREREGISTRATION-3.md` (pass 3, Alpie Seed on GPU, played 08:30–08:40Z:
33/40 against Mellum 20/40, PR #944 / #945). The user answered Q-P2026-5 on 23/12 (relevé 07:23Z, RAPPORTÉ
par ai-01:CoursIA, DM `msg-20261223T073048-ukzsdv`): stop Mellum to measure loyal-6gb, Alpie Seed and
SmolSwarm-9B, and keep the best; a short interruption announced in advance no longer needs his accord.
This pass is the measure of **loyal-6gb**, the second candidate.

## What changes against pass 3 — and what does not

- **Changes**
  1. Arm A is **loyal-6gb** (`LoyalAI/loyal-6gb`, a 26.90B ternary TQ1_0 GGUF on Qwen3.8-27B), served by
     a llama.cpp build that applies the author's load-time transform: base commit `1f1e6cb2…` +
     `runtime/llama-cpp-explicit-post.patch`, `-DGGML_CUDA=ON`. The repository states that this patch and
     that base commit are required (« the file stores its ternary weights in a rotated basis »).
  2. The server runs **in WSL Ubuntu 24.04** (built there: cmake + nvidia-cuda-toolkit 12.0 + g++-12; the
     card is visible to WSL: `nvidia-smi -L` shows the RTX 3080 Ti), loopback forwarded to Windows; the
     pass-3 arm A ran a Windows `llama-server.exe`. The build ran in a bounded scope (`systemd-run
     --scope -p MemoryMax=10G`).
  3. Server flags follow the model card's recommended serving settings: `--temp 1.0 --top-p 0.95 --top-k 20
     --min-p 0 --presence-penalty 1.5 --flash-attn on --jinja --reasoning-format deepseek --gpu-layers 99
     --ctx-size 8192` (ctx reduced from the card's 262 144 to 8192 as in pass 3), `--alias loyal-6gb`,
     `--host 0.0.0.0 --port 5031`.
- **Unchanged**: the bench script and the pack (same pins as pass 3), the regime (`--thinking off
  --max-tokens 400 --strip-thinking`, temperature 0.0 client-side, one pass of the 40 tasks per arm), the
  smoke call of 8 tokens before each arm, the mechanical oracles, the reading rule, the stop conditions
  and the shape of the Mellum window (arm B first, announced cut, arm A, `docker start`, `/health` 200).
- **Not measured here**: SmolSwarm-9B (BF16, 17.56 GiB, larger than the card: needs a quantisation step),
  the vision tower, throughput under concurrency, tool calls. Each of those needs its own pre-registration
  before any call.

## Objects (pinned, checked before the first call)

| Object | Pin |
|---|---|
| loyal-6gb GGUF | `LoyalAI/loyal-6gb`, rev `5a1e0aadca6e25468146e0ef18e1f191102de693`, `loyal-6gb.gguf`, 6 163 839 520 bytes, sha256 `fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079` (published in the repo's `SHA256SUMS`) — downloaded to `.tmp/s6/loyal-6gb/loyal-6gb.gguf`, re-hashed 10:53Z: equal; re-hashed again before the call |
| llama.cpp source | `ggml-org/llama.cpp` at commit `1f1e6cb26a478c772d8d1c1d456f62ecd1a3be6c` (`runtime/llama-cpp-base-commit.txt` of the repo), cloned in WSL to `/root/loyal-build/llama.cpp` |
| Patch | `runtime/llama-cpp-explicit-post.patch` of `LoyalAI/loyal-6gb`, 16 336 bytes, sha256 `ca5c760cb0879a83279f9d0675892b1b8b9e0f7b62a736bb960a87f8784c39b6` (local copy `.tmp/s6/loyal-meta/`), applies cleanly (`git apply --check` passed) |
| Build | WSL Ubuntu 24.04.3, `nvidia-cuda-toolkit` 12.0.140~12.0.1-4build4 (`nvcc` 12.0), `g++-12` 12.4.0-2ubuntu1~24.04.2; `cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-12 -DCMAKE_CUDA_ARCHITECTURES=86 -DCMAKE_BUILD_TYPE=Release`; `cmake --build build -j 10 --target llama-server`, built 10:08Z; `llama-server` sha256 `2bd7f7cad0e484810bf92ab573e514811eb9c4724dce5a52798f3909e906a4c3`; `libllama.so` sha256 `e61b5f535eb4cfd43ed5009cd47ee27a01e33340739cbdfe63128f5e4949464e`; version `1.1.0-dev (build 12886, commit 1f1e6cb26)` |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py`, 26 437 bytes, sha256 `258f443b01f206a083814c0a8d728c6b402a0cc5880da30e8d7e46c2524083a2` (same pin as pass 3) |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5` (same pin as pass 2 and 3), 40 tasks |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, arm B through the pass-1 loopback proxy adding the key in process (`127.0.0.1:5032`, scratch script `.tmp/s6/mellum_proxy_c105.py`) |

Card (read 10:08Z): NVIDIA GeForce RTX 3080 Ti Laptop GPU, 16 384 MiB, driver 621.47. A size or sha256
mismatch stops the arm before any call.

## Arms

- **B — Mellum as served** (first, ≈ 40 s, before any cut): pass-1 proxy, same pack,
  `--thinking off --max-tokens 400 --strip-thinking`.
- **A — loyal-6gb on GPU**, started after `docker stop po2026-mellum-awq`:
  `llama-server -m /mnt/d/Dev/vllm/.tmp/s6/loyal-6gb/loyal-6gb.gguf --alias loyal-6gb --ctx-size 8192
  --gpu-layers 99 --flash-attn on --jinja --reasoning-format deepseek --temp 1.0 --top-p 0.95 --top-k 20
  --min-p 0 --presence-penalty 1.5 --host 0.0.0.0 --port 5031` run in WSL from
  `/root/loyal-build/llama.cpp/build/bin`; bench with `--thinking off --max-tokens 400 --strip-thinking`.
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

- Calls: 2 × (40 + 1) = 82, all local. No external model API, no judge model.
- Downloads: `loyal-6gb.gguf`, 6 163 839 520 bytes (5.74 GiB) to `.tmp/s6/loyal-6gb/`; llama.cpp source at
  the base commit; the CUDA toolchain in WSL (`nvidia-cuda-toolkit`, `g++-12`). D: 198.5 Gio free at
  10:08Z; the disk policy in force since 23/12 09:25Z (ai-01:Maintenance) allows work at ≥ 100 GB free.
- Time: the cut ≤ 10 min; the whole pass ≤ 30 min.
- Disk: two bench result files under `myia_vllm/_logs/` (git-ignored, under 1 MiB).

## Stop conditions

1. During arm A: free RAM < 2 GiB, or the card loses the model, or the embeddings vigie degrades → stop
   llama-server, `docker start po2026-mellum-awq`, write it. A stopped arm is « not readable » and not
   ranked.
2. Never: touch a container other than `po2026-mellum-awq`, or a disk space that is not this lane's
   scratch.
3. Readings (free RAM, commit, card, D:) before the stop, after the stop, after the run, after the
   restart; vigie after the restart.

## Reading rule (fixed before the first call)

- Per arm L = ok/40; A against B: |LA − LB| ≤ 2 → « at parity on this pack »; LA − LB ≥ 3 → « above »;
  LB − LA ≥ 3 → « below ».
- An arm with at least one failed call or at least 5 truncated answers is « not readable » as it stands.
- The result is reported to the three-seat bench and to the user registry. Adoption (keeping the best of
  the candidates) is a separate announced step — serving on the card, hub entry — not decided by this
  bench.

## Outcome

Filled after the play — a « Pass 4 » section in `NOTES.md`.
