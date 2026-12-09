# Modèles et historique du dépôt (déplacé de CLAUDE.md le 09/12/2026)

## OmniCoder-9B Deployment (Current GPU 2 Model)

### Model Overview

**OmniCoder-9B** ([Tesslate/OmniCoder-9B](https://huggingface.co/Tesslate/OmniCoder-9B)) is the **current model** on GPU 2 (port 5001) since 2026-03-28. A Qwen3.5-9B finetune specialized for agentic coding. Key features:
- **Architecture**: Qwen3.5-9B dense, hybrid Gated Delta Networks + standard attention
- **Training**: 425K+ agentic coding trajectories (Claude Opus, GPT-5.3, Gemini 3.1 Pro)
- **Thinking mode**: `<think>...</think>` reasoning chains
- **Vision**: Images, documents (vision encoder preserved in BF16)
- **Tool calling**: `qwen3_coder` parser (XML format: `<function=name><parameter=key>value</parameter>`)
- **Context**: 262K native, configured at 131072 (VRAM constraint)
- **License**: Apache 2.0
- **Quantization**: AWQ 4-bit from [cyankiwi/OmniCoder-9B-AWQ-4bit](https://huggingface.co/cyankiwi/OmniCoder-9B-AWQ-4bit)

### Custom Dockerfile Required

Qwen3.5 dense models use `model_type: qwen3_5` and `TokenizersBackend`, which require `transformers >= 5.0`. vLLM nightly ships `transformers 4.57.6`. Custom `Dockerfile.omnicoder` adds the layer:
```dockerfile
FROM vllm/vllm-openai:nightly
RUN pip install --no-cache-dir "transformers>=5.0" "tokenizers>=0.21" "huggingface_hub>=0.30"
```

### Key vLLM Flags
```yaml
--model cyankiwi/OmniCoder-9B-AWQ-4bit
--served-model-name omnicoder-9b
--gpu-memory-utilization 0.85          # 0.88 OOM with Kokoro TTS on same GPU
--max-model-len 131072
--kv-cache-dtype fp8
--dtype auto                           # MUST be auto for BF16 vision encoder
--tool-call-parser qwen3_coder         # XML format, NOT hermes
--reasoning-parser qwen3
--trust-remote-code
--enable-prefix-caching
--skip-mm-profiling
```

### Performance (Benchmark 2026-03-28, fresh compile cache)

| Metric | OmniCoder-9B | ZwZ-8B (previous) |
|--------|:---:|:---:|
| Decode tok/s | **96-107** | 90-118 |
| Vision tok/s | **90-105** | 90-118 |
| Concurrent 5 text | **293 tok/s agg** | N/A |
| Tool call latency | **1.09s** | N/A (hermes) |
| Thinking mode | Yes | No |

**CRITICAL**: torch.compile cache corruption causes 10-15x slowdown (7-10 tok/s instead of 90-107). Fix: `docker volume rm profiles_vllm-compile-cache-omnicoder` and restart. Fresh compile takes ~150s.

### Quality Benchmarks (2026-03-28, vs ZwZ-8B)

| Benchmark | OmniCoder-9B | ZwZ-8B | Delta |
|-----------|:---:|:---:|:---:|
| **MME Total** | **1258.5** | 1248.1 | **+10.4** |
| MME Perception | 907.8 | 889.5 | +18.3 |
| MME Cognition | 350.7 | 358.6 | -7.9 |
| **MMStar** | 58.5% | **63.0%** | -4.5 pts |
| OCR | **97.5%** | 82.5% | **+15 pts** |
| code_reasoning | 87.5% | **95.0%** | -7.5 pts |

### Deployment (ARCHIVED 2026-04-30 — GPU 2 freed for CoursIA trainings)

OmniCoder profile + Dockerfile archived to `myia_vllm/archives/2026/mini-omnicoder.yml.archived-2026-04-30` and `Dockerfile.omnicoder.archived-2026-04-30`. To restore (NOT recommended without coordinating with CoursIA training queue):

```powershell
# Restore profile from archive first
git mv myia_vllm/archives/2026/mini-omnicoder.yml.archived-2026-04-30 myia_vllm/configs/docker/profiles/mini-omnicoder.yml
git mv myia_vllm/archives/2026/Dockerfile.omnicoder.archived-2026-04-30 myia_vllm/configs/docker/Dockerfile.omnicoder
docker compose -f myia_vllm/configs/docker/profiles/mini-omnicoder.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-mini-omnicoder
```



## ZwZ-8B (Replaced by OmniCoder-9B)

### Model Overview

**ZwZ-8B** ([inclusionAI/ZwZ-8B](https://huggingface.co/inclusionAI/ZwZ-8B)) was the vision model on GPU 2 (port 5001) from 2026-02-16 to 2026-03-28. Replaced by OmniCoder-9B. A Qwen3-VL-8B-Instruct finetune specialized for fine-grained visual perception. Key features:
- **Single-pass inference**: No iterative zooming like "Thinking-with-Images" methods
- **Region-to-Image Distillation**: Trained with Qwen3-VL-235B and GLM-4.5V as teachers
- **Training data**: 74K VQA samples from inclusionAI/ZwZ-RL-VQA
- **License**: Apache 2.0

### Differences from Qwen3-VL-8B-Thinking

| Feature | Qwen3-VL-8B-Thinking | ZwZ-8B |
|---------|---------------------|--------|
| Reasoning mode | ✅ deepseek_r1 parser | ❌ None |
| Fine-grained vision | Standard | Optimized |
| Tool calling | ✅ hermes | ✅ hermes |
| Single-pass inference | Yes | Yes |

### Quantization (Required)

ZwZ-8B is only available in BF16 (~17GB). Must create AWQ 4-bit for deployment:

```bash
# Create llmcompressor environment
conda create -n llmcompressor python=3.11 -y
conda activate llmcompressor
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cu124
pip install "llmcompressor>=0.9.0" "transformers>=4.48.0" accelerate datasets

# Run quantization (30-60 min)
python myia_vllm/scripts/quantization/quantize_zwz_8b.py \
  --model-id inclusionAI/ZwZ-8B \
  --output-dir ./models/ZwZ-8B-AWQ-4bit \
  --num-samples 512
```

**Critical**: Vision encoder (ViT) is excluded from quantization - kept in BF16 to preserve visual accuracy.

### Deployment

```powershell
# Switch from mini-solo (Qwen3-VL-Thinking) to ZwZ
docker compose -f myia_vllm/configs/docker/profiles/mini-solo.yml down
docker compose -f myia_vllm/configs/docker/profiles/mini-zwz.yml --env-file myia_vllm/.env up -d

# Monitor startup
docker logs -f myia_vllm-mini-zwz
```

### Key vLLM Flags for ZwZ-8B
```yaml
--model ./models/ZwZ-8B-AWQ-4bit
--served-model-name zwz-8b
--gpu-memory-utilization 0.88
--max-model-len 131072
--kv-cache-dtype fp8
--tool-call-parser hermes
# NO --reasoning-parser (ZwZ has no thinking mode)
```



## Qwen3.5-35B-A3B (Archived 2026-04-17)

Replaced by Qwen3.6-35B-A3B on 2026-04-17. Profile archived to `myia_vllm/archives/2026/medium-qwen35-moe.yml.archived-2026-04-17`. Key specs: 35B MoE (3B active), hybrid GDN+Gated Attention, AWQ 4-bit, 86 tok/s decode, 269 tok/s concurrent, FP8 KV 335K tokens, SWE-bench 69.2%, IFEval 88.5%, GSM8K 88.0%, MME 1294.7, MMStar 53.2%. Tool parser: `qwen3_coder`, reasoning: `qwen3`. Image: `nightly-f6983f01de2bf2e92ab468fa735ebac39cddd670` (Apr 06).



## GLM-4.7-Flash (Archived)

Replaced by Qwen3.5-35B-A3B on 2026-02-25. Profile archived 2026-04-24 at `myia_vllm/archives/2026/profiles_legacy/medium-glm.yml`. Requires custom Dockerfile for `transformers >= 5.0`. Key specs: 31B MoE, 3B active, MLA attention (~54 KB/token KV), 56 tok/s decode, 197 tok/s concurrent, SWE-bench 59.2%. No vision support. Tool parser: `glm47`, reasoning: `glm45`.



## Qwen3-Coder-Next (Archived)

Archived to `medium-coder.yml`. Pipeline Parallelism (PP=3) caused severe pipeline bubbles (~66% GPU idle), limiting throughput to 5-6 tok/s. Key issues:
- TP=3 fails: `intermediate_size=8192` not divisible by 3
- TP=2 OOM: 46GB model doesn't fit in 48GB (2x24GB)
- PP=3: only viable option but pipeline bubbles destroy autoregressive performance



## Project History & Context

This repository has been maintained primarily by Roo (another AI agent) through 20+ documented missions. Key milestones:
- Missions 1-15: Initial setup, Qwen3 integration, optimization
- Missions 16-17: Vision model support (Qwen3-VL-32B)
- Missions 18-21: FP8 investigations, structure consolidation
- Mission 22+: Migration to Qwen3-Coder-Next (archived)
- Mission 23+: Migration to GLM-4.7-Flash for better performance

Legacy `myia-vllm/` directory has been archived to `myia_vllm/archives/legacy_myia-vllm_*/`.

