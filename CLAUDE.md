# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Self-Maintenance Instructions

**Keep this file and `MEMORY.md` current.** After a significant task (optimization, config change, benchmark): update the compact live state below, and write the measurement, incident or rejected approach into `myia_vllm/_iteration_log/<topic>/NOTES.md`.

- **This file stays deliberately small** (harness slimming, user mandate relayed 2026-12-09): decisions and live state only, one line each. The full operator history — every measurement, incident and rejected experiment from 2025-05 to 2026-12 — is preserved **verbatim** in `myia_vllm/docs/history/project-claude-md-archive-20261209.md`.
- **Never duplicate a record here**: link its `NOTES.md` instead.
- Update the performance numbers below when you measure new ones; record what you tested **and rejected**, with the reason.
- Before ending a session, verify the live state below still matches what is deployed.

## Project Overview

This is a **vLLM fork** with a custom `myia_vllm/` directory for self-hosting LLMs on **3x RTX 4090 GPUs** (72 GB total VRAM). OpenAI-compatible and Anthropic-compatible endpoints are served through a reverse proxy at `*.text-generation-webui.myia.io`. This repository is also the fleet's operational record for the vLLM lanes: measurements, windows and incidents live in `myia_vllm/_iteration_log/`.

## Current Deployment (2026-12-09)

- **Prod, ai-01, GPUs 0/1, port 5002**: **Swift-1.5-Qwen3.8-27B W4A16-AWQ + NVFP4 KV**, on the overlay image **`vllm-openai-v0340-fsadmit:v1`** = stock `vllm/vllm-openai:v0.34.0` by digest + our tiering-race fix ported + `--disable-extensible-kv-cache` (the v0.34 extensible cache resized itself to 412,345 tokens after warmup), plus our own fs-tier admission filter `MYIA_FS_ADMIT_MIN_HITS=2` (ours; it stays). Profile `medium-swift15-27b-fstier.yml`. Served names: `swift-1.5-27b` (honest) and `qwen3.6-35b-a3b` (legacy alias — consumers unchanged).
- **Model**: `ukisai/Swift-1.5-Qwen3.8-27b-W4A16-AWQ` @ revision `9dba8a05877150d587215a519ce6befec3c9978a`. `--gpu-memory-utilization 0.73` → **KV 831,723** tokens (0.71 gave 793,516; rollback `GPU_UTIL_SWIFT15=0.70`): queued minutes run at 80-100 % KV, so concurrency is KV-bound. Batch 8192, `--max-num-seqs 48`, 262K context, VRAM ~19.9 / 18.8 GiB.
- **KV tiers**: RAM tier **24 GiB** (`--kv-offloading-size 24 --kv-offloading-backend native`) **always unpinned** (`VLLM_WSL2_ENABLE_PIN_MEMORY=0` — pin=1 crashes under WSL2, never re-test) + **fs tier** pruned by `fstier-prune.timer` (systemd **inside** WSL Ubuntu, every 30 min). **Since 2026-12-04 09:54:23Z the pruner cap is 0** because C: sits under its 12 % reserve: blocks then live 30-60 min and the disk tier serves ~0.08 % of prompt tokens. The cap returns by itself when C: recovers; no restart needed. Sizing rule: tier ≥ 1.5× GPU KV.
- **Watchdog v6.2**: never restarts an engine whose counters advance; an unreadable `/metrics` is not a restart; `GEN_TIMEOUT` 90 s. Only a real generation proves liveness (`/health` returns 200 with dead workers).
- **Overlay retirement**: upstream **`#71363`** (reserve a committed load with pins until it is read) **merged into `main` on 2026-12-07** and covers both races we carried. **The overlay stays until a release carries it** — v0.34.0 does not. Then run `regression.sh` on the stock image; our reproduction test is preserved at `D:/vllm/.tmp/rev/evidence-63551/test_lookup_hit_pinning.py`.
- **Armed rollbacks**: image only — `VLLM_IMAGE_SWIFT15=vllm/vllm-openai:v0.32.0 docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env up -d --no-deps vllm-medium-swift15-27b`; model — `medium-qwen36-stock-tq.yml` after `down` of the Swift profile. The Genesis image is **absent from the local store**; its tar is at `F:\Backups-Cloud\vllm_image_backups\` and is the only copy.
- **Do not re-test**: `--long-prefill-token-threshold` (Q90: aggregate decode −22 %, starved samples 24.5 → 39.8 %); any spec-decode family on this workload (0/6 adoptions, each losing aggregate throughput); TurboQuant k8v4 (nvfp4 is −33 % on this host, and its fix criterion `#40798` died closed-unmerged on 2026-05-30).
- **GPU 2** (port 5001) is free for CoursIA trainings — 78 MiB driver baseline.
- **Embeddings (fleet service)**: Qwen3-Embedding-4B W4A16-AWQ on **po-2023** GPU 0, `:8005` behind sidecar `:8004`, public `embeddings.myia.io`, liveness guard every 5 min (runs from `D:\Production\Embeddings\bin\`, never from a git worktree). Runbook `myia_vllm/docs/embeddings-po2026-runbook.md`.
- **History**: everything else moved out on 2026-12-09 lives in `myia_vllm/docs/history/project-claude-md-archive-20261209.md`.

## Operating traps (each one already cost an outage)

- **A driver installed under a running WSL VM kills every GPU container** (`CUDA error: unknown error`), and the `--gpus` prestart hook then refuses every container create. The gesture is the VM's, not the container's: `wsl --shutdown` (measured remedy on po-2023, ≈23 s) or a host reboot (ai-01, 2026-11-27). Never touch the profile. Before relaunching: NVML must answer inside Ubuntu **and** an empty `--gpus` container must run.
- **`autoheal`** runs on ai-01 with `AUTOHEAL_CONTAINER_LABEL=all` and `docker restart`s unhealthy containers; `RestartCount` does **not** increment on it, so a flat count does not prove nothing restarted. Every vLLM service therefore carries `labels: ["autoheal=False"]` (capital F is mandatory).
- **Docker's short bind syntax creates a missing source** (empty directory) instead of failing: the HF-cache mount uses the long syntax with `create_host_path: false`, and the entrypoint refuses to start without a >4 GB cache blob. Discriminator: `docker exec <c> du -sh /root/.cache/huggingface/hub/models--…` → ~47 G means real.
- **`--gpus device=2` no longer isolates under WSL2** (measured 2026-10-30): add `-e CUDA_DEVICE_ORDER=PCI_BUS_ID -e CUDA_VISIBLE_DEVICES=2`.
- **Never `git worktree remove` a worktree holding a `node_modules` junction**: it follows the junction and deletes source files (roo-extensions #5218, rx#5237). Unlink every junction first.
- **Comments inside a backslash-continued `command:` block** terminate the command and silently swallow every following flag (signature: `speculative_config=None` in the banner).

## Architecture

### Docker Deployment Pattern

Each deployment is a compose profile under `myia_vllm/configs/docker/profiles/`; the official `vllm/vllm-openai` image is used directly, or a locally built overlay when we carry an unreleased fix. Only one medium profile runs at a time on port 5002 — they share the port, the API keys and the served-name aliases, which is what makes the rollback commands pure `down` + `up`.

### GPU Assignment

| Service | GPUs | Port | Model | Profile |
|---------|------|------|-------|---------|
| **medium-swift15-27b** (prod) | **0,1** | **5002** | **Swift-1.5-Qwen3.8-27B W4A16 + NVFP4 KV** | **medium-swift15-27b-fstier.yml** |
| medium-qwen36-stock-tq (**armed rollback**) | 0,1 | 5002 | Qwen3.6-35B-A3B + TurboQuant k8v4 | medium-qwen36-stock-tq.yml |
| medium-qwen36-moe (legacy baseline) | 0,1 | 5002 | Qwen3.6-35B-A3B-AWQ + FP8 KV | medium-qwen36-moe.yml |
| **GPU 2 — free since 2026-05-01** | **2** | — | CoursIA training jobs | 78 MiB driver baseline only |
| **embeddings-qwen3-4b-awq** (fleet, **po-2023** GPU 0) | — | 8005 (public via sidecar 8004) | Qwen3-Embedding-4B W4A16-AWQ | embeddings-qwen3-4b-awq-po2026.yml |
| kokoro-tts (migrated to po-2023) | — | — | Kokoro TTS (67 voices) | `https://tts.myia.io/kokoro/v1` |

Archived / rejected models (Qwen3.5-35B-A3B, GLM-4.7-Flash, Qwen3-Coder-Next, OmniCoder-9B, ZwZ-8B, the 27B dense line): see the archive doc.

### Environment Variables

Configuration via `myia_vllm/.env` (not tracked) based on `.env.example`:
- `HUGGING_FACE_HUB_TOKEN` — required for model downloads
- `VLLM_API_KEY_*` — API keys per service
- `VLLM_MODEL_QWEN36_MOE` — legacy MoE model id (default `cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit`)
- `VLLM_PORT_GLM` — medium port (default 5002, shared by all medium profiles)

## Common Commands

```powershell
# Start prod (Swift + NVFP4 KV, GPUs 0,1)
docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-swift15-27b

# Armed model rollback: swap profiles, same port / keys / alias
docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env down
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen36-stock-tq.yml --env-file myia_vllm/.env up -d

# Capacity gate before any load-generating call (exit 0 green / 1 yellow / 2 red / 3 unknown)
python myia_vllm/scripts/adoption/swift_capacity_gate.py

# Tests / benchmarks
python myia_vllm/scripts/testing/benchmark_llamacpp_vs_vllm.py --backend vllm
python myia_vllm/scripts/testing/benchmark_coder_next.py --model qwen3.5-35b-a3b
.\myia_vllm\run_all_tests.ps1
```

Legacy command blocks (TurboQuant re-test procedure, GLM image build) are in the archive doc.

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

## Critical Configuration Notes

1. **Scheduler admission: keep the vLLM default `scheduler_reserve_full_isl=True`** (no `--no-scheduler-reserve-full-isl`). The default admits a waiting request only when its whole prompt fits in the KV cache; disabled, a ~200K request is admitted on its first 8192-token chunk and the engine regulates by preemption (66 preemptions/66 min, decode < 1 tok/s on 2026-10-24). Removed under Q32, record in `myia_vllm/_iteration_log/v0320_fstier/NOTES.md`. (The old "never `--enable-chunked-prefill`" rule dated from the V0 engine, which no longer exists; on V1 chunked prefill is the default and the flag is harmless.)

2. **CUDA graphs (PIECEWISE mode) work well at 0.85 gpu-memory-utilization** - Piecewise CUDA graphs have minimal overhead. **gpu-memory-utilization reduced 0.92→0.88→0.85**: Marlin MoE `fused_marlin_moe.py` needs 852-994 MiB variable temporary allocations (`intermediate_cache13`). At 0.85: 335K tokens KV cache (still >262K max-model-len), ~2.3 GiB headroom. Bug tracked in vLLM RFC [#27951](https://github.com/vllm-project/vllm/issues/27951) — no fix as of Feb 27 2026. **Do NOT use `--enforce-eager`** (tested: 3-4x slower on all metrics - 12 tok/s vs 45 tok/s decode).

3. **MLA backends on RTX 4090 don't support FP8 KV cache** - Use `--kv-cache-dtype auto` (not fp8). TRITON_MLA is the only working MLA backend on Ada Lovelace (SM89).

4. **MTP speculative decoding doesn't work with AWQ 4-bit** - 0% acceptance rate at 4-bit precision (tested on GLM-4.6-AWQ). MTP heads are part of the target model and get AWQ-quantized along with it; at 4-bit the auxiliary heads have insufficient capacity → noise predictions. **Only viable with FP8 or FP16 models.** **⚠️ Correction candidate (2026-11-05, upstream [#59040](https://github.com/vllm-project/vllm/pull/59040)): the "insufficient capacity" half is an unmeasured hypothesis, and a documented sibling bug reproduces its exact symptom with no quantization involved** — when `mtp.fc` is built with a quant linear method the checkpoint never wrote, it zero-initialises **silently** (`absmean=0.000000`, packed shape transposed), the drafter's hidden states are zero, argmax returns token 0 every step, and acceptance is **exactly 0.0%** while the target verifies everything so output stays correct. Reporter's measurement: MTP is a **−9% loss before**, **+22% after** the one-line fix. ⇒ any future "0% acceptance at 4-bit" reading must dump `fc` stats before blaming 4-bit capacity.

   **Correction (2026-09-23): the served checkpoint does carry an MTP layer.** Snapshot `00fcea2d` (23/07) of `cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit` has `mtp_num_hidden_layers: 1` and 2,321 `mtp.*` tensors. Attention and the shared expert are BF16; the 256 routed experts are AWQ INT4. The May note that the heads were stripped is obsolete. Acceptance on this checkpoint is **unmeasured**. The isolated MTP k=3 spike (roo-extensions #2433) was closed on 23/09 under the user's target of maximum concurrent access. Every spec-dec method measured on this host lost aggregate throughput under load (DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP acceptance ÷1.6 under load on the 27B). TQ × MTP also degenerates silently (#53180), so MTP would force fp8 KV.

   **DSpark speculative decoding is NOT viable on this host (v0.28.0 / WSL2, verified 2026-09-02)**: the drafter for our exact target (`RedHatAI/Qwen3.6-35B-A3B-speculator.dspark`) loads, but DSpark selects the V2 model runner, which requires UVA (unified virtual addressing) — unavailable under WSL2 GPU passthrough (`RuntimeError: UVA is not available` at `buffer_utils.py:47`; same family as `pin_memory=False as WSL is detected`). Prod (TQ, batch 8192) runs the V1 runner and is unaffected. This is a WSL2-boundary environmental limit, not a vLLM bug; the V2-runner selection itself (what triggers it, whether a V1 override exists) is a separate open question. DSpark is not a candidate on this machine until that is resolved. **DFlash speculative decoding is architecturally different and DOES work with AWQ** — drafter is a separate 0.5B BF16 model with its own quantization config (vLLM `get_draft_quant_config()`), independent of target's quantization. Block diffusion approach generates K candidates per step. **Locally validated 2026-04-24**: 26-47% acceptance rate per-position on Qwen3.6-35B-A3B-AWQ-4bit target (4-7 tokens accepted per draft step). Single-user decode +23 to +94% but loses 5-user concurrent throughput (-15%) and context capacity (262K → 160K, since flash_attn rejects fp8 KV cache). See "Current State" DFlash bullet for full bench + decision.

5. **Use `qwen3_coder` tool parser for Qwen3.5** and `qwen3` reasoning parser. Legacy: `glm47`/`glm45` for GLM-4.7-Flash.

6. **Use `--dtype auto` for Qwen3.5 models** - `--dtype half` causes dtype mismatch with BF16 vision encoder. `auto` resolves correctly.

7. **Credentials in `.env` were compromised** - Regenerate HuggingFace token and API keys before production deployment.

## Logging Middleware (DISABLED in production)

ASGI middleware (`myia_vllm/middleware/logging_middleware.py`) that intercepts `/v1/chat/completions` and logs full request/response content + timing as JSONL at `/logs/chat_completions.jsonl`. **Disabled since 2026-03-13** due to -40-65% throughput impact. Available for temporary debugging.

- **Captures**: model, messages_count, last_user_message, tools_count, all sampling params, chat_template_kwargs, response_text, reasoning_text, tool_calls, finish_reason, prompt_tokens, completion_tokens, ttft_s, e2e_s
- **Handles both streaming (SSE) and non-streaming** responses
- **Config**: `VLLM_LOG_DIR` (default `/logs`), `VLLM_LOG_REQUESTS_CONTENT` (default `1`)
- **To enable**: add `--middleware logging_middleware.RequestResponseLogger` + `PYTHONPATH=/middleware` to Docker profile
- Volume-mounted read-only: `myia_vllm/middleware:/middleware:ro`

## SK Agent MCP Server

Semantic Kernel-based MCP proxy (`myia_vllm/mcp/sk_agent.py`) exposing any OpenAI-compatible model as MCP tools for Claude Code / Roo Code. Uses pluggable MCP servers for tool calling.

### Tools exposed
- `ask(prompt, system_prompt?)` -- text query with auto tool use
- `analyze_image(image_source, prompt?)` -- vision, converts local paths to base64
- `list_tools()` -- introspection

### Architecture
```
Claude/Roo --stdio--> FastMCP server --> Semantic Kernel
                                          ├── OpenAI Chat Completion --> vLLM
                                          ├── MCPStdioPlugin: SearXNG
                                          └── MCPStdioPlugin: ... (from config)
```

### Config (`sk_agent_config.json`)
- `model.base_url` -- endpoint (vLLM, Open-WebUI, etc.)
- `model.api_key_env` -- env var name for API key
- `model.vision` -- enable image support
- `mcps[]` -- list of MCP servers to plug in (command, args, env)
- Adding a new tool = adding an MCP entry to config, zero code changes

### Registration
```bash
claude mcp add sk-agent --transport stdio \
  -e SK_AGENT_CONFIG="d:/vllm/myia_vllm/mcp/sk_agent_config.json" \
  -e VLLM_API_KEY_MEDIUM="..." \
  -- python d:/vllm/myia_vllm/mcp/sk_agent.py
```
Note: Config points to `qwen3.5-35b-a3b` on port 5002 (updated 2026-02-25).

### Dependencies
```
semantic-kernel[mcp]>=1.39  (requires openai>=1.109)
mcp>=1.7
```

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai)
- [Qwen3.6-35B-A3B-AWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit)
- [Qwen3.6 Official Blog](https://qwen.ai/blog?id=qwen3.6-35b-a3b)
- [Qwen3.5-35B-A3B-AWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen3.5-35B-A3B-AWQ-4bit) (previous model)
- [GLM-4.7-Flash on HuggingFace](https://huggingface.co/zai-org/GLM-4.7-Flash) (legacy)
- [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
@AGENTS.md
