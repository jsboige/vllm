# Alpie Seed Q4_K_M on the seat real-task bench — pre-registration 3: GPU pass in a Mellum window (po-2026)

Registered at 2026-12-23T08:30Z (seat clock read at 08:30:12Z, just after writing), lane `myia-po-2026:vllm`,
before any model call of this pass. It follows `PREREGISTRATION.md` (pass 1) and `PREREGISTRATION-2.md`
(pass 2, CPU, never launched: its memory gates were not met). The user answered Q-P2026-5 on 23/12
(relevé 07:23Z, RAPPORTÉ par ai-01:CoursIA, DM `msg-20261223T073048-ukzsdv`): stop Mellum to measure
loyal-6gb, Alpie Seed and SmolSwarm-9B, and keep the best; a short interruption announced in advance,
with the relay in place, no longer needs his accord. Pass 3 is the GPU measure of Alpie Seed that pass 2
announced as waiting for « a Mellum window (Q-P2026-5 (a)) ».

## What changes against pass 2 — and what does not

- **Changes**
  1. Arm A runs on the GPU: the llama.cpp **CUDA 12.4** binaries of the same release `b13526`, `-ngl 99`
     instead of `-ngl 0 -t 8`, during a short announced Mellum window (`docker stop po2026-mellum-awq` …
     `docker start po2026-mellum-awq`).
  2. No 900 s timeout driver: the bench script of `main` is run directly, so its own 120 s client
     timeout — the pass-1 regime — bounds each call.
- **Unchanged**: the objects and their pins (GGUF, bench script as on `main`, pack), the regime
  (`--thinking off --max-tokens 400 --strip-thinking`, temperature 0.0, one pass of the 40 tasks per arm),
  the smoke call of 8 tokens before each arm, the mechanical oracles, the reading rule, the stop
  conditions of the window.
- **Not measured here**: loyal-6gb (needs a patched llama.cpp build: base commit `1f1e6cb2…` and
  `runtime/llama-cpp-explicit-post.patch` of its repo, CUDA), SmolSwarm-9B (BF16, 17.56 GiB, larger than
  the card: needs a quantisation step), the vision tower, throughput under concurrency. Each of those
  needs its own pre-registration before any call.

## Objects (pinned, checked before the first call)

| Object | Pin |
|---|---|
| Alpie Seed text tower | `169Pi/Alpie_Seed_GGUF`, rev `e6a11c808ddcd6efcc7a9c1206c739b1a377b808`, `alpie_seed-text-q4_k_m.gguf`, 5 629 111 232 bytes, sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` — on disk (`.tmp/models/alpie-seed/`), re-hashed before the call |
| Runtime (GPU) | llama.cpp release `b13526`: `llama-b13526-bin-win-cuda-12.4-x64.zip`, 408 259 842 bytes, sha256 `4e184bd798f295d0616821c07d824346c5d578ecd25fe044c503f9edf53db8d4`; `cudart-llama-bin-win-cuda-12.4-x64.zip`, 391 443 627 bytes, sha256 `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6`; extracted to `.tmp/llamacpp-b13526-cuda/`, zip sha256 checked after download |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py` as in the working tree of `main` `bfd36366fa` (CRLF checkout, 26 437 bytes, sha256 `258f443b01f206a083814c0a8d728c6b402a0cc5880da30e8d7e46c2524083a2`) |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5` (same pin as pass 2), 40 tasks |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, container started 2026-12-14T02:17:40Z; arm B through the pass-1 loopback proxy adding the key in process (`127.0.0.1:5032`, scratch script `.tmp/s6/mellum_proxy_c105.py`) |

Card (read 08:30Z): NVIDIA GeForce RTX 3080 Ti Laptop GPU, 16 384 MiB, driver 621.47. A size or sha256
mismatch stops the arm before any call.

## Arms

- **B — Mellum as served** (first, ≈ 20 s, before any cut): pass-1 proxy, same pack,
  `--thinking off --max-tokens 400 --strip-thinking`.
- **A — Alpie Seed Q4_K_M on GPU**, started after `docker stop po2026-mellum-awq`:
  `llama-server.exe -m …\alpie_seed-text-q4_k_m.gguf -ngl 99 -c 8192 --jinja --host 127.0.0.1 --port 5031 -a alpie-seed-q4`
  (pass-1 flags with `-ngl 0 -t 8` → `-ngl 99`; threads left to default).
- Order: B, then the window (stop, A smoke, A full run), then `docker start` and `/health` 200.

## The window (announced before the stop)

- Announcement on `global`, cross-posted to workspace vllm: start time, expected length ≈ 4 min,
  relay = none (the only caller measured is this lane; the hub path `mellum@po2026-mellum-awq` is a
  secondary endpoint with no role and no cascade step — `docs/seats/po2026-local-model.md`).
- Stop/start: `docker stop po2026-mellum-awq` / `docker start po2026-mellum-awq` (the 06/12 window:
  GPU back to 683 MiB at once, bench 22 s, `/health` 200 2 min 55 s after the start).
- The window opens only if, after the stop, the card shows ≥ 15 000 MiB free and host free RAM
  ≥ 2,5 GiB; else `docker start` at once and the pass is reported « window not opened ».
- End of the window: whatever the outcome of arm A, `docker start` as soon as llama-server is stopped or
  on any stop condition below; `/health` 200 and the vigie VERT are the end-of-window proof.

## Limits written in advance

- Calls: 2 × (40 + 1) = 82, all local. No external model API, no judge model.
- Download: the two zips, 799 703 469 bytes (0.74 GiB), to `.tmp/` (D: 210 Gio free at 08:30Z, under
  the 12 % door: reported to po-2026:Maintenance).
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
- Pass 3 is the GPU measure of this seat; passes 1 and 2 stay as reported (pass 1 not readable, pass 2
  never launched). None of their calls is reused.
- The result is reported to the three-seat bench and to the user registry. Adoption (keeping the best of
  the candidates) is a separate announced step — serving on the card, hub entry — not decided by this
  bench.

## Outcome

Filled after the play — a « Pass 3 » section in `NOTES.md`.
