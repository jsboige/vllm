# Qwen3.6-35B-A3B MoE — déploiement d'avant Swift (déplacé de CLAUDE.md le 09/12/2026)

Reste le **rollback armé** (`medium-qwen36-stock-tq.yml`). Détail complet ci-dessous.

## Qwen3.6-35B-A3B Deployment (Current — production since 2026-04-17, FP8 KV)

### Model Specifications
- **Architecture**: 35B MoE with 3B active parameters per token (256 experts, 9 active: 8 routed + 1 shared, 40 layers)
- **Attention**: Hybrid GatedDeltaNet (30 layers, linear fixed state) + Gated Attention (10 layers, standard KV cache)
- **Vision**: Images, videos, documents (vision encoder preserved in BF16)
- **Thinking**: `<think>...</think>` modulation via `chat_template_kwargs`
- **NEW in 3.6**: `preserve_thinking: True` retains reasoning across multi-turn conversations — **ENABLED BY DEFAULT SERVER-SIDE** via `--default-chat-template-kwargs`
- **VRAM**: ~11 GiB per GPU with AWQ 4-bit + TP=2
- **KV cache**: ~322K tokens at 0.85 GPU util with FP8 KV cache
- **Context window**: 262K native (YaRN extensible to 1M), configured at 262K (full native)
- **Quantization**: AWQ 4-bit (compressed-tensors/pack-quantized, group_size=32) with Marlin MoE kernels
- **Model source**: [cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit](https://huggingface.co/cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit)
- **vLLM class**: `Qwen3_5MoeForConditionalGeneration` (same class as 3.5 — HF config reports this)
- **Engine**: V1 (async scheduling, piecewise CUDA graphs, automatic chunked prefill)
- **Image**: `vllm/vllm-openai:nightly-f6983f01de2bf2e92ab468fa735ebac39cddd670` (Apr 06 nightly, v0.19.1.dev45+gf6983f01d — proven stable; Apr 15/16 nightlies have init-time bugs)
- **Stability investigation (2026-04-19)**: 9 crashes in 50h on Apr 06 nightly. **Real root cause**: `SystemError: PyCFunction with class but no METH_METHOD flag` at `shm_broadcast.py:72` in `with _memory_fence_lock:` (a vanilla `threading.Lock`). Same bug as our own [issue #35104](https://github.com/vllm-project/vllm/issues/35104) (filed Feb 2026 for GLM-4.7-Flash idle crashes), but now fires UNDER LOAD on Qwen3.6 — keepalive sidecar not enough. Surface symptom (`shm_broadcast.py:681 No available shared memory broadcast block found in 60 seconds` → 3x → `EngineDeadError`) **looks identical** to the FlashInfer GDN deadlock from #37729 / #36921 / #35465 but the actual stack trace shows a different bug. `memory_fence()` was added by PR #30407 (Dec 2025) and extended by PR #32022 (Jan 2026). **PR #28053 did NOT fix this** (only removed busy-loop in idle reader — memory note correction). **No upstream fix in flight** as of 2026-04-19; design (per-op `threading.Lock` acquire as memory barrier) is fragile under runtime C-extension loads. Mitigations applied: (1) `--gdn-prefill-backend triton` (kept defensively, doesn't fix the crash), (2) **`--no-enable-flashinfer-autotune`** added 2026-04-19 16:05 UTC — hypothesis: FlashInfer JIT autotune dlopens new `.so` mid-runtime → corrupts CPython `_thread.lock` descriptor. Watch 24-48h. NOTE: there is NO env var for autotune — only the CLI flag on KernelConfig (we tried `VLLM_USE_FLASHINFER_AUTOTUNE=0` first, vLLM reported "Unknown environment variable").

### Deployment

```powershell
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen36-moe.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-qwen36-moe
```

### Key vLLM Flags
```yaml
--model cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit
--served-model-name qwen3.6-35b-a3b
--tensor-parallel-size 2
--enable-expert-parallel          # EP=2: 128/256 experts per GPU
--gdn-prefill-backend triton      # Workaround shm_broadcast deadlock (vLLM #37729, added 2026-04-19 after 8 crashes/48h)
--gpu-memory-utilization 0.85      # 0.92/0.88 OOM: Marlin MoE needs 852-994 MiB variable temp allocs
--max-model-len 262144            # Full native 262K context
--kv-cache-dtype fp8              # FP8 KV: 322K tokens (2x vs auto)
--dtype auto                      # MUST be auto (not half) for vision encoder BF16 compat
--max-num-batched-tokens 32768
--max-num-seqs 64
--enable-prefix-caching
--tool-call-parser qwen3_coder    # Qwen3.6 function calling (XML format)
--reasoning-parser qwen3          # <think>...</think> extraction
--distributed-executor-backend mp
--default-chat-template-kwargs '{"preserve_thinking":true}'  # Server-side default: multi-turn thinking retention
--limit-mm-per-prompt '{"image":4,"video":0}'
--mm-processor-kwargs '{"max_pixels":774000}'
--skip-mm-profiling               # Required: avoids dtype mismatch during profiling
```

### Environment Variables
```yaml
VLLM_MARLIN_USE_ATOMIC_ADD=1      # Optimized Marlin kernel accumulation
VLLM_USE_DEEP_GEMM=0              # Not needed for AWQ
OMP_NUM_THREADS=4                 # CPU parallelism for scheduling
VLLM_USE_FLASHINFER_MOE_FP16=1    # INERT on this deployment — see correction below
```

**Correction (2026-08-11)**: `VLLM_USE_FLASHINFER_MOE_FP16` is read **only** by
`model_executor/layers/fused_moe/oracle/unquantized.py` — it applies to the **unquantized** MoE path.
Our model is AWQ INT4, so this variable has **never had any effect on this deployment**, under
Genesis or stock. The "+110% MoE" figure previously attributed to it came from a different context
and is not reproducible here. Verified by reading the source inside our own Genesis image. Dropped
from the stock profile along with `VLLM_MARLIN_MOE_BLOCK_SIZE_M` and `VLLM_USE_FLASHINFER_MOE_FP8`
(v0.27.0 selects the MoE path via `KernelConfig.moe_backend`, not env vars).

### Thinking Modulation
To disable thinking per-request (clean, direct responses):
```json
{
  "model": "qwen3.6-35b-a3b",
  "messages": [...],
  "chat_template_kwargs": {"enable_thinking": false}
}
```
**IMPORTANT**: `chat_template_kwargs` must be a **top-level** field in the request body, NOT inside `extra_body`.

**NEW `preserve_thinking` (Qwen3.6)**: Retains `<think>...</think>` blocks from assistant message history across turns — enables iterative reasoning without redo overhead. **Enabled by default server-side** via `--default-chat-template-kwargs '{"preserve_thinking":true}'` so ALL clients benefit automatically. To opt out per-request: `"chat_template_kwargs": {"preserve_thinking": false}`.

**Reasoning field**: With thinking enabled, the parser separates reasoning into the `reasoning` field (NOT `reasoning_content`, which is always `null`). Both streaming and non-streaming work correctly.

### Performance (Benchmark 2026-04-17, FP8 KV, 262K context, Apr 06 nightly)

| Metric | Qwen3.6-35B-A3B | Qwen3.5-35B-A3B (previous) | Improvement |
|--------|:---:|:---:|:---:|
| Decode speed | **107.0 tok/s** | 86.2 tok/s | **+24%** |
| Thinking decode | **116.5 tok/s** | ~96 tok/s | **+21%** |
| Concurrent 5 users | **369.4 tok/s** | 311.2 tok/s | **+19%** |
| Tool calling | **0.47s** | 0.91s | **-48%** |
| KV cache tokens | 322K (0.85) | 335K | -4% |
| Context | 262K | 262K | = |
| Vision | Yes | Yes | = |
| Thinking | Yes + preserve | Yes | + preserve_thinking |

**Upstream quality improvements (Qwen Team blog)**:
- SWE-bench: 70.0% → **73.4%** (+3.4 pts)
- Terminal-Bench: 40.5% → **51.5%** (+11 pts)
- NL2Repo: 20.5% → **29.4%** (+8.9 pts)
- QwenWebBench: 978 → **1397** (+43%)

### Locally Measured Quality (Benchmark 2026-04-18, AWQ 4-bit)

| Benchmark | Qwen3.6-35B-A3B | Qwen3.5-35B-A3B | Δ |
|---|:---:|:---:|:---:|
| **GSM8K** (math, 1319 q) | 87.6% (1155/1319) | 88.0% (1132/1286) | -0.4 pts (3.6 has **0 errors** vs 33) |
| **IFEval** (instruction, 541 q) | 87.6% (474/541) | 88.5% (476/541) | -0.9 pts (3.6 has **0 errors** vs 3) |
| **MMStar** (vision, 1500 q) | **55.7%** (836/1500) | 53.2% (798/1500) | **+2.5 pts** |
| **MME total** (vision, 2374 q) | 1273.6 | 1294.7 | -1.6% (text_translation -15 pts is the main contributor) |
| MME perception | 918.6 | 926.8 | -0.9% |
| MME cognition | 355.0 | 367.9 | -3.5% |
| **Tool calling accuracy** (12 scenarios) | 83.3% (10/12, 2 intelligent refusals) | not measured | new |
| **Repetition 4-gram** (instruct preset) | 0.028 | 0.042 | **-33%** (less repetition) |
| **TTR diversity** (instruct preset) | 0.78 | 0.54 | **+44%** (more diverse) |

**Key findings:**
- Math/instruction quality essentially unchanged (-0.4 / -0.9 pts within statistical noise) but with **0 errors** vs 33+3 for 3.5 → much more reliable
- Vision: MMStar gains 2.5 pts; MME slightly down (-1.6%) driven by `text_translation` regression (95% → 80%, single category, 40 questions only — investigate if multilingual workloads affected)
- Repetition / lexical diversity meaningfully improved (instruct preset)
- Tool calling: model shows judgment (refused to call `get_weather` when temp already given, refused `calculator` for `sqrt(144)`)
- Upstream SWE-bench / Terminal-Bench / NL2Repo gains NOT yet locally verified — those require dedicated agent harnesses

### Comparison with All Previous Deployments

| | **Qwen3.6-35B-A3B** | Qwen3.5-35B-A3B | GLM-4.7-Flash | Qwen3-Coder-Next |
|---|---|---|---|---|
| Single user tok/s | **107** | 86 | 55 | 5-6 |
| Concurrent tok/s | **369** | 270 | 216 | 21.6 |
| Tool call | **0.47s** | 0.91s | 1.44s | N/A |
| GPUs used | 2 | 2 | 2 | 3 |
| Context | **262K** | 262K | 128K | 65K |
| KV cache | 322K | 335K | 222K | ~65K |
| SWE-bench (upstream) | **73.4%** | 69.2% | 59.2% | 70.6% |
| GSM8K (local AWQ) | 87.6% | 88.0% | n/a | n/a |
| IFEval (local AWQ) | 87.6% | 88.5% | n/a | n/a |
| MME total (local AWQ) | 1273.6 | 1294.7 | n/a | n/a |
| MMStar (local AWQ) | **55.7%** | 53.2% | n/a | n/a |
| Vision | Yes | Yes | No | No |
| preserve_thinking | **Yes** | No | No | No |

### Claude Code Integration

Students connect via `ANTHROPIC_BASE_URL`:
```bash
export ANTHROPIC_BASE_URL="https://api.medium.text-generation-webui.myia.io"
claude --model qwen3.6-35b-a3b
```

