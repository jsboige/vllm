# TurboQuant k8v4 — tentative et rejet (déplacé de CLAUDE.md le 09/12/2026)

## TurboQuant K8V4 Migration Attempt (2026-05-06, REJECTED)

### Why we tried
PR [#39931](https://github.com/vllm-project/vllm/pull/39931) "TurboQuant: support hybrid models and uniform quantization" merged upstream 2026-05-05 00:14 UTC (commit `4f2af1a7c`). This unblocks `--kv-cache-dtype turboquant_k8v4` for hybrid GDN+attention models — Qwen3.6 family included.

### What we tested

**Attempt 1: Qwen3.6-27B Dense + TurboQuant K8V4** — Booted cleanly. Bench tripped all 3 of the migration plan's "consider rollback" thresholds:

| Metric | 27B Dense + TurboQuant | MoE 35B-A3B (baseline) | Δ |
|---|:---:|:---:|:---:|
| Decode tok/s (single, no thinking) | 52-54 | 107 | **-50%** |
| Decode tok/s (thinking) | 50.5 | 116.5 | **-57%** |
| 5 concurrent (aggregate) | 189 | 369 | **-49%** |
| Tool call latency | 0.66s | 0.47s | +40% |
| KV cache size | 516K tokens | 322K | +60% |
| Repetition 4-gram | 0.044 | 0.028 | **+59% worse** |
| GSM8K (300 samples) | 91.7% | 87.6% (full 1319) | +4.1pts (CIs overlap) |
| IFEval (300 samples) | 91.0% | 87.6% (full 541) | +3.4pts (CIs overlap) |

Quality gains within sampling noise on the benchmarks we ran locally. Profile archived to `myia_vllm/archives/2026/medium-qwen36-27b.yml.rejected-2026-05-06`.

**Attempt 2: Qwen3.6-35B-A3B MoE + TurboQuant K8V4** (same image, switch model + add `--enable-expert-parallel`) — Booted cleanly with **1,494,999 tokens KV cache (+4.6× vs FP8 baseline 322K)**, hybrid layer detection `[3, 7, 11, 15, 19, 23, 27, 31, 35, 39]` (10/40), Marlin MoE active, EP=2 working.

EngineCore crashes on first chunked-prefill continuation request (~30K-token prompt from real OWUI traffic):
```
AssertionError: Workspace is locked but allocation from
'turboquant_attn.py:720:_continuation_prefill' requires 29.73 MB,
current size is 16.31 MB. Workspace growth is not allowed after locking.
```

Already filed upstream as [vllm#41726](https://github.com/vllm-project/vllm/issues/41726) (filed 2026-05-05 by `jhsmith409`). Bug is **not hybrid-specific** and **predates #39931** — bisected to pre-merge nightly on plain dense Qwen3-4B and Llama-3.1-8B. Candidate fix: PR [#40798](https://github.com/vllm-project/vllm/pull/40798) "Share decode scratch workspace across layers" — **CLOSED WITHOUT MERGE on 2026-05-30** (REST-verified 2026-11-05: `state=closed`, `merged_at=null`), no replacement PR tracked. [Our reproduction comment](https://github.com/vllm-project/vllm/issues/41726#issuecomment-4389387531) confirms the bug persists post-#39931 merge on hybrid MoE + Ada hardware.

### Rollback completed (2026-05-06)
Restored MoE + FP8 KV with proven baseline image `vllm-qwen36-shmpatched:nightly-f6983f01d-patched1` (Apr 06 nightly, stable since 2026-04-19). The TQ image (`vllm-qwen36-tq:nightly-e47c98ef-patched1`) and Dockerfile (`Dockerfile.qwen36-tq`) **retained**, but the old trigger "re-test once #40798 merges" is **dead** (#40798 closed non-merged 2026-05-30). TurboQuant k8v4 is dominated by nvfp4 on this host anyway (−33 % at N=1): do not re-test.

To re-test TurboQuant later:
1. Edit [medium-qwen36-moe.yml](myia_vllm/configs/docker/profiles/medium-qwen36-moe.yml) line 36 → `image: vllm-qwen36-tq:nightly-e47c98ef-patched1`
2. Edit line 51 → `--kv-cache-dtype turboquant_k8v4`
3. `docker compose down && docker compose up -d`

