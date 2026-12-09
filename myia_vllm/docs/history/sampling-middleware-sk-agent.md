# Sampling, middleware, sk-agent (déplacé de CLAUDE.md le 09/12/2026)

## Sampling Parameter Optimization (2026-03-08)

### Problem
Repetition and language mixing (Chinese in French responses) observed in Roo Code. Root cause: Roo sends only `temperature` (was 0.1, quasi-greedy) with no `presence_penalty`. The `presence_penalty` is critical for Qwen3.5 to avoid repetition loops.

### Qwen Official Sampling Recommendations

| Mode | temp | top_p | top_k | presence_penalty | repetition_penalty |
|------|:----:|:-----:|:-----:|:----------------:|:-----------------:|
| **Thinking General** | 1.0 | 0.95 | 20 | **1.5** | 1.0 |
| **Thinking Coding** | 0.6 | 0.95 | 20 | 0.0 | 1.0 |
| **Instruct General** | 0.7 | 0.8 | 20 | **1.5** | 1.0 |
| **Instruct Reasoning** | 1.0 | 1.0 | 40 | **2.0** | 1.0 |

### vLLM Server-Side Defaults
`--override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"repetition_penalty":1.0}'`
Supported params in `--override-generation-config` (`vllm/config/model.py:1395-1402`): `repetition_penalty`, `temperature`, `top_k`, `top_p`, `min_p`, `max_new_tokens`.
Note: `presence_penalty` is NOT in this list — default is 0.0, must be injected client-side or via OWUI wrappers.

### OWUI Model Wrappers (Sampling Injection, calibrated 2026-03-21)
8 models in OWUI inject sampling params optimized for AWQ Q4 quantization. Adjusted from official Qwen BF16 recommendations based on Reddit community feedback + local benchmarks.

**Qwen_* preset wrappers:**

| OWUI Model | Usage | temp | pp | rp | top_p | top_k | min_p | thinking |
|------------|-------|:----:|:--:|:--:|:-----:|:-----:|:-----:|:--------:|
| `Qwen_think` | General | 0.7 | 1.5 | — | 0.95 | 20 | — | yes |
| `Qwen_think-code` | Coding | 0.6 | 0.0 | — | 0.95 | 20 | — | yes |
| `Qwen_think-reason` | Reasoning | 1.0 | 1.5 | — | 1.0 | 40 | — | yes |
| `Qwen_instruct` | Chat | 0.7 | 1.5 | 1.1 | 0.8 | 20 | 0.01 | no |

**Original model wrappers (aligned 2026-03-21):**

| OWUI Model | Usage | temp | pp | rp | top_p | top_k | min_p | thinking |
|------------|-------|:----:|:--:|:--:|:-----:|:-----:|:-----:|:--------:|
| `Local.qwen3.5-35b-a3b` | Chat général | 0.7 | 1.5 | — | 0.95 | 20 | — | yes |
| `Local.qwen3.5-35b-a3b-fast` | Bots/FAQ | 0.6 | 0.5 | 1.1 | 0.85 | 20 | 0.01 | no |
| `expert-analyste` | Analyse/coding | 0.6 | 0.0 | — | 0.95 | 20 | — | yes |
| `redacteur-technique` | Rédaction | 0.8 | 0.5 | 1.05 | 0.95 | 20 | 0.05 | yes |

**Q4 adjustments vs official BF16**: temp 1.0→0.7 (thinking general), pp 2.0→1.5 (reasoning, language mixing risk), rp 1.05-1.1 (anti "reasoning bleed-through"), min_p 0.01-0.05 (quantization artifact filter).

**OWUI endpoint for Roo**: `https://open-webui.myia.io/api` (NOT /v1)
**API**: `POST /api/v1/models/model/update` to modify params (full replace, not partial)
**Mechanism**: `params` (native: temp, top_p, min_p, pp, fp) + `custom_params` (top_k, rp, chat_template_kwargs) deep-merged into request body. `ModelParams` uses `extra="allow"`.

### Repetition Benchmark Results (2026-03-08, AWQ 4-bit)

| Preset | 4gram | 8gram | TTR | RepLine | tok/s |
|--------|:-----:|:-----:|:---:|:-------:|:-----:|
| baseline (0.3, pp=0) | 0.104 | 0.041 | 0.450 | 0.028 | 110.7 |
| roo-current (0.6, pp=0) | 0.108 | 0.035 | 0.441 | 0.036 | 102.1 |
| think-code (0.6, pp=0) | 0.077 | 0.024 | 0.482 | 0.028 | 117.9 |
| **think-general (1.0, pp=1.5)** | 0.071 | 0.030 | 0.522 | 0.012 | 111.3 |
| **think-reason (1.0, pp=2.0)** | 0.050 | 0.015 | 0.555 | 0.016 | 116.6 |
| **instruct (0.7, pp=1.5)** | **0.042** | **0.013** | **0.540** | **0.013** | 106.9 |

**Key findings**:
- `presence_penalty` 1.5-2.0 reduces 4-gram repetition by **2-3x** vs pp=0
- No speed impact from penalties (~100-118 tok/s across all presets)
- `instruct` (pp=1.5, no thinking) has lowest repetition + highest diversity
- These results apply to AWQ 4-bit quant (BF16 may differ)

### SK Agent Sampling Support
SK Agent (`sk_agent.py`) now reads sampling params from `sk_agent_config.json`:
```json
"sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 1.5, "max_tokens": 4096}
```
Passed via `OpenAIChatPromptExecutionSettings` to `ChatCompletionAgent.get_response()`.
Non-standard params (top_k, min_p) sent via `extra_body`.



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

