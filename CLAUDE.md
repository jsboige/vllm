# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**Kept short on purpose (slimmed 2026-12-15, user request): rules, commands and current numbers only.** Dated detail (measurements, incidents, rejected options, history) lives behind the pointers below, first of all in the verbatim archive of the pre-slimming text: [`claude-md-archive-20261215.md`](myia_vllm/docs/history/claude-md-archive-20261215.md) ("archive § …" below).

**Before editing anything under `vllm/`, `csrc/`, `tests/` or `rust/`, read [`AGENTS.md`](AGENTS.md) first** — upstream design principles, core-file list, contribution policy, commands. Its import (`@AGENTS.md`) was dropped from this file on 2026-12-15 to save context at each cycle; restore that one line if core work becomes routine.

## Self-Maintenance Instructions

**You MUST keep this file and your memory (`MEMORY.md`) up to date as you work.** Do not wait for the user to ask:
- After a significant task (optimization, config change, benchmark): update the relevant sections, the performance numbers and "Current State".
- Record what you tested and rejected (with reasons) so you don't repeat failed experiments.
- Before ending a session, verify both files reflect the current state of the project.
- Keep this file short: a dated fact goes to the detail docs first (iteration log, `myia_vllm/docs/history/`, the archive); this file keeps the rule, the current numbers and the pointer.

## Project Overview

Fork vLLM + `myia_vllm/` : self-hosted LLM serving on **3× RTX 4090** (72 GB VRAM), OpenAI-compatible API behind the proxy `*.text-generation-webui.myia.io`.

**Prod (since 2026-12-13 23:05:36Z)**: **Qwen4-35B-A3B** — `cyankiwi/Qwen4-35B-A3B-QAT-HAWQ` (W4A16, KV fp8, revision `dce1f6df`), TP=2 on GPUs 0/1, port `:5002`, **upstream image `vllm/vllm-openai:nightly-5a571ad7`** (0.35.0rc1.dev892, **no in-house parts**), profile `medium-qwen4-35b-a3b.yml`, gpu-util **0.86** (`GPU_UTIL_QWEN4`; lowered 2026-12-14 on user GO, was 0.88), `max-num-seqs 32`, 262K context, class T3 (`--engram-config.disk_offload false` + `VLLM_WSL2_ENABLE_PIN_MEMORY=1`, PLE table pinned in host RAM ≈ 32 GiB), **phase 1 = no KV offload tier**, served names `qwen4-35b-a3b` + aliases `qwen3.6-35b-a3b` and `swift-1.5-27b`. At 0.86: KV **1 187 246 tokens**, VRAM cold 22 483 / 21 694 MiB, steady 23 207-23 223 / 22 406-22 418 MiB ⇒ **GPU 0 margin ≈ 1.3 GiB**. **GPU 2 belongs to CoursIA.**

**Armed rollback = the previous prod**: `medium-swift15-27b-fstier.yml` + overlay image `vllm-openai-v0340-fsadmit:v1` (Swift-1.5-Qwen3.8-27B W4A16-AWQ + KV NVFP4, gpu-util 0.71, tiers GPU→RAM (32 GiB)→fs, fs admission filter `MYIA_FS_ADMIT_MIN_HITS=2`); second line `medium-qwen36-stock-tq.yml`.

**Measured on Qwen4 (2026-12-13/14)**: ×1.63 vs Swift in single request, ×1.54-1.56 at N=16; 55.5-74.9 tok/s single stream, **526.9 tok/s aggregate at N=16**; prefix cache ×5.4 on TTFT; capabilities **33/34**. **Not measured on prod**: behaviour over hours, vision, KV NVFP4. Detail: `myia_vllm/_iteration_log/qwen4_35b_a3b_prep/` (`NOTES.md`, `BENCH_20261214.md`).

**Rejected after measurement — do not re-test without new evidence** (detail: iteration logs, archive, memory fiches): Genesis, TurboQuant k8v4 (−33 % N=1), the whole spec-dec family (**CLOSE 0/5**: DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP −36 % single stream), K2-Horizon, Inkling 2 Mini, the Qwen4 quants `derikn` / `nokeepai` NVFP4 / Nanbeige / SenseNova (triage 2026-12-13).

**On standby, on user GO**: phase 2 = KV offload tiers for Qwen4 (while prod runs the upstream image, the fs admission filter and the fork's race fix are **out of service**); window for an "optimised" finetune (`AdrienBrault/ThinkingCap-Qwen4-35B-A3B-NVFP4A16-4o6-FP8-15-24`, throughput on SM89 not measured). **Upstream watch**: closed list of 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json`) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), run at each surveillance cycle; a `WAKE` is qualified before any decision, `--write-baseline` only after action, on a branch + PR.

History: [`project-overview-history.md`](myia_vllm/docs/history/project-overview-history.md) · [`current-state-history.md`](myia_vllm/docs/history/current-state-history.md) · [`legacy-models.md`](myia_vllm/docs/history/legacy-models.md) (retired models; also archive § Modèles archivés).

## Key Directories

```
myia_vllm/                    # PRIMARY - all customizations live here
├── configs/docker/           # Docker configs
│   ├── profiles/             # Docker-compose deployment profiles
│   └── Dockerfile.glm-flash  # Custom image for GLM-4.7-Flash
├── scripts/                  # PowerShell & Python deployment scripts
│   ├── quantization/         # Model quantization (W4A16, FP8)
│   └── testing/              # Config validation & benchmarks
├── docs/                     # Documentation (missions, guides)
├── qwen3_benchmark/          # Benchmarking framework
├── archives/                 # Archived legacy configurations
└── entrypoints/              # Custom tool parsers
```

## Common Commands

```powershell
# Start Qwen4-35B-A3B (GPUs 0,1, port 5002)
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen4-35b-a3b.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-qwen4-35b-a3b

# Rollback to Swift-1.5-Qwen3.8-27B (armed): swap profiles, same port/keys/aliases
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen4-35b-a3b.yml --env-file myia_vllm/.env down
docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env up -d
```

A prod restart or rollback is a **user GO + a window announced on the `global` dashboard beforehand** (checklist `.claude/commands/vllm-surveillance.md`). Tests, benchmarks (GLM A/B, Qwen3.5, grid search) and legacy profiles: archive § Common Commands.

## Architecture

- **Images**: Qwen4 runs the official `vllm/vllm-openai:nightly` image directly; the Swift rollback needs the overlay `vllm-openai-v0340-fsadmit:v1`; GLM-4.7-Flash (legacy) needed `Dockerfile.glm-flash`.
- **GPUs 0,1** (faster PCIe bus) → `medium-qwen4-35b-a3b` on `:5002`; the rollback `medium-swift15-27b` uses the same port, keys and aliases. **GPU 2 is reserved for CoursIA** training jobs (freed 2026-05-01; 78 MiB driver baseline when idle).
- **Elsewhere**: `embeddings-qwen3-4b-awq` on po-2023 GPU 0, port 8005, public `embeddings.myia.io` (runbook `myia_vllm/docs/embeddings-po2026-runbook.md`, seat doc `myia_vllm/docs/seats/po2023-embeddings.md`; its liveness guard runs from `D:\Production\Embeddings\bin\`, never from the worktree); Kokoro TTS on po-2023 (`https://tts.myia.io/kokoro/v1`, sleep mode). Other seats: [`myia_vllm/docs/seats/`](myia_vllm/docs/seats/). Retired profiles that shared GPUs 0,1 or GPU 2 (Qwen3.6 MoE, OmniCoder, ZwZ, GLM, Qwen3.5): archive § GPU Assignment.

### Environment Variables

Configuration via `myia_vllm/.env` (not tracked) based on `.env.example`: `HUGGING_FACE_HUB_TOKEN` (required for model downloads), `VLLM_API_KEY_*` (API keys per service), `VLLM_MODEL_QWEN36_MOE`, `VLLM_PORT_GLM` (medium port, default 5002, shared by all medium profiles), `VLLM_MODEL_ZWZ`. Knobs of the Qwen4 profile: `GPU_UTIL_QWEN4`, `KV_DTYPE_QWEN4`.

## Critical Configuration Notes

1. **Scheduler admission: keep the vLLM default `scheduler_reserve_full_isl=True`** (no `--no-scheduler-reserve-full-isl`). Disabled, a ~200K request is admitted on its first 8192-token chunk and the engine regulates by preemption (66 preemptions/66 min, decode < 1 tok/s, 2026-10-24).
2. **CUDA graphs (PIECEWISE) work at 0.85-0.88 gpu-memory-utilization**; Marlin MoE needs 852-994 MiB of variable temporaries, so headroom on GPU 0 matters more than the last tokens of KV (vLLM #27951). **Do NOT use `--enforce-eager`** (3-4x slower: 12 vs 45 tok/s decode). **Never raise `GPU_UTIL_QWEN4` above 0.86** (GPU 0 margin ≈ 1.3 GiB): a new value is an announced window on user GO.
3. **MLA backends on RTX 4090 don't support FP8 KV cache** — `--kv-cache-dtype auto`; TRITON_MLA is the only working MLA backend on SM89 (GLM-era rule).
4. **Parsers**: the Qwen4 profile serves `--tool-call-parser qwen4 --reasoning-parser qwen4`; earlier models used `qwen3_coder` + `qwen3` (Qwen3.5) and `glm47`/`glm45` (GLM). **Use `--dtype auto`** (`--dtype half` breaks the BF16 vision encoder).
5. **Speculative decoding is CLOSE 0/5 here**: every method measured lost aggregate throughput under load; DSpark needs UVA, absent under WSL2; TQ × MTP degenerates silently (#53180). A "0 % acceptance at 4-bit" reading must dump the MTP `fc` stats before blaming 4-bit capacity (silent zero-initialisation, upstream #59040). Detail: archive § note 4.
6. **Credentials in `.env` were compromised** - Regenerate HuggingFace token and API keys before production deployment.

## Exploitation — detail on demand

Sampling and OWUI wrappers, the logging middleware (disabled in prod: −40-65 % throughput), the sk-agent MCP server: [`sampling-middleware-sk-agent.md`](myia_vllm/docs/history/sampling-middleware-sk-agent.md).

## Current State (2026-12-18, 05:05Z)

**Prod**: `myia_vllm-medium-qwen4-35b-a3b` on `:5002`, health 200 (measured 03:33:47Z, 3.5 ms), `RestartCount=0` (reset by the restart), `StartedAt` **2026-12-17T08:20:32Z** (6th Qwen4 boot: **fourth WEDGE 17/12 08:16:47Z → ≈ 08:23:12Z**, ≈ 6 min 25 s, same `shm_broadcast` signature; **first restart by watchdog v6.3**, decided 08:18:54Z, 2 min 07 s after the generation stopped), KV 1 187 246 tokens at boot, 0 OOM; watchdog v6.3 log read at 03:33Z: 2603 `OK` lines on 2609, last signals still `WEDGE 08:16:54Z` + `RESTARTING 08:18:54Z` (the restart itself), `OK` every 30 s, no wedge since 08:23Z; prefix hit **87.6 %** since boot (03:33Z, canonical formula), 11 preemptions since boot (flat), nvidia-smi 03:33Z: GPU 0 **23 725** MiB, GPU 1 22 926 MiB (GPU 2 5 232 MiB = CoursIA) — GPU 0 back down from the 23 928 peak of 23:44Z, above the 14/12 steady band (23 207-23 223), **below the proposed 24 100 MiB alert threshold**; no wedge since 08:23Z (≈ 19 h at 03:33Z), so no sample at a wedge instant (link still supposed). **Counters reset at every boot**; canonical prefix ratio = Σ `prompt_tokens_cached_by_source_total{device,host,disk,p2p}` / `prefix_cache_queries_total` (`prefix_cache_hits_total` counts the device alone). Sidecars: `myia_vllm-watchdog-qwen4-35b-a3b`, `myia_vllm-wedge-telemetry-qwen4` (**recreated sidecar-only 2026-12-17 09:43Z**: records per-GPU `mem` = `memory.used` MiB, PR #874; engine untouched).

**Open points**: (a) **WEDGE of 2026-12-14 (×2) and 2026-12-17 (04:38Z, 08:16Z)** — on 14/12 under real fleet load GPU 0 reached 24 024-24 041 MiB and two WEDGE of the same signature came in 22 min (`shm_broadcast … 60 seconds`, TP worker mute, 0 OOM); the third came on 17/12 with no VRAM sample at that moment and was ended by Docker's own restart policy; the fourth came on 17/12 08:16Z with 4 long-context streams in flight (KV 52.9 %, no VRAM sample either) and was ended by watchdog v6.3; the VRAM ↔ wedge link is **supposed, not established** (memory fiche `project-qwen4-wedge-20261214`). The telemetry sample now carries `mem` per GPU (since 09:43Z) — no wedge since. Found with the third: **the watchdog v6.2 was blind above 2³¹ cumulative prompt tokens** (≈ 65 h after a boot; 32-bit `%d`), restarting only at the 3rd cycle — fixed by PR #869 (v6.3), deployed 2026-12-17 05:08:49Z on the sidecar only. (b) **Incident of 2026-12-12, closed** — a download mounted as `//wsl.localhost/Ubuntu/…` wrote 35.2 GiB into the VM's RAM and `earlyoom` fired 1 058 SIGTERM; the downloader now carries a fail-closed guard (`.tmp/qwen4_w5/dl_guard.sh`); detail in NOTES § « INCIDENT » du 12/12. (c) **After a Windows restart the prod does not come back on its own** (its bind mounts live in the WSL Ubuntu distribution) — checklist §5septies. The 11 unavailability windows up to 2026-12-14 are listed in archive § Current State; the 12th and 13th are the WEDGEs of 2026-12-17.

**Tiers**: none in phase 1 (Qwen4 serves without offload). The pruner `fstier-prune.timer` (WSL Ubuntu, 30 min) still empties the former fs tier. The RAM 32 GiB + fs tiers remain those of the Swift rollback — **never `pin=1` with offload**; to be redesigned for Qwen4 in phase 2.

**Host and disks** are measured at each surveillance cycle (thresholds: 85 % commit for heavy work, 90 % for the conveyor door); readings live in the dashboard `[DONE]` posts (03:50Z: commit 256.2/383.5 GB = 66.8 %, margin 127.3 GB; C: 346.5 GB free, D: 126.3 GB free = 13.6 % — back above 12 %, G: 329 GB free, probe OK; nbaudit ok 03:12Z). The host processor was saturated on 17/12 at 13:34Z, 17:36Z, 19:11Z and 19:31Z (0 % idle at 19:11Z, kernel 87 %; in Ubuntu at 19:31Z load 47 on 32 CPUs, 7.1 % idle; 137 CI runs queued at 19:19Z); a Rust kernel start went past papermill's 30 s three times under that load (#32656, a 38-min build lost; link to the saturation supposed, not established) — mitigated since 21:01:58Z: the kernel handshake wait is 180 s (see nb_coder, below). **seat-cap raised 2 → 3 at 01:01Z** (measured binding constraint at 00:50Z: 2 seats full, 8 grains pending, capacity gate green, engine at 2 running / 0 waiting; idle 24 % before the raise) — re-measure 01:34Z: 3 drivers running, 6 pending; 03:33Z: 1 running, 0 pending (supply, not capacity), gate green, engine 4 running / 0 waiting; revert to 2 on saturation signs. **D: under 12 % (disk mandate)**: answered 01:17Z with **0 worktree removed** (4 unmerged-commit worktrees kept per coordinator rectification c0371; 2 "detached" worktrees were live drivers — an inventory read before the build writes; D: consumption = the active builds themselves, −8 GB in 22 min under 3 builds; old `harness-*` trees measured tiny 61-85 MiB, not worth recycling; the `preserve-only` door has no measured coupling with the conveyor). Candidate harness PR to reduce D: load: shared `CARGO_TARGET_DIR` across conveyor worktrees. **Surveillance**: in-stack watchdog **v6.3** (since 2026-12-17 05:08Z; WEDGE = frozen counters; never restarts an engine whose counters advance or are unreadable; **read its banner at each cycle** — v6.2 was blind above 2³¹ prompt tokens) + host watchdog `Watchdog-vLLM-API` (UP, exit 0 at 03:31Z; still probing `localhost`: a DOWN may only be an IPv6/`wsl.exe` failure, never an engine verdict).

**nb_coder conveyor** (harness = `jsboige/jsboige-mcp-servers`, never this repo): production tree `D:/Production/nbcoder/harness-cd7a9498` (= e8650929 + **ms#2245**) since 00:21:53Z, launched by `launch_nbcoder_20261218_cd7a9498_seat3.sh` since 01:01Z (`--seat-cap 3`; rollback = keeper LAUNCHER back on `launch_nbcoder_20261218_cd7a9498.sh` + stop the idle scheduler before a keeper tick xx:x1:42Z). Harness lineage: `a0fca912` → **ms#2244 merged 00:01:24Z** as `2dc61025` (stage 5 hands the port to the reseal; conformance reads progress bars, boolean case, number spelling; multi-line diff ≤ 12) → **ms#2245 open**, head **`282ec8e2`** (creation ports locked to the source notebook's cell types; seat review 02:25Z COMMENTED with 5 P3 — **P3 1-3 fixed in `282ec8e2`, pushed 04:53:58Z, 75 tests pass on the extracted commit, answered on the PR 04:56:02Z**; P3-4 pre-existing, P3-5 unmeasured; merge condition unchanged = a fresh build crossing the structure gate under it — **not met**, #32519 was a stage-5-only resume). **Conveyor-delivered PRs: CoursIA#32742 (#32623, 17/12 23:54:18Z) and #32780 (#32519, 18/12 03:05:52Z)** — both open and mergeable, awaiting the coordinator's merge (CI: all green except the non-blocking naming-canon advisory and a cancelled `PR gate`). State 04:45Z: failed 65 / done 23 / withdrawn 2, **0 running, 0 pending — idle since 04:36:53Z** (#29181, the last grain of `pool_a`, ended `gates-failed:rust-conformance` after 41 min: 3 solver-trajectory cells — a tabu-search makespan of 20 against 19, two CSP solutions differing in valid assignments; 6 revision rounds took the findings from 16 to 3; the 46 remaining folds are Origami/tooling plus 3 folded pages). **Dominant failure of the Rust era = the `rust-conformance` gate (7 grains, ≈ 500 seat-min)** — strict text equality against the Python twin: Monte-Carlo values (#32595 → needs `## Tolerances` rows in the spec issue, the page author's call), a version-banner line and a one-space column (#32577), formatting whack-a-mole on ≤ 12 × 60-char windows (#32522), real port bugs (#32531; **#32656 too** — measured 18/12: the line follows numpy's unseeded RNG, not `PYTHONHASHSEED`, and the issue's spec already states the strict contract, Rust `StdRng::seed_from_u64(0)` printing the committed `-0.0556`, prototype in the issue's comments — no tolerance row to ask; in a revision the coder sees neither the clause nor the prototype); #32644 `verify-reject` ×3. **Resuming the conserved stock = operator path**: queue line `revise_from` + `operator_cells` (`{cells: [{idx, cell_type, source}]}`, 0 model rounds — the harness applies the cells, re-executes in a fresh kernel, gates and verifies); operator revisions for #32656 and #32531 in preparation, each validated by a fresh-kernel run + gate replay with a negative witness before any queue line. **Collisions with `myia-po-2026:CoursIA`** (epic #32246, 17 open PRs in 9.7 h): 4 grains lost by implicit occupation (#32611, #32511, #32523, #32522). Asked the coordinator 03:59Z (DM thread `c0370-vllm`, relayed on `global` ≈ 04:20Z): next lot or unfold Automata-01/02 ourselves; partition (default applied: no GameTheory station-3 leaf is fed); who writes the tolerance rows (still open for #32595; not needed for #32656). **WAIT_FOR coordinator → RESUME_WHEN inbox.** Queue-edit rule: **validate the candidate line with the production tree's `load_queue` on a COPY before touching the live queue** (18/12: queue invalid for ~10 s); a resumed grain carries no `source_nb`/`meta_from`. Parameters: thinking budget 16384, `--revise-max-tokens 0`, kernel wait 180 s, launch-gap 300 s. Not measured: a real grain's outcome under cd7a9498; PR/day under the type lock; host load under 3 seats. Standing lessons: launch order = state-dict insertion order (not queue-file order); the harness repo's CI never runs on a PR whose base is not `main` (local suite = the evidence); **never judge a conveyor worktree as stale from `git status` alone — read `state.json` pids first**. Never re-feed #32375, #32417, #32539, #32540, #32559, #32560, #32119, #32174, #32284. Detail: `myia_vllm/_iteration_log/nbcoder_wave12_rust_supply/NOTES.md` § « 18/12 03:34Z » (previous: § « 18/12 01:34Z »).

**Rules of gesture**: probe `127.0.0.1`, never `localhost` · `docker logs --tail` only (`--since` is unreliable) · announce any engine window on `global` **beforehand** · `gh` over REST, `gh api user` checked before each write · never `--enforce-eager` · do not raise `GPU_UTIL_QWEN4` (0.86; GPU 0 margin ≈ 1.3 GiB) · **a mount into Ubuntu uses the backslash form** (`'\\wsl.localhost\Ubuntu\…'`) + a `/proc/mounts` check (`/dev/sde … ext4`) before any write; `//wsl.localhost/…` writes into the VM's RAM.

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai) · [Qwen4-35B-A3B QAT-HAWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen4-35B-A3B-QAT-HAWQ) · [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
