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

**Prod (since 2026-12-21 02:30:00Z)**: **Muse Glimmer 1.5 30B** — `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM` (revision `27363bc1`, dense 30B: 13 full-attention + 39 sliding-window layers, KV fp8, bf16 on the sliding layers), TP=2 on GPUs 0/1, port `:5002`, **in-house image `vllm-openai-muse15-test:tiers-v1`** (vLLM 0.35.0rc1.dev928 + the author's patches + the lane's KV-tier patches; recipe `myia_vllm/_iteration_log/muse_glimmer_15_eval/tiers_image/`; upstream support `vllm#75696` merged 21/12 00:31:57Z, first nightly carrying it built 07:11Z — see (4)), profile `medium-muse-glimmer-15.yml`, gpu-util **0.90** (`GPU_UTIL_MUSE15`), `max-num-seqs 32`, 262K context, **KV tiers ON** (RAM 32 GiB + fs `TouchOnHitFsTier`, private `/dev/shm` 40g), **`reasoning_effort=medium` by default** (per call: `chat_template_kwargs`), **text only — image requests are refused (400)**, served names `qwen4-35b-a3b` + aliases `qwen3.6-35b-a3b`, `swift-1.5-27b`, `muse-glimmer-15-30b`. At 0.90: KV **3 114 999 tokens** per card (55 552 blocks, 11.02 GiB; 11.88 × 262 144; 2.6× Qwen4's pool, 14× one card), VRAM under load 21 925-22 396 / 20 768-21 110 MiB (02:48-13:45Z) ⇒ **GPU 0 margin ≈ 2.55 GiB** (2 612-2 617 MiB of 24 564: 21 947-21 952 / 20 768-20 774 at 02:48-05:45Z; 22 257 / 21 110 at 07:50Z; 22 389 / 21 110 at 11:45Z; 22 396 / 21 110 at 13:45Z ⇒ ≈ 2.1 GiB). **GPU 2 belongs to CoursIA.** Gates after any boot: `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py` (9 gates, exit 0/1/2).

**Armed rollback = Qwen4-35B-A3B** (prod 2026-12-13 → 2026-12-21): `medium-qwen4-35b-a3b.yml`, upstream image `vllm/vllm-openai:nightly-5a571ad7`, gpu-util 0.86 (`GPU_UTIL_QWEN4`, never above), no KV tier, KV 1 187 246 tokens, GPU 0 margin ≈ 1.3 GiB — one command: `bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply` (dry without `--apply`; ≈ 5 min cut). Second line: `medium-swift15-27b-fstier.yml` + overlay image `vllm-openai-v0340-fsadmit:v1` (Swift-1.5-Qwen3.8-27B, gpu-util 0.71, tiers GPU→RAM (32 GiB)→fs); then `medium-qwen36-stock-tq.yml`.

**Measured on Muse at TP=2 under live fleet traffic (floors, 2026-12-21 03:07-03:14Z)**: single stream 27.6 tok/s (1k) / 16.2 (8k), **199.3 tok/s aggregate at N=16** (4-6 foreign requests running), prefix cache TTFT 3.92 s → 0.27 s, long context 23.6K and 59.8K tokens 3/3, tools + Rust 14/14, prefix hit 94.8 % over 40 min, 0 preemption. **Without traffic on one card (GPU 2)**: 46.7 tok/s single, 425.5 at N=16 (364.7 with the tiers), capabilities 34/34 effective; on short portage items `medium` costs ×2.2 tokens and ×2.2 time vs Qwen4 at equal pass rate (×1.5 at `low`). **Not measured**: throughput at TP=2 without traffic, behaviour over hours, token efficiency on real nb_coder grains. Detail: `myia_vllm/_iteration_log/muse_glimmer_15_eval/` (`RESULTS_20261220.md`, `ROUND2_20261221.md`). **Qwen4 reference (2026-12-13/14)**: 55.5-74.9 tok/s single, 526.9 tok/s at N=16, capabilities 33/34 (`qwen4_35b_a3b_prep/`).

**Rejected after measurement — do not re-test without new evidence** (detail: iteration logs, archive, memory fiches): Genesis, TurboQuant k8v4 (−33 % N=1), the whole spec-dec family (**CLOSE 0/5**: DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP −36 % single stream), K2-Horizon, Inkling 2 Mini, the Qwen4 quants `derikn` / `nokeepai` NVFP4 / Nanbeige / SenseNova (triage 2026-12-13), the DFlash drafter **with the KV tiers** (49-60 tok/s single stream instead of 158.8 without tiers, 2026-12-21, cause not established).

**Open / on user GO**: (1) **C: cleanup (≥ 130 GB)** so the fs tier gets a cap above 0 — C: has 360 GiB free of 3 723 GiB at 14:10Z (9.7 %; +34.9 GiB on 21/12 by removing two re-downloadable Inkling 2 Mini snapshots under `C:\vllm_models`) and the pruner's reserve is 12 % (≈ 447 GiB), so it empties the fs tier every 30 min; (2) drafter DFlash for Muse (`VLLM_SPEC_CONFIG_MUSE15`: ×3.40 single stream without tiers, GPU pool ÷ 3.55, slower with tiers — measure before enabling); (3) Swift-Qwen4: a first vLLM-native AWQ appeared 21/12 (`Michael6789/Swift-Qwen4-35B-A3B-AWQ-W4A16-GS128`, 63.7 GB, stock image — bench candidate #1, § Upstream watch) ahead of the NVFP4 (`IteraCompute`, 43.64 GiB); neither measured here; next candidate (user 20/12: Muse first, then Swift), TP=2 = prod window; (4) the upstream image of Muse — support merged 21/12 00:31:57Z (`db427dc2d09f`); **first nightly carrying it: `vllm/vllm-openai:nightly-5abeebdb5b18…` built 07:11Z** (`compare` ahead_by 18) — would lift the text-only limit (the served snapshot holds the vision tower): **GPU-2 window asked from CoursIA 08:13Z**, compare before any prod change. **Upstream watch**: closed list of 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json`) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), run at each surveillance cycle; a `WAKE` is qualified before any decision, `--write-baseline` only after action, on a branch + PR; 2nd closed watch list `myia_vllm/configs/muse_glimmer_upstream_watch.json` (6 artefacts, same script with `--manifest`; `vllm-75696` **merged 2026-12-21T00:31:57Z** (`db427dc2d09f`); first nightly carrying it built 07:11Z (`nightly-5abeebdb5b18…`) → compare it with the in-house image — the served snapshot holds the vision tower, so « text only » is a limit of the in-house image), memory fiche `project-muse-glimmer-15-eval`.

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
# Start Muse Glimmer 1.5 30B (GPUs 0,1, port 5002)
docker compose -f myia_vllm/configs/docker/profiles/medium-muse-glimmer-15.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-muse-glimmer-15
python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py      # 9 gates after any boot

# Rollback to Qwen4-35B-A3B (armed): dry by default, --apply swaps the stacks (same port/keys/aliases)
bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply
```

A prod restart or rollback is a **user GO + a window announced on the `global` dashboard beforehand** (checklist `.claude/commands/vllm-surveillance.md`). Tests, benchmarks (GLM A/B, Qwen3.5, grid search) and legacy profiles: archive § Common Commands.

## Architecture

- **Images**: Muse (prod) runs the in-house `vllm-openai-muse15-test:tiers-v1`; the Qwen4 rollback runs the official `vllm/vllm-openai:nightly-5a571ad7` directly; the Swift rollback needs the overlay `vllm-openai-v0340-fsadmit:v1`; GLM-4.7-Flash (legacy) needed `Dockerfile.glm-flash`.
- **GPUs 0,1** (faster PCIe bus) → `medium-muse-glimmer-15` on `:5002`; the rollbacks `medium-qwen4-35b-a3b` and `medium-swift15-27b` use the same port, keys and aliases. **GPU 2 is reserved for CoursIA** training jobs (freed 2026-05-01; 78 MiB driver baseline when idle).
- **Elsewhere**: `embeddings-qwen3-4b-awq` on po-2023 GPU 0, port 8005, public `embeddings.myia.io` (runbook `myia_vllm/docs/embeddings-po2026-runbook.md`, seat doc `myia_vllm/docs/seats/po2023-embeddings.md`; its liveness guard runs from `D:\Production\Embeddings\bin\`, never from the worktree); Kokoro TTS on po-2023 (`https://tts.myia.io/kokoro/v1`, sleep mode). Other seats: [`myia_vllm/docs/seats/`](myia_vllm/docs/seats/). Retired profiles that shared GPUs 0,1 or GPU 2 (Qwen3.6 MoE, OmniCoder, ZwZ, GLM, Qwen3.5): archive § GPU Assignment.

### Environment Variables

Configuration via `myia_vllm/.env` (not tracked) based on `.env.example`: `HUGGING_FACE_HUB_TOKEN` (required for model downloads), `VLLM_API_KEY_*` (API keys per service), `VLLM_MODEL_QWEN36_MOE`, `VLLM_PORT_GLM` (medium port, default 5002, shared by all medium profiles), `VLLM_MODEL_ZWZ`. Knobs of the Muse profile: `GPU_UTIL_MUSE15` (0.90), `MAX_MODEL_LEN_MUSE15`, `MAX_SEQS_MUSE15`, `KV_OFFLOAD_GB_MUSE15` (32), `VLLM_IMAGE_MUSE15`, `MYIA_FS_ADMIT_MIN_HITS` (2), `KV_FS_TIER_PATH`; unset by default: `VLLM_SPEC_CONFIG_MUSE15`, `CUDAGRAPH_CONFIG_MUSE15`. Knobs of the Qwen4 profile: `GPU_UTIL_QWEN4`, `KV_DTYPE_QWEN4`.

## Critical Configuration Notes

1. **Scheduler admission: keep the vLLM default `scheduler_reserve_full_isl=True`** (no `--no-scheduler-reserve-full-isl`). Disabled, a ~200K request is admitted on its first 8192-token chunk and the engine regulates by preemption (66 preemptions/66 min, decode < 1 tok/s, 2026-10-24).
2. **CUDA graphs (PIECEWISE) work at 0.85-0.88 gpu-memory-utilization**; Marlin MoE needs 852-994 MiB of variable temporaries, so headroom on GPU 0 matters more than the last tokens of KV (vLLM #27951). **Do NOT use `--enforce-eager`** (3-4x slower: 12 vs 45 tok/s decode). **Never raise `GPU_UTIL_QWEN4` above 0.86** (GPU 0 margin ≈ 1.3 GiB): a new value is an announced window on user GO.
3. **MLA backends on RTX 4090 don't support FP8 KV cache** — `--kv-cache-dtype auto`; TRITON_MLA is the only working MLA backend on SM89 (GLM-era rule).
4. **Parsers**: the Muse profile serves `--tool-call-parser muse_glimmer --reasoning-parser muse_glimmer` and sets `--default-chat-template-kwargs '{"reasoning_effort":"medium"}'`; Qwen4 used `qwen4` + `qwen4`; earlier models used `qwen3_coder` + `qwen3` (Qwen3.5) and `glm47`/`glm45` (GLM). **A server default is proven on the RENDERED prompt** (`/tokenize` without kwargs == the explicit setting; the chat route uses the same renderer), never on generated text — the engine is not batch-invariant. **Use `--dtype auto`** on Qwen4 (`--dtype half` breaks the BF16 vision encoder).
5. **Speculative decoding is CLOSE 0/5 here**: every method measured lost aggregate throughput under load; DSpark needs UVA, absent under WSL2; TQ × MTP degenerates silently (#53180). A "0 % acceptance at 4-bit" reading must dump the MTP `fc` stats before blaming 4-bit capacity (silent zero-initialisation, upstream #59040). Detail: archive § note 4.
6. **Credentials in `.env` were compromised** - Regenerate HuggingFace token and API keys before production deployment.
7. **Muse KV accounting**: the engine's "GPU KV cache size" (3 114 999 tokens at TP=2) is real — per request it reserves, per card, 3 328 B/token for the 13 full-attention layers (fp8, full length) plus ≈ 124 MB for the 39 sliding-window layers (bf16, bounded); "KB per token" is NOT a constant for this model and "available KV memory ÷ tokens" overstates the cost ×3. Prefill is dense-model slow (47.6K tokens in 21 s on one card): while a big prompt is prefilling, each decoding request advances one token per step ⇒ a watchdog `fail 1/2` during a big prompt is expected.

## Exploitation — detail on demand

Sampling and OWUI wrappers, the logging middleware (disabled in prod: −40-65 % throughput), the sk-agent MCP server: [`sampling-middleware-sk-agent.md`](myia_vllm/docs/history/sampling-middleware-sk-agent.md).

## Current State (21 Dec 23:37 local = 22:37Z UTC)

This section was rewritten for the 21:45Z cycle; the previous snapshot (cycle 19:45Z) is verbatim in [`current-state-history.md`](myia_vllm/docs/history/current-state-history.md), last block. Per-cycle readings, the #29181 post-mortem, the first self-sourced Rust lot and the upstream watch: `myia_vllm/_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md` (§ « Cycle de surveillance 21:45Z »).

**Prod (22:33Z, 20 h 02 under Muse)**: health 200 (4.6 ms), `RC=0`, `StartedAt=2026-12-21T02:30:17Z`, engine log 5 000 lines / 0 OOM, 3 containers Up 20 h, `/dev/shm` private 33G/40G (81 %), watchdog v6.3 (2 208 lines, 2 194 `OK`; the same 6 `fail 1/2`, none since 17:55:33Z), pruner age 11 min, tier fs 0.1 GB, cap 0 (C: 9.7 %), guest **55.1 GB free**. **VRAM GPU 0/1/2 = 22 412 / 21 110 / 389 MiB** ⇒ **GPU 0 margin ≈ 2.10 GiB** (2 152 of 24 564); band: 21 925-21 952 / 20 768-20 774 MiB (02:48-05:45Z), 22 257 (07:50Z), 22 383 (09:45Z), 22 389 (11:45Z), 22 396 (13:45Z), 22 411 (18:38Z), 22 243 (19:46Z), 22 383 (21:46Z), 22 412 (22:33Z). **Prefix hit 97.55 %** (755 435 366 queries; 736 186 560 device + 716 832 host + 0 disk), **0 preemption**, 6 800 135 tokens generated, 8 764 requests finished (stop 6 506 / length 2 258 / error 0; +914 since 19:47Z), running 1 / waiting 0. Host 22:33Z: commit 75.0 % (287.8/383.5 GB, free 95.8 GB); C: 360 GiB free of 3 723 (9.7 %); D: 230G of 932; G: 342G of 3 723; nbaudit ok 22:17:22Z (1 planned, 1 published); organ exit 2 (overdue 55 / waiting 12 / repaired 1 362, 103/103).

**Conveyor** (harness = `jsboige/jsboige-mcp-servers`): tree **`harness-d420c512`** (scheduler pids 109632 + 41696 since 15:57:04Z, re-read 22:35Z). **`NBCODER_THINKING_TOKEN_BUDGET` UNSET** — Qwen4 rollback ⇒ re-export 16384 in the launcher + restart. Queue 117 lines at 22:35:50Z, feeder alive. Grains at 22:35:50Z: failed 65 / done 47 / withdrawn 2 / **running 1 / pending 4**. **"failed" is not a failure count**. **#29181** `CSP-03-Advanced-Rust` ended `gates-failed:rust-conformance` at 21:24:40Z after 3 h 01 and 86.3 M prompt tokens: 4 cells (41, 54, 59, 64) on `rust-conformance`; not re-offered (`retry 3`), cause not established — cells 41/54 (statistics) to read on the source next cycle (tolerance rows vs a real divergence), 59/64 look like a count/label divergence (operator cells). **#32522** (19:43Z) `verify-reject`: needs an operator `revise_from` with explicit Rust restoration. Lessons unchanged: a fresh-build re-offer of a creation grain must carry `source_nb`; a target already on `main` should end in a terminal "delivered elsewhere" state (ms#2316 — read asked to CoursIA at 22:29Z).

**Self-sourced Rust supply (CoursIA decision c0395, 21/12 22:03Z)**: new Rust leaves are self-sourced, 10 per lot, each with an opened + claimed child issue; order Compression → GameTheory → Search → Planners → CSP, then the ML series; the moving series (Lean → Mathématiques, Physique) are excluded; #32375/#32417 dropped from the gisement. **Lot n°1 = CoursIA#33483**, leaves **#33484-#33493** (Compression-02, Compression-06c; GameTheory-03, 04c, 04g, 06i, 15f; Search-08, 12a, 13a): blank specs `[SPEC-DRAFT]`, `## Tolerances` duration rows where the source times (Compression-02 cell 23; Search-08 cells 10/33/55). Measured: 100 candidates without a Rust twin (Compression 12, GameTheory 24, Search 53, Planners 9, CSP 2); lot n°1 = deterministic + no external engine library; Planners / CSP-06 = lot n°2. First grain **#33484 launched 22:35:23Z** (capacity gate green); one launch every 5 min, ramp 8. **Trap**: `nb_coder_reserve.target_of` reads the FIRST full `MyIA.AI.Notebooks/…-Rust.ipynb` path of a leaf body as its target — never cite another Rust twin by its full path above the target line (#33485, fixed).

**PRs (CoursIA)**: 9 open, heads unchanged, none merged since 18:00Z — #33349 `clean`; #33163, #33101 (aligned on `main` at 18:04Z / 18:12Z); #32815, #32833, #32892, #32903, #33087, #33407 (repo validation PASS 18:45Z). The Hermes reserves on #32815, #32892, #32903, #33087 go to the deputy `myia-po-2025:CoursIA-2` (CoursIA, 22:03Z): merges follow at green. An open-PR listing caps at 100 results — read the lane's PRs by number.

**ms#2079 (condenser silence)**: triaged 18:23Z (comment 7922274977) — threshold **183 500 tokens** (0.70 × 262 144), compared on an estimate of the thread's messages (chars ÷ 4); below it the designed observable is silence. Open residue: one conversation (#32800) reached 204 402 engine prompt tokens without a trigger line. Next: a harness PR (one INFO line per check, the pin, an explicit `trigger_tokens` behind a measured A/B). **Hermes note (19:02Z, reported)**: the solution-leak organ's LOW class « leaky-stub » needs a commented definition (`def`/`class`…), not an expression — blind spot to qualify (the organ was not found under that name in `harness-d420c512`), then a harness ask.

**Upstream watch**: Qwen4 — 2 sliding lists frozen again after qualification (**no trigger**: MLX Apple formats, `qwen4-det-gt1` without architecture, `Strix-Overlays` config 404), FROZEN 4 keys on 2 artefacts (21:54Z), control pass **30 SAME exit 0**. Muse — 10 SAME; no new nightly beyond `nightly-5abeebdb5b18…` (07:11Z); the GPU-2 slot DM is unanswered. An `ASK-USER` entry that leaves the live view is re-posted as soon as the collector reads « journal » (done at 22:28Z).

**Push lesson (CoursIA)**: `D:/CoursIA` has 34 260 `.pack` files (≈ 26 GB); its stock `pre-push` hook (`git lfs pre-push`) takes minutes to > 900 s and the driver's `_push_branch` timeout is 900 s (`nb_coder_driver.py` `PUSH_TIMEOUT_S`). Since ms#2315 (deployed in d420c512) the driver skips the stock hook when the push carries no LFS path — proven by the #32800 revision push (17:03Z, 707.8 s). A branch must still sit on origin at the driver's final HEAD before its `git push` starts; ms#2312 (env-configurable timeout, retry `--no-verify` before the ls-remote verdict) stays open.

**Open points of the Qwen4 era** (detail: history snapshot): six WEDGEs on Qwen4 (14/12 ×2 → 20/12 20:01:15Z); any GPU-2 window is announced « prod à risque », watchdog log + `StartedAt` read before writing « prod untouched »; after a Windows restart the prod does not come back on its own (bind mounts in WSL Ubuntu) — Maintenance Q110 of 13:14Z on `global`.

**Tiers** (Muse prod): RAM 32 GiB + fs `TouchOnHitFsTier` (`MYIA_FS_ADMIT_MIN_HITS=2`); fs tier 0.1 GB stored with cap 0 (C: under its 12 % reserve ≈ 447 GiB — Q106: ≈ 86 GiB still missing). Never `pin=1` with offload.

**Registre ASK-USER**: 7 open — Q106, Q105, Q104, Q101, Q100, Q99, Q94; entry `ai01-vllm-askuser-20261221T2230Z` (re-posted after the condensation of 21:04Z; collector 22:28Z: live).

**Cycle clock**: cron `7721d1e4` (« Every 2 hours at :17 », local time) is shifted by the scheduler and fires at **:45** — 21:45:24Z this cycle; next fire 00:45 local on 22/12 = **23:45Z**. (The 19:45Z `[DONE]` announced 20:45Z: wrong.)

**Coordination** (21:45Z cycle): dashboards re-read 21:56Z (sub-agent) — nothing addressed to the lane; inbox: two messages addressed to `myia-ai-01:vllm`, both read, answered and marked read (the CoursIA decision c0395; the Hermes C5 report on Actuariat-03 — the Actuariat-01 C# dossier is not promised: campaign 17073 is outside the nbaudit series). The CoursIA GPU-2 slot DM `msg-20261221T081300-hx9e58` is unanswered.

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai) · [Qwen4-35B-A3B QAT-HAWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen4-35B-A3B-QAT-HAWQ) · [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
