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

**On standby, on user GO**: phase 2 = KV offload tiers for Qwen4 (while prod runs the upstream image, the fs admission filter and the fork's race fix are **out of service**); window for an "optimised" finetune (`AdrienBrault/ThinkingCap-Qwen4-35B-A3B-NVFP4A16-4o6-FP8-15-24`, throughput on SM89 not measured). **Upstream watch**: closed list of 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json`) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), run at each surveillance cycle; a `WAKE` is qualified before any decision, `--write-baseline` only after action, on a branch + PR. **Candidat upgrade Qwen4 (user 18/12)**: Muse Glimmer 1.5 30B (`meta-models/Muse-Glimmer-1.5-30B-INT4` / `-NVFP4`, Apache 2.0, dense 30B + ViT) -- to be tested as soon as vLLM 1.5 support lands (vllm#75696, draft 18/12); 2nd closed watch list `myia_vllm/configs/muse_glimmer_upstream_watch.json` (6 artefacts, same script with `--manifest`; `WAKE vllm-75696` = trigger), memory fiche `project-muse-glimmer-15-eval`.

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

## Current State (2026-12-19, 15:31Z)

Slimmed on 2026-12-19 (hand-over suggestion): the full narrative of 18/12 lives verbatim in [`current-state-history.md`](myia_vllm/docs/history/current-state-history.md) (last block), the cycle detail in `myia_vllm/_iteration_log/nbcoder_wave12_rust_supply/NOTES.md` (one § per cycle) and the dashboard `[DONE]` posts.

**Prod**: `myia_vllm-medium-qwen4-35b-a3b` on `:5002`, health 200 (3.1 ms, 15:31Z 19/12), `RestartCount=0`, `StartedAt` **2026-12-17T08:20:32Z** (6th Qwen4 boot, after the fourth WEDGE), 0 OOM on the 5000-line segment; watchdog **v6.3** (once its banner has rotated out of the 4000-line segment, read the version in the **sidecar's** `Config.Cmd` — `myia_vllm-watchdog-qwen4-35b-a3b`, not the engine's), 4000/4000 `OK`, no wedge since 17/12 08:23Z (≈ 55 h); 3 containers Up; GPU 0 / 1 / 2 = 23 760 / 22 926 / 5 173 MiB (GPU 2 = CoursIA; proposed alert threshold for GPU 0: 24 100); prefix hit **91.25 %** since boot, 11 preemptions (flat), KV 27.6 %. **Counters reset at every boot**; canonical prefix ratio = Σ `prompt_tokens_cached_by_source_total{device,host,disk,p2p}` / `prefix_cache_queries_total` (`prefix_cache_hits_total` counts the device alone). Sidecars: the watchdog and `myia_vllm-wedge-telemetry-qwen4` (per-GPU `mem` = `memory.used` MiB, PR #874).

**Open points**: (a) **four WEDGEs** — 14/12 ×2 (gpu-util 0.88, GPU 0 at 24 024-24 041 MiB), 17/12 04:38Z (ended by Docker's restart policy) and 08:16Z (ended by watchdog v6.3); same signature (`shm_broadcast … 60 seconds`, TP worker mute, 0 OOM); the VRAM ↔ wedge link is **supposed, not established** (memory fiche `project-qwen4-wedge-20261214`, Q104). The watchdog v6.2 was blind above 2³¹ cumulative prompt tokens (≈ 65 h after a boot) — fixed by PR #869 (v6.3, deployed 2026-12-17 05:08:49Z on the sidecar only). (b) **After a Windows restart the prod does not come back on its own** (its bind mounts live in the WSL Ubuntu distribution) — checklist §5septies. (c) Incident of 2026-12-12 closed: a download mounted as `//wsl.localhost/Ubuntu/…` wrote 35.2 GiB into the VM's RAM; the downloader carries a fail-closed guard (`.tmp/qwen4_w5/dl_guard.sh`). Unavailability windows: archive § Current State (11 up to 14/12) + the two WEDGEs of 17/12.

**Tiers**: none in phase 1. The pruner `fstier-prune.timer` (WSL Ubuntu, 30 min) still empties the former fs tier (`cap 0` while C: is under its 12 % reserve — expected). The RAM 32 GiB + fs tiers remain those of the Swift rollback — **never `pin=1` with offload**; to be redesigned for Qwen4 in phase 2.

**Host and disks** are measured at each surveillance cycle (thresholds: 85 % commit for heavy work, 90 % for the conveyor door); readings live in the dashboard `[DONE]` posts. 15:31Z 19/12: commit 270.1/383.5 GB = 70.4 %; C: 342 GB free (91 % used); D: 124 GB free; G: probe OK. The host processor saturation of 17/12 is mitigated (kernel handshake wait 180 s).

**nb_coder conveyor** (harness = `jsboige/jsboige-mcp-servers`, never this repo): the **scheduler runs on `harness-4de92e41`** since **11:41:46Z 19/12** (tree `D:/Production/nbcoder/harness-4de92e41` = 3dd91205 + ms#2270 + ms#2272, both squash-merged by the CoursIA coordinator into the integration branch `ai01-vllm/nbcoder-prod-20261217`; tree `47725d1c` = tree of the reviewed head `61870e4a`, whose full-tree suite is 1 failed / 2552 passed / 3 errors = the 4 known seat artefacts; launched by the keeper `vllm-nbcoder-keepalive` through `launch_nbcoder_20261219_4de92e41_seat3.sh`, `--seat-cap 3`); rollback = keeper LAUNCHER back on `launch_nbcoder_20261219_3dd91205_seat3.sh` (backup `keepalive_nbcoder.sh.pre-4de92e41`). Parameters: thinking budget 16384, `--revise-max-tokens 0`, kernel wait 180 s, launch-gap 300 s. **State 15:3xZ 19/12**: grains failed 64 / done 40 / withdrawn 2 / running 1 (#33025, SW-02); queue 105 lines. **c0381**: #32555, #32558, #32571 are approved but blocked by reds inherited from `main` — `check-nav-chain` flags the `main` orphans 02e/13h on any PR touching `GameTheory/README.md` (fix = CoursIA#32855, CI green, unreviewed) and the #31204 paths blind spot (`test_check_double_use_biochem.py`, from `540ec567`); refresh the three by merging `main` as soon as #32855 lands (observer armed). Merged 19/12 10:13-10:24Z by the coordinator: #32923, #32956, #32961, #32966. Open CoursIA PRs delivered 18-19/12: #32875, #32892, #32903 (Hermes reserve, **the CoursIA deputy handles them — not this lane**), #32881, #32888, #32893, #32925, **#32927 (H.1 path 1 delivered 19/12 14:36Z by an operator revision of grain #32924: real JVM via `j4rs =0.25.3`, Zulu 17 + 42 Tweety jars, `SimplePlReasoner` called, cells 5/7/9/12 identical to Python, 15 gates green, verify approve; README conflict resolved by merging `main` (`514d0215`, fast-forward push, no force); body addendum + PR comment 7869021341 + coordinator message; awaits the lift of the H.1 reserve)**, #32977 (Planners-03), #32990 (SL-02); #32780 / #32833 wait for CoursIA#32855. A red `PR gate` reading `DWELL` is a 120-min timer on the head, not a defect. **Post-delivery revision** (`--revise-from` + `--operator-cells`, `--revise-rounds 0`, `--max-stage 5`) is the path to correct delivered cells while `jupyter-papermill` is off (Q105). **Harness**: ms#2281 merged (`88793dbc`, 11:54:56Z 19/12; `not-applicable` = start, like `green`; po-2028 told, its redeploy is its own gesture); **ms#2283** (ms#2118: the revision window is shared across a cell's outputs) and **ms#2284** (ms#2279: Rust build tranches get the evcxr keep-definitions rule + an inventory of items already defined; the run record gains `rust_redeclaration`, measured 55.9-83.3 % of lines already seen on 5 delivered notebooks) — both open on `main`, full suites = the 4 known seat artefacts, review asked from the coordinator; after merge, redeploying the conveyor tree is a separate announced gesture. **CoursIA claim guard**: only its ISSUE leg has a REST fallback; the PR-open and IMPLICIT legs go through GraphQL (`gh repo view` + `_gh_graphql`), so the user's GraphQL wall defers revisions — options (a) REST fallback / (b) status quo / (c) other sent to CoursIA, (a) recommended. **Supply**: lot CoursIA#32845 (station 4 SymbolicAI); std pages left: SL-01 (paused, size: proxy 46 962 vs SL-02 37 169 → final ≈ 76 K for a 64 K guard), SW-02 published as **CoursIA#33025** (key-scoped comparator, 10 strict + 1 declared gap + 4 invariants; queued 13:27:41Z; kit family `SemanticWeb`); the other SW pages need RDF crates — CoursIA already ships SW Rust twins on `oxrdf`/`oxttl`/`oxigraph` (SW-03, 03b, 08, 10, 11, 13, 14), so the next lever is a kit able to verify `:dep` pages (triage in flight). `nb_coder_reserve.py` 09:5xZ: pool_a = [29181] (contested, never re-feed), pool_b = 46 folds (Origami + lots #32227/#32237, complete). Kit `D:/Production/nbcoder/rust_std_st4/` (publish with `pub/publish.py <Famille> --only <clé>`), at most 2 open undelivered specs. Detail: NOTES § « 19/12 09:56Z → 11:5xZ », memory fiches `project-nbcoder-station4-argumentation`, `project-nbcoder-reseal-content-base`.

**Standing lessons (conveyor)**: launch order = state-dict insertion order · the harness CI never runs on a PR whose base is not `main` — the local suite on a **full-tree** extraction is the evidence · never judge a conveyor worktree stale from `git status` alone, read `state.json` pids first · **queue-edit rule: validate the candidate line with the target tree's `load_queue` on a COPY before touching the live queue** · a grain PR's branch goes stale against `main` within hours — refresh by merging `main`, never force-push · a README Rust link goes in the "Notebook" column of the page's own row (`[Python] · [C#] · [Rust]`), never in the parent row's "Suite" column (Hermes P2 on #32881, #32888, #32893) · **the `rust-conformance` gate compares ALL output streams, stderr included, in output order** (`_outputs_text`); the kit's oracle and `@@ATTENDUS@@` are stdout-only — a page with committed stderr needs those lines in its spec, and the Rust cell must emit them (`eprintln!`) before its first `println!` (#32937, 19/12). **a `done` grain is never relaunched by changing its queue line**: withdraw the line, wait for the `withdrawn` reload, re-add it (`requeued`) · **before a post-delivery revision, the conveyor repo's local `refs/heads/<branch>` must equal the live PR head** (`refused-pr-revision-local-branch-mismatch` otherwise, after the whole model run): fast-forward it with `git update-ref <ref> <new> <old>` when it is an ancestor · the local evcxr kernel prints no `unused`/`dead_code` warnings · **`revise_from` points to a stable copy (`issue-N.oprev-<date>.json`), never to `issue-N.json`**: every run, even a deferred one, overwrites `issue-N.json` with its own record (19/12, #32924). Never re-feed #32375, #32417, #32539, #32540, #32559, #32560, #32119, #32174, #32284; nor #32531 (po-2027:CoursIA), nor #29181 (contested). Still held: #32644, #32656, #32577 (operator stock). Reds measured on CoursIA `main` itself (not ours): `check-nav-chain` (Rust twins 02e/13h), `Scripts Tests (CPU)`.

**Registre ASK-USER** (the lane's entry on the `global` dashboard is the only list that counts): 7 open — Q105 (`jupyter-papermill` off, `[DEGRADED]` since 18/12 18:18Z, deadline passed, organ rang 04:22Z, 0 `papermill_mcp` process at 09:42Z; new fact: targeted cell edits by `metadata.coursia.id` need roo-extensions#5528 even once reactivated), Q104, Q102, Q101, Q100, Q99 (block `92.184.113.x`; new address `.200` at 11:35-11:36Z, same key `be312daf7c1c`, ≈ 5 h cadence), Q94. Re-posted on change, or when the collector reads it « journal » (last re-post 19/12 15:4xZ, condensation of the `global` had archived it).

**Upstream watch** (15:31Z 19/12): Qwen4 — 2 WAKE qualified (`hf-quants-base`: a 3-bit oQ3e repo of 30.9 GB and two repos without config; `hf-finetunes-base`: one unquantised 113.7 GB finetune), no AWQ / W4A16 → no bench trigger; baseline rewritten (4 FROZEN keys = the 2 qualified artefacts), control pass exit 0. Muse Glimmer watch — 6 SAME (`vllm-75696` still open).

**Rules of gesture**: probe `127.0.0.1`, never `localhost` · `docker logs --tail` only (`--since` is unreliable) · announce any engine window on `global` **beforehand** · `gh` over REST, `gh api user` checked before each write · never `--enforce-eager` · do not raise `GPU_UTIL_QWEN4` (0.86; GPU 0 margin ≈ 1.3 GiB) · **a mount into Ubuntu uses the backslash form** (`'\\wsl.localhost\Ubuntu\…'`) + a `/proc/mounts` check (`/dev/sde … ext4`) before any write; `//wsl.localhost/…` writes into the VM's RAM.

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai) · [Qwen4-35B-A3B QAT-HAWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen4-35B-A3B-QAT-HAWQ) · [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
