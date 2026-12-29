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

**Prod (since 2026-12-21 02:30:00Z)**: **Muse Glimmer 1.5 30B** — `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM` (revision `27363bc1`, dense 30B: 13 full-attention + 39 sliding-window layers, KV fp8, bf16 on the sliding layers), **PP=2 on GPUs 0/1 with the long-prefill cap (512, adaptive) since 23 Dec 09:30:11Z** (TP=2 before; **on GPUs 0 and 2 since 29 Dec, see Current State**), port `:5002`, **in-house image `vllm-openai-muse15-test:tiers-v1`** (vLLM 0.35.0rc1.dev928 + the author's patches + the lane's KV-tier patches; recipe `myia_vllm/_iteration_log/muse_glimmer_15_eval/tiers_image/`; upstream support `vllm#75696` merged 21/12 00:31:57Z, first nightly carrying it built 07:11Z — see (4)), profile `medium-muse-glimmer-15.yml`, gpu-util **0.90** (`GPU_UTIL_MUSE15`), `max-num-seqs 32`, 262K context, **KV tiers ON** (RAM 16 GiB since 2026-12-23, 32 before, + fs `TouchOnHitFsTier`, private `/dev/shm` 40g), **`reasoning_effort=medium` by default** (per call: `chat_template_kwargs`), **text only — image requests are refused (400)**, served names `qwen4-35b-a3b` + aliases `qwen3.6-35b-a3b`, `swift-1.5-27b`, `muse-glimmer-15-30b`. KV at boot: **2 492 280 tokens** (9.51 × 262 144; 3 114 999 with TP=2; 2.1× Qwen4's pool). VRAM under load on 23/12 13:18Z: 21 748 / 20 662 MiB of 24 564 ⇒ **GPU 0 margin ≈ 2.7 GiB**. **GPU 2 belongs to CoursIA.** Gates after any boot: `python -I myia_vllm/_iteration_log/muse_glimmer_15_eval/scripts/prod_gates_muse.py` (9 gates, exit 0/1/2).

**Armed rollback = Qwen4-35B-A3B** (prod 2026-12-13 → 2026-12-21): `medium-qwen4-35b-a3b.yml`, upstream image `vllm/vllm-openai:nightly-5a571ad7`, gpu-util 0.86 (`GPU_UTIL_QWEN4`, never above), no KV tier, KV 1 187 246 tokens, GPU 0 margin ≈ 1.3 GiB — one command: `bash myia_vllm/scripts/medium_model_switch.sh qwen4 --apply` (dry without `--apply`; ≈ 5 min cut). Second line: `medium-swift15-27b-fstier.yml` + overlay image `vllm-openai-v0340-fsadmit:v1` (Swift-1.5-Qwen3.8-27B, gpu-util 0.71, tiers GPU→RAM (32 GiB)→fs); then `medium-qwen36-stock-tq.yml`.

**PP=2 with the cap against TP=2 without it, live traffic, 23/12** (973 requests 09:31-11:28Z, 6.4 running; 1 501 requests 05:23-08:35Z, 6.9 running): first token p95 **13 s** against 56 s; time below 2 tok/s per request 3 % against 28 %; output 183 against 126 tok/s; 0 preemption in both. The share of each change is not measured. Price, without traffic: single stream 48.5 against 51.8 tok/s, 16 short requests 93 against 116. [Window and trial](myia_vllm/_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md).

**Measured on Muse at TP=2 under live fleet traffic (floors, 2026-12-21 03:07-03:14Z)**: single stream 27.6 tok/s (1k) / 16.2 (8k), **199.3 tok/s aggregate at N=16** (4-6 foreign requests running), prefix cache TTFT 3.92 s → 0.27 s, long context 23.6K and 59.8K tokens 3/3, tools + Rust 14/14, prefix hit 94.8 % over 40 min, 0 preemption. **Without traffic on one card (GPU 2)**: 46.7 tok/s single, 425.5 at N=16 (364.7 with the tiers), capabilities 34/34 effective; on short portage items `medium` costs ×2.2 tokens and ×2.2 time vs Qwen4 at equal pass rate (×1.5 at `low`). **Not measured**: throughput at TP=2 without traffic, behaviour over hours, token efficiency on real nb_coder grains. Detail: `myia_vllm/_iteration_log/muse_glimmer_15_eval/` (`RESULTS_20261220.md`, `ROUND2_20261221.md`). **Qwen4 reference (2026-12-13/14)**: 55.5-74.9 tok/s single, 526.9 tok/s at N=16, capabilities 33/34 (`qwen4_35b_a3b_prep/`).

**Rejected after measurement — do not re-test without new evidence** (detail: iteration logs, archive, memory fiches): Genesis, TurboQuant k8v4 (−33 % N=1), the whole spec-dec family (**CLOSE 0/5**: DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP −36 % single stream), K2-Horizon, Inkling 2 Mini, the Qwen4 quants `derikn` / `nokeepai` NVFP4 / Nanbeige / SenseNova (triage 2026-12-13), the DFlash drafter **with the KV tiers** (49-60 tok/s single stream instead of 158.8 without tiers, 2026-12-21, cause not established).

**Open / on user GO**: (1) closed 23/12 (no C: cleanup needed; fs tier at its full cap); (2) drafter DFlash for Muse (`VLLM_SPEC_CONFIG_MUSE15`: ×3.40 single stream without tiers, GPU pool ÷ 3.55, slower with tiers — measure before enabling; not tried with PP=2); (3) Swift-Qwen4 (`vllm#881`, Q100). In Qwen4's text model, Swift changes only 130 tensors (attention and DeltaNet projections), by 0.11 % of their norm. The quant on disk, `ultimaterex/Swift-Qwen4-35B-A3B-W4A16-AutoRound@63661ce3`, was served at TP=2 on 13/12 (45-47 tok/s single, 612-656 at N=16), but it stores these projections in 4 bits with a rounding error 140 times that change: a bench of it says little about Swift. **Candidate: the same quant with Swift's own BF16 projections put back**, by [`restore_projections.py`](myia_vllm/scripts/quantization/restore_projections.py) — **built on 24/12, never loaded yet**: `/home/user/vllm/models/swift-qwen4-35b-a3b-w4a16-projbf16` in the Ubuntu VM. Built without GPU and without touching prod: 130 projections read from the donor in 323 s (2.56 GB), 4 shards rewritten in 3 min 34 s (21.27 GB, every kept tensor compared with its source), 30 files hard-linked to the quant, 23.18 GB written, 95 849 tensors; the guest disk went from 109 to 90 GB free. Static check by [`restore_projections_check.py`](myia_vllm/scripts/quantization/restore_projections_check.py), 8/8 at 20:26Z: index and files agree, 130 tensors BF16 with the shape of the packed tensor × 8, no packed tensor of a replaced module left, `ignore` 646 → 776, every other quantization key unchanged. **Whether vLLM loads it and what it is worth is not measured**: that needs the window, asked to the user in the registry since 20:12Z, updated 25/12 09:57Z (`Q-SWIFT-FENETRE` on `global`). Second choice: `IteraCompute/Swift-Qwen4-35B-A3B-NVFP4` (46.9 GB, projections exact, speed on a 4090 unknown). **Same family, seen 23/12: `wasifb/ThinkingCap-Qwen4-35B-A3B-AutoRound-W4A16`** (experts in 4 bits, projections in 8 bits, n-gram table read from disk: one 24 GB card, 64K context). Its card, not our measure: 48 K reasoning tokens for 150 tasks against 115 K for Qwen4 in 4 bits at the same pass rate, and 4-bit projections alone make an agent ramble (8 heavy runs in 30 against 1). It supports restoring the projections above, and it can be tried on GPU 2 without touching prod. The bench needs TP=2 = a prod window, and ≈ 25 GB of host RAM (not while the memory verdict is RED). To measure: answer quality and tokens per answer. User 20/12: Muse first, then Swift; [measurements](myia_vllm/_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md); (4) the upstream image of Muse — support merged 21/12 00:31:57Z (`db427dc2d09f`); **first nightly carrying it: `vllm/vllm-openai:nightly-5abeebdb5b18…` built 07:11Z** (`compare` ahead_by 18) — would lift the text-only limit (the served snapshot holds the vision tower): **GPU-2 slot granted by CoursIA-2** (25/12 10:07Z: upstream image on GPU 2 alone, 60 min, first window after three VERT readings); compare before any prod change. **Upstream watch**: closed list of 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json`) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), run at each surveillance cycle; a `WAKE` is qualified before any decision, `--write-baseline` only after action, on a branch + PR; 2nd closed watch list `myia_vllm/configs/muse_glimmer_upstream_watch.json` (**15 artefacts** since 25/12 — the five upstream tickets relayed by po-2028:vllm added: 76676 and its fix 76757, which touches the streaming parser engine shared with the `muse` tool parser, 72549 and its fix 72877, 74659; the served Muse reasoning parser has no `THINK_END` transition, the analogous risk — a literal framing marker inside tool arguments — is not measured; same script with `--manifest`; `vllm-75696` **merged 2026-12-21T00:31:57Z** (`db427dc2d09f`); first nightly carrying it built 07:11Z (`nightly-5abeebdb5b18…`) → compare it with the in-house image — the served snapshot holds the vision tower, so « text only » is a limit of the in-house image), memory fiche `project-muse-glimmer-15-eval`; (5) closed 28/12: K2-Horizon's three parked copies removed on the user's « OK pour tout » (121.4 GB, [manifest](myia_vllm/_iteration_log/k2_horizon_removal_20261228/README.md)); the small test checkpoints (≈ 21 GB) stay.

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

A short prod restart or rollback is **announced on the `global` dashboard beforehand, with the way back ready** (no user GO needed: user, 23/12); a model change or a definitive stop needs the **user GO** (checklist `.claude/commands/vllm-surveillance.md`). Tests, benchmarks (GLM A/B, Qwen3.5, grid search) and legacy profiles: archive § Common Commands.

## Architecture

- **Images**: Muse (prod) runs the in-house `vllm-openai-muse15-test:tiers-v1`; the Qwen4 rollback runs the official `vllm/vllm-openai:nightly-5a571ad7` directly; the Swift rollback needs the overlay `vllm-openai-v0340-fsadmit:v1`; GLM-4.7-Flash (legacy) needed `Dockerfile.glm-flash`.
- **GPUs 0,1** (faster PCIe bus) → `medium-muse-glimmer-15` on `:5002`; the rollbacks `medium-qwen4-35b-a3b` and `medium-swift15-27b` use the same port, keys and aliases. **GPU 2 is reserved for CoursIA** training jobs (freed 2026-05-01; 78 MiB driver baseline when idle).
- **Elsewhere**: `embeddings-qwen3-4b-awq` on po-2023 GPU 0, port 8005, public `embeddings.myia.io` (runbook `myia_vllm/docs/embeddings-po2026-runbook.md`, seat doc `myia_vllm/docs/seats/po2023-embeddings.md`; its liveness guard runs from `D:\Production\Embeddings\bin\`, never from the worktree); Kokoro TTS on po-2023 (`https://tts.myia.io/kokoro/v1`, sleep mode). Other seats: [`myia_vllm/docs/seats/`](myia_vllm/docs/seats/). Retired profiles that shared GPUs 0,1 or GPU 2 (Qwen3.6 MoE, OmniCoder, ZwZ, GLM, Qwen3.5): archive § GPU Assignment.

### Environment Variables

Configuration via `myia_vllm/.env` (not tracked) based on `.env.example`: `HUGGING_FACE_HUB_TOKEN` (required for model downloads), `VLLM_API_KEY_*` (API keys per service), `VLLM_MODEL_QWEN36_MOE`, `VLLM_PORT_GLM` (medium port, default 5002, shared by all medium profiles), `VLLM_MODEL_ZWZ`. Knobs of the Muse profile: `GPU_UTIL_MUSE15` (0.90), `MAX_MODEL_LEN_MUSE15`, `MAX_SEQS_MUSE15`, `KV_OFFLOAD_GB_MUSE15` (16), `VLLM_IMAGE_MUSE15`, `MYIA_FS_ADMIT_MIN_HITS` (2), `KV_FS_TIER_PATH`; unset by default: `VLLM_SPEC_CONFIG_MUSE15`, `CUDAGRAPH_CONFIG_MUSE15`, `PARALLEL_FLAGS_MUSE15` (PP=2 + cap when unset; `--tensor-parallel-size 2` goes back). Knobs of the Qwen4 profile: `GPU_UTIL_QWEN4`, `KV_DTYPE_QWEN4`.

## Critical Configuration Notes

1. **Scheduler admission: keep the vLLM default `scheduler_reserve_full_isl=True`** (no `--no-scheduler-reserve-full-isl`). Disabled, a ~200K request is admitted on its first 8192-token chunk and the engine regulates by preemption (66 preemptions/66 min, decode < 1 tok/s, 2026-10-24).
2. **CUDA graphs (PIECEWISE) work at 0.85-0.88 gpu-memory-utilization**; Marlin MoE needs 852-994 MiB of variable temporaries, so headroom on GPU 0 matters more than the last tokens of KV (vLLM #27951). **Do NOT use `--enforce-eager`** (3-4x slower: 12 vs 45 tok/s decode). **Never raise `GPU_UTIL_QWEN4` above 0.86** (GPU 0 margin ≈ 1.3 GiB): a new value is an announced window on user GO.
3. **MLA backends on RTX 4090 don't support FP8 KV cache** — `--kv-cache-dtype auto`; TRITON_MLA is the only working MLA backend on SM89 (GLM-era rule).
4. **Parsers**: Muse serves `--tool-call-parser muse --reasoning-parser muse_answer` + plugin `myia_vllm/middleware/muse_answer_constraint.py` since 23/12 08:56Z: `response_format` / `structured_outputs` are enforced. The upstream `muse_glimmer` pair damaged 11 of 19 recorded answers and ignored them: do not go back to it. Check after any change with `myia_vllm/scripts/testing/muse_parser_check.py`. The profile also sets `--default-chat-template-kwargs '{"reasoning_effort":"medium"}'`; Qwen4 used `qwen4` + `qwen4`; earlier models used `qwen3_coder` + `qwen3` (Qwen3.5) and `glm47`/`glm45` (GLM). **A server default is proven on the RENDERED prompt** (`/tokenize` without kwargs == the explicit setting; the chat route uses the same renderer), never on generated text — the engine is not batch-invariant. **Use `--dtype auto`** on Qwen4 (`--dtype half` breaks the BF16 vision encoder).
5. **Speculative decoding is CLOSE 0/5 here**: every method measured lost aggregate throughput under load; DSpark needs UVA, absent under WSL2; TQ × MTP degenerates silently (#53180). A "0 % acceptance at 4-bit" reading must dump the MTP `fc` stats before blaming 4-bit capacity (silent zero-initialisation, upstream #59040). Detail: archive § note 4.
6. **Credentials in `.env` were compromised** - Regenerate HuggingFace token and API keys before production deployment. Never pass a key as a command-line flag in a profile (`docker inspect` and `ps` print it): the Muse profile and its two rollbacks give it through `VLLM_API_KEY` (in service on Muse since 23/12 05:20:21Z).
7. **Muse KV accounting**: the engine's "GPU KV cache size" (2 492 280 tokens at PP=2, 3 114 999 at TP=2) is real — per request it reserves, per card, 3 328 B/token for the 13 full-attention layers (fp8, full length) plus ≈ 124 MB for the 39 sliding-window layers (bf16, bounded); "KB per token" is NOT a constant for this model and "available KV memory ÷ tokens" overstates the cost ×3. Prefill is dense-model slow (47.6K tokens in 21 s on one card): the long-prefill cap bounds how much of a step a big prompt takes; without it each decoding request advances one token per step while a big prompt is read.

## Exploitation — detail on demand

State of the engine, the belt, the host, the access log and the condensation in one read-only command: `python -I myia_vllm/scripts/monitoring/cycle_check.py` (exit 0/1/2). Surveillance cycle: [`.claude/commands/vllm-surveillance.md`](.claude/commands/vllm-surveillance.md), kept short; dated detail in its two archives under `myia_vllm/docs/history/`.

Sampling and OWUI wrappers, the logging middleware (disabled in prod: −40-65 % throughput), the sk-agent MCP server: [`sampling-middleware-sk-agent.md`](myia_vllm/docs/history/sampling-middleware-sk-agent.md).

**Mini appoint** (seat po-2026, measured 28 Dec): the mini tier does not answer, it points — one call names the 5 files a big model should read first after a code search (right file among the first 3 for 31/55 needs, search order 7/55; 1 311.5 prompt tokens on the mini, 0 on the big model; saving on real agents not measured): [mini-appoint.md](myia_vllm/docs/mini-appoint.md), allowance `myia_vllm/configs/mini_appoint_allowance.json`, scheduler complementary to nb_coder `myia_vllm/scripts/testing/mini_appoint_scheduler.py`, tables `myia_vllm/_iteration_log/mini_appoint_rerank/RESULTS_20261228.md`.

## Current State (29 Dec, 04:30Z)

**Prod runs on GPUs 0 and 2 while GPU 1 is lost.** GPU 1 (`0000:02:00.0`) left the PCIe bus twice on 28/12, at 22:00:10Z and 23:54:58Z; the reboot of 22:58:51Z did not cure it. Since **29/12 00:37:34Z** the container `myia-vllm-muse15-secours` (Ubuntu's Docker, not Docker Desktop) serves `:5002`: same image `tiers-v1`, PP=2 + long-prefill cap, KV pool 2 492 280 tokens as in prod, GQA-packed attention on, **no KV tier, no watchdog, no access log**. The three usual prod containers are stopped by hand and do not come back alone. Story, launch commands and steps for the return of GPU 1: [`GPU1_LOSS_20261228.md`](myia_vllm/_iteration_log/muse_glimmer_15_eval/GPU1_LOSS_20261228.md).

- **Figures, first 3 h 45 (00:37-04:23Z), live traffic**: first token 1.6 s in the middle and 7.1 s at p95 over 6 186 requests (1.8 s and 5.5 s before the incident), prefix hit 94.0 %, 4 % of the active intervals below 2 tok/s per request, 9 running, 0 waiting, 0 preemption. 201 tok/s out on average over the first 65 min. No PCIe error on the pair since it started. Tool calls and JSON output checked, 5/5.
- **GPU 2 is lent by CoursIA until 30/12 13:30Z** (`jsboige/CoursIA#26945`). If GPU 1 is not back, ask again before 30/12 12:00Z. No host reboot or driver reset without telling CoursIA 10 min before.
- **Same PCIe error on GPU 0 or 2**: go back to one healthy card (`serve_muse_single_card_wsl.sh`, 2-6 tok/s under the fleet's load) and warn on `global`.
- **Physical check on 30/12 at 10:00 Paris (`jsboige/Maintenance#739`)**: reseat or swap cards 1 and 2. The lane then loads the three cards at once and gives Maintenance the exact start time.
- While GPU 1 is lost, every `--gpus` container fails, the Qwen4 rollback included.

**What the updates of 28-29/12 gained** (one card, no other traffic, median of three passes; table in the same document): GQA-packed attention **+4 % output on 12K-token contexts**, +9 % per decoding request, in service; vLLM 0.36.0 **−13 to −14 % on short requests**, equal on long ones, cause unknown: not retained. Not measured: `--block-size 32`, 0.36.0 with GQA, images on 0.36.0 (that variant stopped at boot), DFlash at PP=2.

**Belt**: launches follow the verdict of `myia_vllm/scripts/adoption/swift_capacity_gate.py` (yellow at 16 running, red at 22; user, 28/12: « je ne veux pas de freins arbitraires »). At 04:23Z: 7 grains running, 20 pending. Eight at most while the host's memory is VERT (since 02:57Z, 37 GB available), four when it is ORANGE.

**CoursIA**: this lane neither reviews nor merges its own PRs. Ready for the coordinator: #35275, #35307, #35321, #35362, #35406, #35417, #35459, #35473, #35487. Opened on 29/12, two-hour timer running: #35506 (`myia_nb::nprandom` and `pyrandom`: the draws of NumPy and of `random.Random`, bit for bit, in Rust), #35520 (`myia_pyphi`: PyPhi 1.2.0 in Rust, GPL-3.0, 552 random networks compared, same Φ everywhere), #35510, #35524 (Rust twins of ICT-01, ICT-03b, ICT-04c). About twenty Rust pages wait for #35506 and #35520: a grain's worktree comes from `origin/main`.

**Harness**: pinned at `harness-15b4e13c` since 29/12 (`main` `91c54e94` + jsboige-mcp-servers#2531, which renews the one-hour GitHub token before the late claim). Next: #2533 refuses a Rust page that prints the Python page's results as its own, and a tolerance table that no longer matches its page; suite 3 336 passed, 1 failed and 3 errors known before the branch. Both wait for another account's approval. Way back: the two `*.pre-15b4e13c` launchers in `D:/Production/nbcoder/`. `exit 4` of the redeploy script is a false alarm when the feeder's `pending.jsonl` is empty: the feeder closes by design.

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai) · [Qwen4-35B-A3B QAT-HAWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen4-35B-A3B-QAT-HAWQ) · [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
