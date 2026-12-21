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

**Prod (since 2026-12-21 02:30:00Z)**: **Muse Glimmer 1.5 30B** — `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM` (revision `27363bc1`, dense 30B: 13 full-attention + 39 sliding-window layers, KV fp8, bf16 on the sliding layers), TP=2 on GPUs 0/1, port `:5002`, **in-house image `vllm-openai-muse15-test:tiers-v1`** (vLLM 0.35.0rc1.dev928 + the author's patches + the lane's KV-tier patches; recipe `myia_vllm/_iteration_log/muse_glimmer_15_eval/tiers_image/`; upstream support `vllm#75696` merged 21/12 00:31:57Z, first nightly carrying it built 07:11Z — see (4)), profile `medium-muse-glimmer-15.yml`, gpu-util **0.90** (`GPU_UTIL_MUSE15`), `max-num-seqs 32`, 262K context, **KV tiers ON** (RAM 32 GiB + fs `TouchOnHitFsTier`, private `/dev/shm` 40g), **`reasoning_effort=medium` by default** (per call: `chat_template_kwargs`), **text only — image requests are refused (400)**, served names `qwen4-35b-a3b` + aliases `qwen3.6-35b-a3b`, `swift-1.5-27b`, `muse-glimmer-15-30b`. At 0.90: KV **3 114 999 tokens** per card (55 552 blocks, 11.02 GiB; 11.88 × 262 144; 2.6× Qwen4's pool, 14× one card), VRAM under load 21 925-22 257 / 20 768-21 110 MiB (five readings, 02:48-07:50Z) ⇒ **GPU 0 margin ≈ 2.25 GiB** (21 947-21 952 / 20 768-20 774 at 02:48-05:45Z; 22 257 / 21 110 at 07:50Z). **GPU 2 belongs to CoursIA.** Gates after any boot: `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py` (9 gates, exit 0/1/2).

**Armed rollback = Qwen4-35B-A3B** (prod 2026-12-13 → 2026-12-21): `medium-qwen4-35b-a3b.yml`, upstream image `vllm/vllm-openai:nightly-5a571ad7`, gpu-util 0.86 (`GPU_UTIL_QWEN4`, never above), no KV tier, KV 1 187 246 tokens, GPU 0 margin ≈ 1.3 GiB — one command: `bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply` (dry without `--apply`; ≈ 5 min cut). Second line: `medium-swift15-27b-fstier.yml` + overlay image `vllm-openai-v0340-fsadmit:v1` (Swift-1.5-Qwen3.8-27B, gpu-util 0.71, tiers GPU→RAM (32 GiB)→fs); then `medium-qwen36-stock-tq.yml`.

**Measured on Muse at TP=2 under live fleet traffic (floors, 2026-12-21 03:07-03:14Z)**: single stream 27.6 tok/s (1k) / 16.2 (8k), **199.3 tok/s aggregate at N=16** (4-6 foreign requests running), prefix cache TTFT 3.92 s → 0.27 s, long context 23.6K and 59.8K tokens 3/3, tools + Rust 14/14, prefix hit 94.8 % over 40 min, 0 preemption. **Without traffic on one card (GPU 2)**: 46.7 tok/s single, 425.5 at N=16 (364.7 with the tiers), capabilities 34/34 effective; on short portage items `medium` costs ×2.2 tokens and ×2.2 time vs Qwen4 at equal pass rate (×1.5 at `low`). **Not measured**: throughput at TP=2 without traffic, behaviour over hours, token efficiency on real nb_coder grains. Detail: `myia_vllm/_iteration_log/muse_glimmer_15_eval/` (`RESULTS_20261220.md`, `ROUND2_20261221.md`). **Qwen4 reference (2026-12-13/14)**: 55.5-74.9 tok/s single, 526.9 tok/s at N=16, capabilities 33/34 (`qwen4_35b_a3b_prep/`).

**Rejected after measurement — do not re-test without new evidence** (detail: iteration logs, archive, memory fiches): Genesis, TurboQuant k8v4 (−33 % N=1), the whole spec-dec family (**CLOSE 0/5**: DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP −36 % single stream), K2-Horizon, Inkling 2 Mini, the Qwen4 quants `derikn` / `nokeepai` NVFP4 / Nanbeige / SenseNova (triage 2026-12-13), the DFlash drafter **with the KV tiers** (49-60 tok/s single stream instead of 158.8 without tiers, 2026-12-21, cause not established).

**Open / on user GO**: (1) **C: cleanup (≥ 130 GB)** so the fs tier gets a cap above 0 — C: has 350 GB free of 3 997 GB and the pruner's reserve is 12 % (480 GB), so it empties the fs tier every 30 min; (2) drafter DFlash for Muse (`VLLM_SPEC_CONFIG_MUSE15`: ×3.40 single stream without tiers, GPU pool ÷ 3.55, slower with tiers — measure before enabling); (3) Swift-Qwen4: a first vLLM-native AWQ appeared 21/12 (`Michael6789/Swift-Qwen4-35B-A3B-AWQ-W4A16-GS128`, 63.7 GB, stock image — bench candidate #1, § Upstream watch) ahead of the NVFP4 (`IteraCompute`, 43.64 GiB); neither measured here; next candidate (user 20/12: Muse first, then Swift), TP=2 = prod window; (4) the upstream image of Muse — support merged 21/12 00:31:57Z (`db427dc2d09f`); **first nightly carrying it: `vllm/vllm-openai:nightly-5abeebdb5b18…` built 07:11Z** (`compare` ahead_by 18) — would lift the text-only limit (the served snapshot holds the vision tower): **GPU-2 window asked from CoursIA 08:13Z**, compare before any prod change. **Upstream watch**: closed list of 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json`) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), run at each surveillance cycle; a `WAKE` is qualified before any decision, `--write-baseline` only after action, on a branch + PR; 2nd closed watch list `myia_vllm/configs/muse_glimmer_upstream_watch.json` (6 artefacts, same script with `--manifest`; `vllm-75696` **merged 2026-12-21T00:31:57Z** (`db427dc2d09f`); first nightly carrying it built 07:11Z (`nightly-5abeebdb5b18…`) → compare it with the in-house image — the served snapshot holds the vision tower, so « text only » is a limit of the in-house image), memory fiche `project-muse-glimmer-15-eval`.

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

## Current State (2026-12-21, 09:31 local = 08:31Z UTC)

This section was rewritten for the 07:45Z cycle; the previous snapshot (cycle 05:45Z, incl. the Qwen4-era WEDGE detail and the surveillance readings of 05-06Z) is verbatim in [`current-state-history.md`](myia_vllm/docs/history/current-state-history.md), last block. Per-cycle readings (RSM, organ, security §5/§5ter census, host) and the incident detail: `myia_vllm/_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md` (§ « Cycle de surveillance 07:45Z ») and the dashboard `[DONE]` posts.

**Prod (07:50Z, 5 h 20 under Muse)**: health 200 (4.7 ms), `RC=0`, `StartedAt=2026-12-21T02:30:17Z`, engine log 5 000 lines / 0 OOM, 3 containers Up, `/dev/shm` private 33G/40G, watchdog v6.3 (572 `OK`, only the 02:39:33Z `fail 1/2`), pruner age 28 min, tier 0.1 GB, cap 0 (C: 8.7 % free), guest 50.9 GB free, gates 9/9 (05:53Z). **VRAM GPU 0/1/2 = 22 257 / 21 110 / 1 555 MiB** (GPU 2 = CoursIA job) ⇒ **GPU 0 margin ≈ 2.25 GiB**; band so far 21 925-21 952 / 20 768-20 774 MiB (02:48-05:45Z) and 22 257 / 21 110 (07:50Z). **Prefix hit 97.8 %** at 07:50Z (258 938 096 queries; 253 087 296 device + 201 760 host + 0 disk), **0 preemption**, 1 450 402 tokens generated, KV max 10.4 %. Host 07:50Z: commit 74.3 % (284.8/383.5 GB), C: 325 GB, D: 255, E: 72, F: 565 (606 at 05:45Z: −41 GB in 2 h, writer not read), G: 309 probe OK; nbaudit ok 07:12:41Z; organ exit 2 (overdue 75 / waiting 12 / repaired 1317, 103/103).

**Conveyor** (harness = `jsboige/jsboige-mcp-servers`): branch `ai01-vllm/nbcoder-prod-20261217` head **`ce75bfa1`** = `9060ec5f` + ms#2295 + ms#2294 + ms#2297 + **ms#2303** (07:52:15Z) + **ms#2287** (07:52:40Z, issue body cap 65 536). **Scheduler on the independent tree `D:/Production/nbcoder/harness-ce75bfa1`** since 08:10:01Z, restarted through the keeper 08:26:47Z (pids 69232 + 60944; launcher `launch_nbcoder_20261221_ce75bfa1_seat3.sh`, backups `keepalive_nbcoder.sh.pre-ce75bfa1` and launcher `.pre-nothinkingbudget-20261221`; `warm_rust_kernel.py` + warm-up step 2b/5 in `redeploy_nbcoder_20261221.sh`, now resumable). **`NBCODER_THINKING_TOKEN_BUDGET` is UNSET** (Muse answers 400 `thinking_token_budget is set but reasoning_config is not configured` — measured 08:20Z; grains #33320/#33321 died at stage 1 on it 08:15:54Z / 08:25:19Z); Muse reasons by `reasoning_effort=medium` (server default); **rollback to Qwen4 ⇒ re-export 16384 in the launcher** + restart. Queue 112 lines, digest `d9afbdf48000` (retry 1 on #33320/#33321; backup `queue.jsonl.pre-retry1-20261221`). **#33320 relaunched 08:29:20Z, #33321 next (launch-gap 300 s; Tweety worktree re-provisioned with 42 jars + JDK after the release deleted the git-ignored assets)**; outcome + comparison vs Qwen4 (n=29: median 36.8 min, 7 calls, 493 783 prompt / 46 630 completion tokens) in the next ROUND2 section. Gate green 08:11:33Z and 08:27:49Z; yellow on Muse = queue rule (`waiting` > 0): recalibration to propose. Harness follow-ups: error-driven fallback on the 400 (retry once without the field); `NBCODER_NOTHINK_MODEL` ineffective on Muse; ms#2295 review P3s; ms#2303 P3-3; `test_nb_coder_post_delivery.py` not in `ci.yml`; other `refused-pr-revision-*` to class `run`; ms#2291.

**Open points of the Qwen4 era** (detail: history snapshot): (a) six WEDGEs on Qwen4 (14/12 ×2 → 20/12 20:01:15Z, `shm_broadcast … 60 seconds`, TP worker mute, 0 OOM); VRAM ↔ wedge link not established; the 6th coincided with the Muse drafter boot on GPU 2 ⇒ any GPU-2 window is announced « prod à risque », watchdog log + `StartedAt` read before writing « prod untouched ». (b) After a Windows restart the prod does not come back on its own (bind mounts in WSL Ubuntu) — checklist §5septies.

**Tiers** (Muse prod): RAM 32 GiB + fs `TouchOnHitFsTier` (`MYIA_FS_ADMIT_MIN_HITS=2`); 07:50Z: host tier 201 760 tokens served, fs tier 0 (wiped to cap 0 every 30 min while C: is under its 12 % reserve — Q106: ≥ 130 GB asked). Never `pin=1` with offload.

**Registre ASK-USER**: 7 open — Q106 (free ≥ 130 GB on C:), Q105 (`jupyter-papermill` off, `[DEGRADED]` since 18/12 18:18Z, ring posted 21/12 03:16:54Z), Q104 (first rollback model), Q101 (old Docker images), Q100 (Swift bench window), Q99 (`92.184.113.x`), Q94 (`193.49.65.9`). Entry `ai01-vllm-askuser-20261221T0745Z` (**ONE append**, no hand-typed `[PART n/N]` marker).

**Upstream watch** (07:54Z): Qwen4 — 28 SAME + 2 WAKE qualified → no trigger; baseline rewritten 08:07Z (FROZEN 4 keys, 2 artefacts), control pass 30 SAME exit 0. Muse — **first nightly with `db427dc2d09f`: `vllm/vllm-openai:nightly-5abeebdb5b18…`, built 2026-12-21T07:11Z** (`compare`: ahead_by 18) → **GPU-2 window asked from CoursIA** (DM `msg-20261221T081300-hx9e58`): compare it with the in-house image (vision, KV tiers overlay, KV pool, flags) before any prod change.## Related Resources

- [vLLM Documentation](https://docs.vllm.ai) · [Qwen4-35B-A3B QAT-HAWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen4-35B-A3B-QAT-HAWQ) · [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
