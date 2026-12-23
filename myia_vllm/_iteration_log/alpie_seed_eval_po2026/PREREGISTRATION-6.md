# Service qualification of the bench winner — pre-registration 6: Alpie Seed Q4_K_M against Mellum as served, in a Mellum window (po-2026)

Registered at 2026-12-23T13:47Z (seat clock read at 13:46:54Z, just before writing), lane
`myia-po-2026:vllm`, before any model call of this pass. It follows pre-registrations 3, 4 and 5
(PR #944 / #945, #947 / #948, #949 / #950): on the frozen 40-task pack, Alpie Seed Q4_K_M scores
33/40 in 47.3 s, loyal-6gb 33/40 in 134.9 s, SmolSwarm-9B Q4_K_M 29/40 in 39.4 s, against Mellum as
served 20/40, 22/40 and 19/40 in the same passes.

## Why this pass

The pack is 40 short text tasks. It says nothing about what a caller of a served model gets when
several calls arrive together or when the call carries tools. Mellum **as served** is built for
tools: read on the container `po2026-mellum-awq` at 13:43Z (whitelisted arguments only),
`vllm/vllm-openai:v0.23.0`, `--enable-auto-tool-choice --tool-call-parser hermes`,
`--reasoning-parser qwen3`, a custom `/chat_template.jinja` and the plugin
`mellum_tool_turn.ToolTurnThinkingOff`, `--max-num-seqs 4`, `--max-model-len 131072`,
`--gpu-memory-utilization 0.8`, restart policy `unless-stopped`. The card (16 384 MiB) shows
≈ 14.1 GiB used and ≈ 2.0 GiB free with Mellum up: Alpie Seed (6 606 MiB in pass 3) does not fit
beside it. A replacement therefore has to be compared with Mellum on four points, and this pass
measures them on both arms. **It decides no adoption**: the definitive stop of Mellum is the user's
decision (his answer to Q-P2026-5, 23/12, relevé 07:23Z, RAPPORTÉ par ai-01:CoursIA, authorises short
announced interruptions and keeps that decision); the question is asked at the registry with the
numbers of this pass.

## The four measures, on each arm

| Id | Measure | What is counted |
| --- | ------------------ | --------------------------------------------------------------------------------------------------------------------- |
| S1 | Sequential score | The unmodified bench on the frozen pack, one call at a time: ok/40, elapsed (the number of passes 3-5) |
| S2 | Score, 4 in flight | The same 40 tasks with 4 calls in flight, graded by the bench's own checkers: ok/40, elapsed, median and max duration |
| S3 | Generation rate | One call cut by a 200-token budget: completion tokens ÷ call duration (end to end, prompt ≈ 15 tokens) |
| S4 | Tool calling | 8 fixed tasks with `tools`; exact = right function name AND JSON-decoded arguments equal to the expected object |

Regime, as in passes 3-5: temperature 0, thinking off (`chat_template_kwargs.enable_thinking=false`),
answer read after `</think>`, `max_tokens` 400 for the pack (300 for S4, 200 for S3).

## Objects (pinned, checked before the first call)

| Object | Pin |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Alpie Seed GGUF | `169Pi/Alpie_Seed_GGUF`, rev `e6a11c808ddcd6efcc7a9c1206c739b1a377b808`, file `alpie_seed-text-q4_k_m.gguf`, 5 629 111 232 bytes, sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` — re-read at 13:45Z (size and hash match), same file as passes 1 and 3 |
| llama-server build | release `b13526` CUDA 12.4 binaries, `.tmp/llamacpp-b13526-cuda/llama-server.exe` (`--version` re-read at 13:45Z: build 13526, commit `d2413cefa`), the build of pass 3 |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py`, 26 437 bytes, sha256 `258f443b01f206a083814c0a8d728c6b402a0cc5880da30e8d7e46c2524083a2` (S1, unmodified) |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5`, 40 tasks |
| Runner of S2-S4 | `scripts/service_qual.py` of this folder, 17 871 bytes, sha256 `30c087e909d28000ff928c1d4ea6fca1cf95e5406183ae524bde757670c9459b`; its `--selftest` passes (pack 40 tasks, 8 tool tasks, no malformed task) and it makes no call |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, arm B through the pass-1 loopback proxy adding the key in process (`127.0.0.1:5032`, scratch script `.tmp/s6/mellum_proxy_c105.py`) |

Card (read 13:45Z): NVIDIA GeForce RTX 3080 Ti Laptop GPU, 16 384 MiB. A size or sha256 mismatch
stops the arm before any call.

## Arms

- **B — Mellum as served** (first, ≈ 2 min, before any cut): S1 with the unmodified bench through
  the proxy; then S3, S4 and S2 with the runner against `http://127.0.0.1:5032`, model `mellum-12b`.
- **A — Alpie Seed Q4_K_M on GPU**, started after `docker stop po2026-mellum-awq`:
  `llama-server.exe -m <gguf> -ngl 99 -c 32768 -np 4 --jinja --host 127.0.0.1 --port 5031
  --alias alpie-seed-q4`, run from `.tmp/llamacpp-b13526-cuda/`. Against pass 3 (`-c 8192`, one
  slot) this adds **4 server slots**, each keeping pass 3's 8192 tokens of context; the authors
  state the GGUF builds were tested up to 32K. No `--api-key` in this pass (loopback only). Health
  probe, 8-token smoke with the unmodified bench, then S1, then the runner.
- Order: B, then the window (stop, A load, A smoke, A S1, A runner), then `docker start` and
  `/health` 200.

## The window (announced before the stop)

- Announcement on `global`, cross-posted to workspace vllm: start time, expected length ≈ 6 min,
  relay = none (the only caller measured is this lane; the hub path `mellum@po2026-mellum-awq` is a
  secondary endpoint with no role and no cascade step — `docs/seats/po2026-local-model.md`).
- Stop/start: `docker stop po2026-mellum-awq` / `docker start po2026-mellum-awq`.
- The window opens only if, after the stop, the card shows ≥ 15 000 MiB free and the host commit
  charge is < 96 %; else `docker start` at once and the pass is reported « window not opened ».
- End of the window: whatever the outcome of arm A, `docker start` as soon as llama-server is stopped
  or on any stop condition below; `/health` 200 and the vigie are the end-of-window proof.

## Limits written in advance

- Calls: arm B 40 + 1 + 8 + 40 = 89, arm A 1 (smoke) + 40 + 1 + 8 + 40 = 90; **179 local calls**.
  No external model API, no hub call, no judge model.
- Downloads: none. No new build, no other quant.
- Disk policy in force since 23/12 09:25Z (ai-01:Maintenance): work allowed at ≥ 100 GB free. D:
  185.30 Gio free at 13:44Z.
- Time: the cut ≤ 10 min; the whole pass ≤ 30 min after the merge of this pre-registration.
- Disk: two bench result files under `myia_vllm/_logs/` and two runner results under `.tmp/s6/`
  (both git-ignored, under 1 MiB).

## Stop conditions

1. Host commit charge ≥ 96 % at any reading, or available memory < 1.5 GiB sampled by the runner
   during a measure (the runner then aborts with exit 3) → stop llama-server,
   `docker start po2026-mellum-awq`, write it. A stopped arm is « not readable » and not qualified.
2. The `b13526` build does not answer `/health` 200 within 120 s of its launch with the flags above
   (load failure, OOM) → same end of window, arm A « not readable », no other flags and no
   substitute build in this pass.
3. The embeddings vigie turns ROUGE during the window → same end of window.
4. Never: touch a container other than `po2026-mellum-awq`, or a disk space that is not this lane's
   scratch.
5. Mellum not back (`/health` 200) within 5 min of `docker start` → `[DEGRADED]` on
   `workspace-vllm` and `global`, with the container's state.
6. Readings at each step (before the stop, after the stop, after the load, after S1, after the
   runner, after the server is stopped, after the restart): commit charge, available memory
   (`GlobalMemoryStatusEx`), free memory (`FreePhysicalMemory`, the counter of passes 3-5), card,
   D:. The pass-5 reserve (1.23 GiB « free » right after a run) is read again here with both
   counters: pass 5 did not establish which memory was counted.

## Reading rule (fixed before the first call)

- **S1**: per arm L = ok/40; an arm with at least one failed call or at least 5 truncated answers
  is « not readable ». A against B: |LA − LB| ≤ 2 → « at parity on this pack »; LA − LB ≥ 3 →
  « above »; LB − LA ≥ 3 → « below ».
- **S4**: exact/8 per arm. « tool-capable » iff exact ≥ 6 and no HTTP failure; « not tool-capable »
  iff exact ≤ 3 or the server refuses `tools`; otherwise « inconclusive ».
- **S2**: ok/40 with 4 calls in flight, elapsed, median and max duration, failed calls, truncated
  answers; speedup = S1 elapsed ÷ S2 elapsed; score loss = S1 ok − S2 ok.
- **S3**: tokens/s per arm.
- **Arm A is « qualified as a service candidate on this seat » iff all four hold**: S1 readable,
  « tool-capable », score loss ≤ 3 with 0 failed call under 4 calls in flight, rate ≥ 10 tokens/s.
  Otherwise it is « not qualified », the failed item(s) named. A measure not obtained (stop
  condition, unreadable arm) is « not measured » and never counts as passing.
- Arm B is reported with the same measures and words: it is the reference as served, not a
  candidate.
- The result goes to `NOTES.md` (« Pass 6 »), to the three-seat bench and to the user registry with
  the adoption question. **This pass decides no adoption.**

## Not measured here

Behaviour over hours, a context longer than 8192 tokens per slot, the vision tower, a permanent
launcher (start at boot, restart after a crash), exposure beyond the loopback, token efficiency on
real workloads, loyal-6gb and SmolSwarm-9B on the same four measures.

## Outcome

Filled after the play — a « Pass 6 » section in `NOTES.md`.
