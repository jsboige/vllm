# Alpie Seed Q4_K_M on the seat real-task bench — pre-registration 2: second CPU pass (po-2026)

Registered at 2026-12-20T06:26Z (seat clock read before writing, 06:25:04Z), lane `myia-po-2026:Embeddings`,
before any model call of this pass. It follows `PREREGISTRATION.md` of this folder: pass 1 (c105,
04:08Z → 04:29Z) left arm A « not readable as it stands » — two calls ended on the bench script's fixed
HTTP client timeout (120 s) under CPU-only inference — so its result was not ranked (`NOTES.md`).

## Why a second pass

The user mandate (18/12) asks for a measured result; pass 1 produced none that can be read. The cause is a
harness limit (the client timeout), not a model answer. The registry entry of the lane (Q-P2026-5, reposted
04:37Z) already says that a second CPU pass with a longer client timeout needs a new pre-registration: this
document is that pre-registration.

## What changes against pass 1 — and what does not

- **Changes**
  1. HTTP client timeout of the bench calls: 120 s → **900 s**, for **both** arms (same client setting on
     both sides of the comparison). It is applied by `myia_vllm/scripts/testing/real_task_bench_timeout_driver.py`,
     which loads the bench script as a module and replaces its `chat` in process; the bench script itself is
     not modified (sha256 pinned below).
  2. Two launch preconditions on memory (below), derived from the readings of pass 1.
- **Unchanged**: the objects and their pins, the server flags of arm A, the loopback proxy of arm B, the
  regime (`--thinking off --max-tokens 400 --strip-thinking`, temperature 0.0, one pass of the 40 tasks per
  arm), the smoke call of 8 tokens before each arm, the mechanical oracles, the reading rule, the stop
  conditions. MiniCPM5 is still not run (« not measured »).
- No throughput reading: the CPU latencies of arm A are not compared with the GPU-served arm B.

## Objects (pinned, checked before the first call)

| Object | Pin |
|---|---|
| Alpie Seed text tower | `169Pi/Alpie_Seed_GGUF`, revision `e6a11c808ddcd6efcc7a9c1206c739b1a377b808`, file `alpie_seed-text-q4_k_m.gguf`, 5 629 111 232 bytes, sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` (already on disk, not downloaded again) |
| Runtime | llama.cpp `b13526` (2026-12-19T22:41:55Z), CPU binaries already extracted from `llama-b13526-bin-win-cpu-x64.zip`, sha256 `143ba3c139075cff930f65b2a8a042e4fdfbb1494df7d594e785d2d8a5477be2` |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py`, sha256 `60a51cb31f4c0bfa62d19ccd324e34ff470ab9462a77530e8cff9c659c509641` (same file at `75f341bb04` and at `63b5c379a3`) |
| Driver | `myia_vllm/scripts/testing/real_task_bench_timeout_driver.py`, 2 241 bytes, sha256 `c02868617f9a36fb7c0c546098f5987247a0c00d3938f82a5555e46da363b1f2`; prints the effective timeout and the bench script's sha256 as its first output line |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5`, format `voltron-real-task-pack` v1, 40 tasks — err-classify 12, num-fidelity 10, fail-extract 12, cfg-diff 6 |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, container started 2026-12-14T02:17:40Z |

A size or sha256 mismatch stops the arm before any call.

Note added on 2026-12-23, after the review of PR #910 (no call made under this pass; the registered
text above and below is unchanged):

1. The pins of the bench script and of the pack are the sizes and sha256 of a **CRLF checkout** (Windows,
   `core.autocrlf=true`). The same files as stored in git (LF): bench script 26 394 bytes, sha256
   `7cfc744ccaa0ebe804538a8ae705087fa1e2fdf67c4ea741f1d31ae8b79979fb`; pack 104 255 bytes, sha256
   `f1dc3424f93e7da4104d3d2f0a8e656c2ad6e2982c40c0369ec4648d0cbc0d4f`.
2. `main` changed the bench script on 22 December (`9391ccd8ab`: the first of two definitions of
   `extract_json_obj` removed, 14 lines). As stored in git that file is 25 898 bytes, sha256
   `fdaad9b05cf68a4ed57ce64f0296d784119ceb535c5a7f49d2e42c444396501d` (CRLF checkout: 26 437 bytes,
   sha256 `258f443b01f206a083814c0a8d728c6b402a0cc5880da30e8d7e46c2524083a2`): it is not the pinned
   script, so a checkout of `main` stops pass 2 at its first check. Pass 2 therefore runs from commit
   `fe4b61e568`, the commit of the pins above. If it is ever run from another commit, a dated line with
   the new pin is written here before the run.

## Arms

- **A — Alpie Seed Q4_K_M, CPU only**: `llama-server` with `-ngl 0 -t 8 -c 8192 --jinja`, loopback `127.0.0.1:5031`
  (8 threads = 40 % of the 20 logical processors of the host, i7-12700H).
- **B — Mellum as served**, reached through the loopback proxy that adds the key in process (`127.0.0.1:5032`).
- Arm B is run first (≈ 20 s), arm A second (≈ 25 to 40 minutes on the processor).

## Launch conditions (read on the seat, written before any start)

1. Before the launch: total processor **below 90 %**; Mellum queue **empty** (0 running / 0 waiting);
   **no `lean` process** (another lane's bounded build); **free memory at least 12,1 GiB**; **commit at most 78 %**.
   The two memory figures come from pass 1: 13,87 GiB free and commit 76,3 % before its launch, 5,82 GiB free
   at its last in-run reading (the pass took 8,05 GiB; the stop floor is 4 GiB), and the pass adds about six
   points of commit (the project's heavy-work threshold is 85 %).
2. If one of these figures is not met at the launch reading of a cycle: **nothing is started**; the pass is
   written « paused, to be re-read at the next fire ». No partial pass, and the figures above are not
   adjusted to fit a reading.
3. D: is not a condition of this pass: nothing is downloaded, the weights and the binaries are on disk.

## Limits written in advance

- Calls: 40 + 1 per arm (82), all local. No download, no external model API, no hub, no judge model.
- Disk: the two bench result files (under `myia_vllm/_logs/`, git-ignored, under 1 MiB).
- Time: at most 45 minutes of processor for arm A; the driver's timeout (900 s) bounds one call.

## Stop conditions

1. During: the embeddings vigie or Mellum degrades, or free memory falls under 4 GiB → stop `llama-server`,
   write it. A stopped pass is not noted; it would be replayed in full under a new pre-registration.
2. Never: stop, restart or reconfigure Mellum; touch a container, or a disk space that is not this lane's
   scratch. The freeze of 17/12 13:49Z (no window that cuts a service) applies.
3. Readings of the seat (processor, memory, Mellum queue) are taken before the launch, in the middle of the
   run and after the stop; the vigie is run after the stop.

## Reading rule (fixed before the first call)

- Per arm, L = ok/40.
- Arm A against arm B: \|LA − LB\| ≤ 2 → « at parity on this pack »; LA − LB ≥ 3 → « above »; LB − LA ≥ 3 →
  « below ». One pass per arm: a repeat is not measured, so a difference of one or two tasks is not read as a
  ranking.
- An arm with at least one failed call or at least 5 truncated answers is « not readable » as it stands; the
  cause is written and the result is not ranked.
- Pass 2 is the measured CPU comparison of this seat. Pass 1 stays reported as « not readable »; none of its
  calls is reused or carried over.
- If arm A is again « not readable » under this pass, the CPU comparison is written « not measurable on this
  seat with this bench as it stands » and the CPU line is closed: no third pass without a new user decision
  (Q-P2026-5).
- This bench decides no adoption: it returns a measured result to the three-seat bench. The GPU measure and
  the vision projector wait for a Mellum window (Q-P2026-5 (a)).

## Outcome

Filled after the play — a « Pass 2 » section in `NOTES.md`.
