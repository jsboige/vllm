# `CLAUDE.md` du dépôt avant allègement — archive à l'identique (15/12/2026)

> **Statut** : archive de référence, congelée. Le `CLAUDE.md` actif a été raccourci le 15/12/2026 (amincissement du harnais, demande user) : il garde les règles, les commandes, les chiffres courants et des pointeurs. Ce fichier conserve le texte intégral d'avant allègement, **recopié à l'identique** (commit `b2cd1bf157`, 200 lignes, 25,511 octets, sha256 `de7602ac16b8378f4e07791ce38e2e8c66efaf9dffda5e572f1d674191c983b4`). Les renvois « archive § <titre> » du fichier actif désignent les sections de ce texte.

**Ce que dit ce texte** : chaque passage daté (« mesuré le … ») décrit ce qui a été mesuré ce jour-là ; les heures sont en UTC (suffixe `Z`) sauf mention contraire ; les faits propres à l'ancienne prod Swift (tier KV, `/dev/shm` à 32 Go, gpu-util 0,71) décrivent **le rollback**, la prod étant Qwen4 depuis le 13/12/2026 23:05:36Z.

---

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Self-Maintenance Instructions

**You MUST keep this file and your memory (`MEMORY.md`) up to date as you work.** Do not wait for the user to ask:
- After completing a significant task (optimization, config change, benchmark), update the relevant sections of CLAUDE.md and MEMORY.md immediately
- Update performance numbers when you measure new benchmarks
- Record what you tested and rejected (with reasons) so you don't repeat failed experiments
- Update the "Current State" section at the bottom when the deployment changes
- Before ending a session, verify both files reflect the current state of the project

## Project Overview

Fork vLLM + `myia_vllm/` : auto-hébergement d'LLM sur **3× RTX 4090** (72 Go de VRAM), API compatible OpenAI exposée via le proxy `*.text-generation-webui.myia.io`.

**Prod (13/12/2026, depuis 23:05:36Z)** : **Qwen4-35B-A3B** — `cyankiwi/Qwen4-35B-A3B-QAT-HAWQ` (W4A16, KV fp8, révision `dce1f6df`), TP=2 sur GPU 0/1, `:5002`, **image amont `vllm/vllm-openai:nightly-5a571ad7`** (0.35.0rc1.dev892, **aucune pièce maison**), profil **`medium-qwen4-35b-a3b.yml`**, gpu-util **0,86** (abaissé le 14/12 11:37Z sur GO user ; était 0,88), `max-num-seqs 32`, contexte 262K, classe T3 (`--engram-config.disk_offload false` + `VLLM_WSL2_ENABLE_PIN_MEMORY=1`, table PLE épinglée en RAM hôte ≈ 32 GiB), **phase 1 sans tiers KV offload** (cache de préfixe GPU seul), noms servis `qwen4-35b-a3b` + alias `qwen3.6-35b-a3b` et `swift-1.5-27b` (les appelants ne changent rien). Mesuré à la bascule (0,88) : KV 1 270 828 jetons, porte débit 93,9 tok/s (Swift : 57,8), marge GPU 0 ≈ 690 MiB en régime (23 870 / 24 564 MiB) ; **au redémarrage du 14/12 11:37Z à 0,86 : KV 1 187 246 jetons (−85 482), à froid 22 483 / 21 694 MiB, en régime 23 207-23 223 / 22 406-22 418 MiB ⇒ marge GPU 0 ≈ 1,3 GiB**. **GPU 2 appartient à CoursIA.** **Rollback armé = l'ancienne prod** : profil `medium-swift15-27b-fstier.yml` + image overlay `vllm-openai-v0340-fsadmit:v1` (Swift-1.5-Qwen3.8-27B W4A16-AWQ + KV NVFP4, gpu-util 0,71, tiers GPU→RAM (32 GiB)→fs, filtre d'admission fs `MYIA_FS_ADMIT_MIN_HITS=2`) ; puis modèle `medium-qwen36-stock-tq.yml`.

**Rejeté après mesure** (détail : `myia_vllm/_iteration_log/` et les fiches mémoire) : Genesis (retiré 08/11), TurboQuant k8v4 (−33 % N=1), toute la famille spec-dec — **CLOSE 0/5** (DFlash −15 % à 5 utilisateurs, DSpark −33 % N=16, MTP −36 % mono-flux), K2-Horizon (garé), Inkling 2 Mini (outils 81 vs 100 %).

**Quants Qwen4 — mesures des 13/12 (fenêtres 3 à 6 ; détail `myia_vllm/_iteration_log/qwen4_35b_a3b_prep/NOTES.md`)** : en débit mesuré, **le quant de la base `Qwen/Qwen4-35B-A3B` sort devant** — `cyankiwi/Qwen4-35B-A3B-QAT-HAWQ` (fenêtre 5 : ×1,63 en requête unique, ×1,54-1,56 à N=16 face à Swift ; **servi en prod**) contre le finetune Swift-Qwen4 `ultimaterex/Swift-Qwen4-35B-A3B-W4A16-AutoRound` (fenêtre 6 : ×0,92-0,97 et ×1,29-1,34 ; cause de l'écart non établie, créneaux différents) et `Tech2wild/…-W4A16-FP8PLE` (fenêtre 4 : ×1,54 à vide, sous charge externe). **Qualité** : mesurée le 14/12 sur Qwen4 seul (banc ci-dessous) ; les quants ne sont pas comparés dans les mêmes conditions. Écartés au tri : `derikn` (PLE BF16 = 38,19 Go ⇒ mur RAM hôte), `nokeepai` NVFP4 (W4A4, pas de voie rapide SM89), `Nanbeige4.3-3B` / `SenseNova-Loop-9B` (arch/backend absents). **Non mesuré sur la prod** : comportement au fil des heures, vision, KV NVFP4. **Banc du 14/12** (suite pré-enregistrée, `myia_vllm/scripts/testing/bench_qwen4_serving.py` et `bench_qwen4_capabilities.py` ; détail `_iteration_log/qwen4_35b_a3b_prep/BENCH_20261214.md`) : servicing **55,5-74,9 tok/s** mono-flux et **526,9 tok/s** agrégés à N=16 sous charge long-contexte, cache de préfixe **×5,4** sur le TTFT ; capacités **33/34** (outils 6/6, JSON 4/4, raisonnement 6/6, Python exécuté 4/4, contexte 24K 2/2, **Rust compilé 8/8** avec et sans raisonnement, boucle d'outils multi-tours 3/3) ; seul échec : consigne « exactement 5 mots » (4 produits). Aucune base Swift sur cette suite — elle est rejouable sur le profil de rollback si une fenêtre est accordée. La prod tournant sur l'image amont, **le filtre d'admission fs et le correctif de course du fork ne sont plus en service** (à réévaluer avec les tiers, en phase 2). **Phases suivantes, sur GO** : phase 2 = tiers KV offload pour Qwen4 ; fenêtre pour un finetune « optimisé » (`AdrienBrault/ThinkingCap-Qwen4-35B-A3B-NVFP4A16-4o6-FP8-15-24`, 50,5 Go, compressed-tensors : débit sur SM89 non mesuré). **Veille amont outillée** : liste fermée de 30 artefacts (`myia_vllm/configs/qwen4_upstream_watch.json` : quants et finetunes de la base, quants Swift-Qwen4 et ThinkingCap, révision d'Adaptive-Looped — un sidecar de boucle de 0,1 Go plus du code de plugin vLLM tiers, à lire avant toute fenêtre —, révisions épinglées, amont vLLM) + `myia_vllm/scripts/testing/qwen4_upstream_watch.py` (`SAME`/`WAKE`/`ERR`, exit 0/1/2, `--qualify`), lancée à chaque cycle de surveillance ; un `WAKE` se qualifie avant toute décision, `--write-baseline` seulement après action, sur branche + PR.

**Chronologie, incidents, mesures historiques** : [`docs/history/project-overview-history.md`](myia_vllm/docs/history/project-overview-history.md).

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

### Deployment

```powershell
# Start Qwen4-35B-A3B (primary model, GPUs 0,1, prod since 2026-12-13, upstream nightly image, no KV offload tier)
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen4-35b-a3b.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-qwen4-35b-a3b

# Rollback to Swift-1.5-Qwen3.8-27B (armed, the prod until 2026-12-13): swap profiles, same port/keys/aliases
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen4-35b-a3b.yml --env-file myia_vllm/.env down
docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env up -d

# Legacy: Qwen3.6-35B-A3B MoE + FP8 KV (pre-08-11 baseline, superseded)
docker compose -f myia_vllm/configs/docker/profiles/medium-qwen36-moe.yml --env-file myia_vllm/.env up -d
docker logs -f myia_vllm-medium-qwen36-moe

# To re-test TurboQuant once upstream PR #40798 merges:
# 1. Edit medium-qwen36-moe.yml: image → vllm-qwen36-tq:nightly-e47c98ef-patched1
#    and --kv-cache-dtype fp8 → --kv-cache-dtype turboquant_k8v4
# 2. docker compose down + up -d
# (Image already local; rolled back 2026-05-06 due to upstream issue #41726)

# Legacy: GLM-4.7-Flash (archived 2026-04-24, requires custom image build first)
# docker compose -f myia_vllm/archives/2026/profiles_legacy/medium-glm.yml build
# docker compose -f myia_vllm/archives/2026/profiles_legacy/medium-glm.yml --env-file myia_vllm/.env up -d
```

### Testing

```powershell
# Benchmark GLM-4.7-Flash (A/B benchmark tool, supports any backend name)
python myia_vllm/scripts/testing/benchmark_llamacpp_vs_vllm.py --backend vllm
python myia_vllm/scripts/testing/benchmark_llamacpp_vs_vllm.py --compare

# Benchmark Qwen3.5 MoE
python myia_vllm/scripts/testing/benchmark_coder_next.py --model qwen3.5-35b-a3b

# Run all tests
.\myia_vllm\run_all_tests.ps1

# Quick API test
python myia_vllm/scripts/python/tests/test_qwen3_tool_calling.py
```

### Grid Search Optimization

```powershell
# Run configuration optimization
.\myia_vllm\grid_search_optimization.ps1
```

## Architecture

### Docker Deployment Pattern

Qwen3.5-35B-A3B uses the official `vllm/vllm-openai:nightly` image directly (no custom Dockerfile needed).

GLM-4.7-Flash (legacy) used a custom Dockerfile (`Dockerfile.glm-flash`) with `transformers >= 5.0` for `glm4_moe_lite` architecture support.

### GPU Assignment

| Service | GPUs | Port | Model | Profile |
|---------|------|------|-------|---------|
| **medium-qwen4-35b-a3b** | **0,1** | **5002** | **Qwen4-35B-A3B QAT-HAWQ W4A16 + fp8 KV** | **medium-qwen4-35b-a3b.yml** |
| medium-swift15-27b | 0,1 | 5002 | Swift-1.5-Qwen3.8-27B W4A16 + NVFP4 KV | medium-swift15-27b-fstier.yml (**armed rollback**, prod until 2026-12-13) |
| **embeddings-qwen3-4b-awq** (fleet embeddings, other machine) | **po-2023 GPU 0** (3080 Ti, pinned) | 8005 (public `embeddings.myia.io` via sidecar :8004) | Qwen3-Embedding-4B W4A16-AWQ, v0.23.0 pooling runner | embeddings-qwen3-4b-awq-po2026.yml (deployed on po-2023 since 2026-10-14 after po-2026 HW failure; runbook `myia_vllm/docs/embeddings-po2026-runbook.md`, seat doc `docs/seats/po2023-embeddings.md`; **garde de vivacité autonome** 5 min `Embeddings Liveness Guard` — PR #275, exécution depuis `D:\Production\Embeddings\bin\`, jamais depuis le worktree git) |
| medium-qwen36-moe | 0,1 | 5002 | Qwen3.6-35B-A3B-AWQ + FP8 KV | medium-qwen36-moe.yml (legacy baseline) |
| medium-qwen36-stock-tq | 0,1 | 5002 | Qwen3.6-35B-A3B + TurboQuant k8v4 | medium-qwen36-stock-tq.yml (**armed rollback**) |
| **GPU 2 — FULLY FREED 2026-05-01** | **2** | — | training jobs (CoursIA) | 78 MiB driver baseline only |
| medium-qwen36-27b | 0,1 | 5002 | Qwen3.6-27B-AWQ-INT4 + TQ K8V4 | archives/2026/medium-qwen36-27b.yml.rejected-2026-05-06 (rejected: -50% decode) |
| kokoro-tts (migrated to po-2023) | — | — | Kokoro TTS (67 voices) | now at `https://tts.myia.io/kokoro/v1` (po-2023, sleep mode) |
| mini-omnicoder | 2 | 5001 | OmniCoder-9B-AWQ-4bit | archived 2026-04-30 (GPU 2 freed for trainings) |
| medium-qwen35-moe | 0,1 | 5002 | Qwen3.5-35B-A3B-AWQ | archived 2026-04-17 (replaced by 3.6) |
| mini-zwz | 2 | 5001 | ZwZ-8B-AWQ-4bit | mini-zwz.yml (replaced by OmniCoder) |
| medium-glm | 0,1 | 5002 | GLM-4.7-Flash-AWQ | archives/2026/profiles_legacy/medium-glm.yml |
| medium-qwen35-dense | 0,1 | 5002 | Qwen3.5-27B-AWQ | medium-qwen35-dense.yml (rejected: too slow) |
| mini-solo | 2 | 5001 | Qwen3-VL-8B-Thinking-AWQ | mini-solo.yml (fallback) |

GPUs 0,1 are on faster PCIe bus. **GPU 2 fully freed 2026-05-01** (78 MiB driver baseline) for CoursIA training jobs (queue 5-7d, sprint sustainable + Sudoku large + RL extension). Previously: OmniCoder-9B + Kokoro TTS. OmniCoder archived 2026-04-30, Kokoro TTS migrated to po-2023 (`https://tts.myia.io/kokoro/v1`, sleep mode) on 2026-05-01 — 7/7 OWUI tenants switched, ai-01 compose service `kokoro-tts` removed.

### Environment Variables

Configuration via `myia_vllm/.env` (not tracked) based on `.env.example`:
- `HUGGING_FACE_HUB_TOKEN` - Required for model downloads
- `VLLM_API_KEY_*` - API keys per service
- `VLLM_MODEL_QWEN36_MOE` - Qwen3.6 MoE model (default: `cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit`)
- `VLLM_PORT_GLM` - Medium model port (default: 5002, shared by all medium profiles)
- `VLLM_MODEL_ZWZ` - ZwZ-8B model path (default: `./models/ZwZ-8B-AWQ-4bit`)

## Critical Configuration Notes

1. **Scheduler admission: keep the vLLM default `scheduler_reserve_full_isl=True`** (no `--no-scheduler-reserve-full-isl`). The default admits a waiting request only when its whole prompt fits in the KV cache; disabled, a ~200K request is admitted on its first 8192-token chunk and the engine regulates by preemption (66 preemptions/66 min, decode < 1 tok/s on 2026-10-24). Removed under Q32, record in `myia_vllm/_iteration_log/v0320_fstier/NOTES.md`. (The old "never `--enable-chunked-prefill`" rule dated from the V0 engine, which no longer exists; on V1 chunked prefill is the default and the flag is harmless.)

2. **CUDA graphs (PIECEWISE mode) work well at 0.85 gpu-memory-utilization** - Piecewise CUDA graphs have minimal overhead. **gpu-memory-utilization reduced 0.92→0.88→0.85**: Marlin MoE `fused_marlin_moe.py` needs 852-994 MiB variable temporary allocations (`intermediate_cache13`). At 0.85: 335K tokens KV cache (still >262K max-model-len), ~2.3 GiB headroom. Bug tracked in vLLM RFC [#27951](https://github.com/vllm-project/vllm/issues/27951) — no fix as of Feb 27 2026. **Do NOT use `--enforce-eager`** (tested: 3-4x slower on all metrics - 12 tok/s vs 45 tok/s decode).

3. **MLA backends on RTX 4090 don't support FP8 KV cache** - Use `--kv-cache-dtype auto` (not fp8). TRITON_MLA is the only working MLA backend on Ada Lovelace (SM89).

4. **MTP speculative decoding doesn't work with AWQ 4-bit** - 0% acceptance rate at 4-bit precision (tested on GLM-4.6-AWQ). MTP heads are part of the target model and get AWQ-quantized along with it; at 4-bit the auxiliary heads have insufficient capacity → noise predictions. **Only viable with FP8 or FP16 models.** **⚠️ Correction candidate (2026-11-05, upstream [#59040](https://github.com/vllm-project/vllm/pull/59040)): the "insufficient capacity" half is an unmeasured hypothesis, and a documented sibling bug reproduces its exact symptom with no quantization involved** — when `mtp.fc` is built with a quant linear method the checkpoint never wrote, it zero-initialises **silently** (`absmean=0.000000`, packed shape transposed), the drafter's hidden states are zero, argmax returns token 0 every step, and acceptance is **exactly 0.0%** while the target verifies everything so output stays correct. Reporter's measurement: MTP is a **−9% loss before**, **+22% after** the one-line fix. ⇒ any future "0% acceptance at 4-bit" reading must dump `fc` stats before blaming 4-bit capacity.

   **Correction (2026-09-23): the served checkpoint does carry an MTP layer.** Snapshot `00fcea2d` (23/07) of `cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit` has `mtp_num_hidden_layers: 1` and 2,321 `mtp.*` tensors. Attention and the shared expert are BF16; the 256 routed experts are AWQ INT4. The May note that the heads were stripped is obsolete. Acceptance on this checkpoint is **unmeasured**. The isolated MTP k=3 spike (roo-extensions #2433) was closed on 23/09 under the user's target of maximum concurrent access. Every spec-dec method measured on this host lost aggregate throughput under load (DFlash −15 % at 5 users, DSpark −33 % at N=16, MTP acceptance ÷1.6 under load on the 27B). TQ × MTP also degenerates silently (#53180), so MTP would force fp8 KV.

   **DSpark speculative decoding is NOT viable on this host (v0.28.0 / WSL2, verified 2026-09-02)**: the drafter for our exact target (`RedHatAI/Qwen3.6-35B-A3B-speculator.dspark`) loads, but DSpark selects the V2 model runner, which requires UVA (unified virtual addressing) — unavailable under WSL2 GPU passthrough (`RuntimeError: UVA is not available` at `buffer_utils.py:47`; same family as `pin_memory=False as WSL is detected`). Prod (TQ, batch 8192) runs the V1 runner and is unaffected. This is a WSL2-boundary environmental limit, not a vLLM bug; the V2-runner selection itself (what triggers it, whether a V1 override exists) is a separate open question. DSpark is not a candidate on this machine until that is resolved. **DFlash speculative decoding is architecturally different and DOES work with AWQ** — drafter is a separate 0.5B BF16 model with its own quantization config (vLLM `get_draft_quant_config()`), independent of target's quantization. Block diffusion approach generates K candidates per step. **Locally validated 2026-04-24**: 26-47% acceptance rate per-position on Qwen3.6-35B-A3B-AWQ-4bit target (4-7 tokens accepted per draft step). Single-user decode +23 to +94% but loses 5-user concurrent throughput (-15%) and context capacity (262K → 160K, since flash_attn rejects fp8 KV cache). Full bench and decision: [`docs/history/current-state-history.md`](myia_vllm/docs/history/current-state-history.md).

5. **Use `qwen3_coder` tool parser for Qwen3.5** and `qwen3` reasoning parser. Legacy: `glm47`/`glm45` for GLM-4.7-Flash.

6. **Use `--dtype auto` for Qwen3.5 models** - `--dtype half` causes dtype mismatch with BF16 vision encoder. `auto` resolves correctly.

7. **Credentials in `.env` were compromised** - Regenerate HuggingFace token and API keys before production deployment.

## Modèles archivés (détail hors chargement)

| Modèle | Pourquoi il n'est plus servi | Détail |
|---|---|---|
| OmniCoder-9B / ZwZ-8B | GPU 2 libéré pour CoursIA (05/2026) | [`legacy-models.md`](myia_vllm/docs/history/legacy-models.md) |
| Qwen3.5-35B-A3B | remplacé par Qwen3.6 le 17/04/2026 | idem |
| GLM-4.7-Flash | pas de vision, MLA | idem |
| Qwen3-Coder-Next | PP=3, bulles de pipeline (5-6 tok/s) | idem |
| Qwen3.6-35B-A3B MoE (+ TQ k8v4) | remplacé par Swift le 25/09/2026 ; **reste le rollback armé** | [`qwen36-moe-deployment.md`](myia_vllm/docs/history/qwen36-moe-deployment.md) |
| TurboQuant k8v4 | −33 % N=1, dominé par NVFP4 | [`turboquant-k8v4-attempt.md`](myia_vllm/docs/history/turboquant-k8v4-attempt.md) |
| Missions Roo 1-23, history du dépôt | — | fin de [`legacy-models.md`](myia_vllm/docs/history/legacy-models.md) |

## Exploitation — détail hors chargement

- **Sampling, wrappers OWUI (tables de calibration Q4, 2026-03-08)** : [`sampling-middleware-sk-agent.md`](myia_vllm/docs/history/sampling-middleware-sk-agent.md).
- **Middleware de journalisation** (désactivé en prod : −40-65 % de débit) : même fichier.
- **Serveur MCP sk-agent** (`ask`, `analyze_image`, config, enregistrement) : même fichier.

## Current State (14/12/2026, 10:05Z)

**Prod** : `myia_vllm-medium-qwen4-35b-a3b` sur `:5002`, health 200 (14/12 11:47Z, 3,3 ms), `RestartCount=0`, `StartedAt` **14/12 11:37:13Z** (4ᵉ boot de Qwen4 : bascule 13/12 22:59:29Z, deux WEDGE le 14/12 à 07:57Z et 08:19Z redémarrés par le watchdog in-stack, puis **fenêtre annoncée 11:37:02Z → 11:42:29Z à gpu-util 0,86 sur GO user**), KV **1 187 246 jetons** (1 272 728 aux boots précédents, 1 270 828 à la bascule), 0 OOM, 0 préemption, sonde de décodage OK toutes les 30 s depuis 11:43:08Z. Sidecars : `myia_vllm-watchdog-qwen4-35b-a3b`, `myia_vllm-wedge-telemetry-qwen4`. **Compteurs remis à zéro à chaque boot** (formule canonique du ratio de préfixe : Σ `prompt_tokens_cached_by_source_total{device,host,disk,p2p}` / `prefix_cache_queries_total` ; `prefix_cache_hits_total` compte le **device seul** ; sans tier offload, la source `device` est la seule alimentée).

**✅ INCIDENT DU 12/12 (16:14Z → 22:39Z, causé par cette lane) — CLOS par le redémarrage de Docker Desktop (geste du user, Q95)** : un téléchargement de checkpoint monté sous la forme `//wsl.localhost/Ubuntu/…` a écrit **35,2 Gio dans la RAM de la VM** (couche racine de docker-desktop, `/run/rootfs.upper`). `earlyoom` (Ubuntu) a tiré **1 058 SIGTERM, 0 SIGKILL** (dont 342 sur des étapes de jobs CI CoursIA) et tué à 17:23:24Z l'agent des liaisons `\\wsl.localhost\Ubuntu` (prod vivante mais non recréable). **Porteur des pages jamais identifié** (182 inodes, aucun descripteur ni mapping). Le redémarrage a **tout** rendu : `/run` 596 Ko, swap 14/32 Go, `earlyoom` muet depuis 22:39Z, liaisons Ubuntu rétablies, PostgreSQL revenu seul. Coût : `:5002` coupé **≈ 4 min 30 s**, 1 requête en 500. Le geste répare, il ne protège pas : le téléchargeur de la fenêtre 5 porte une **garde fail-closed** (`.tmp/qwen4_w5/dl_guard.sh`). Détail et règles : NOTES § « INCIDENT » du 12/12, spec §5octies.

**⚠️ Indisponibilités depuis le 12/12** : (1) **02:11:36Z → 07:56:50Z (345 min)** — redémarrage Windows Update (02:00Z, KB5135566 + KB5137299) ; la prod **ne revient pas seule** après un redémarrage de ce siège : ses bind mounts pointent dans la distribution WSL **Ubuntu**, absente au boot ⇒ `bind source path does not exist`, et ni le `trap restore` d'une fenêtre ni le filet planifié ne passent (checklist : `.claude/commands/vllm-surveillance.md` §5septies). (2) 01:34:03Z → 01:42:35Z — fenêtre lancée sans `W3_DRY=1` (§5sexies). (3) 10:46:37Z → 11:06:41Z (20 min) — fenêtre d'évaluation Qwen4 n° 3, annoncée. (4) 15:24:47Z → 15:45:23Z (20 min 36 s) — fenêtre d'évaluation Qwen4 n° 4, annoncée. (5) 22:39:06Z → ≈ 22:43:35Z (**≈ 4 min 30 s**) — redémarrage de Docker Desktop (geste du user, clôture de l'incident RAM ; 1 requête en 500). (6) 13/12 01:46:14Z → 01:58:26Z (12 min 12 s) — fenêtre Qwen4 n° 5, annoncée. (7) 13/12 05:38:22Z → 06:02:31Z (**24 min 09 s**) — fenêtre Qwen4 n° 6, annoncée. (8) 13/12 22:59:25Z → 23:05:36Z (**≈ 6 min 11 s**) — bascule prod Swift → Qwen4, annoncée (GO user, Q96). (9) 14/12 07:57:16Z → ≈ 08:03Z (**≈ 4 min** ; premier OK du watchdog 08:10:56Z) — **WEDGE** `shm_broadcast: No available shared memory broadcast block found in 60 seconds` ×3, worker TP muet, 0 OOM. (10) 14/12 08:18:59Z → entre 08:25Z et 08:32:37Z (KV alloué 08:24:59Z, premier OK du watchdog 08:32:37Z ; 2 requêtes en 500) — **WEDGE de même signature, 22 min après le redémarrage précédent**. (11) 14/12 11:37:02Z → 11:42:29Z (**5 min 27 s**) — fenêtre annoncée sur `global` (crossPost workspace + machine, 2/2) pour redémarrer à `GPU_UTIL_QWEN4=0.86` sur GO user (Q98) ; moteur + télémétrie recréés, watchdog intact.

**Qwen4-35B-A3B : évalué et reçu les 12-13/12 (fenêtres 3 à 6), EN PROD depuis le 13/12 23:05:36Z** — mesures, limites et candidats suivis : Project Overview § « Quants Qwen4 ». **Bascule (22:59Z → 23:06Z)** : classe T3 (`disk_offload=false` + `VLLM_WSL2_ENABLE_PIN_MEMORY=1`, table PLE épinglée en RAM hôte ≈ 32 GiB, `mem_limit 64g`), 262 144 servi, `swift-1.5-27b` et `qwen3.6-35b-a3b` servis comme alias, 3 conteneurs up à 23:06:29Z, commit hôte 271 / 383,5 GiB contre 289,4 avant. **VRAM** : à froid 22 595 / 21 662 MiB, en régime 23 840-23 872 / 23 218 MiB ⇒ **marge GPU 0 ≈ 690 MiB** ; le plus haut mesuré sans OOM est 23 812 MiB (fenêtre 5) — abaissé à **0,86 le 14/12 11:37Z sur GO user** (Q98) : à froid 22 483 / 21 694 MiB, en régime 23 207-23 223 / 22 406-22 418 MiB ⇒ **marge GPU 0 ≈ 1,3 GiB**, KV 1 187 246 (−85 482). **Le 14/12 sous charge réelle de la flotte** (7 h : 5,6 req/min, 88,7 K jetons d'invite en moyenne par requête, ratio de préfixe 95,6 %), GPU 0 est monté à **24 024 → 24 041 MiB** (marge 523-540 MiB, 09:36-10:02Z), niveau de 24 030 MiB relevé avant le premier WEDGE ; **deux WEDGE de même signature en 22 min** (07:57Z, 08:19Z). Lien pression VRAM ↔ blocage : **supposé, non établi**. Fiche : `project-qwen4-wedge-20261214`.

**Tiers** : **aucun en phase 1** (Qwen4 sert sans offload ; `/dev/shm` 205 Mo). L'élagueur `fstier-prune.timer` (**dans WSL Ubuntu**, 30 min) tourne toujours et vide l'ancien tier fs (8,1 Go au 13/12 23:25Z ; cap 0 tant que C: est sous la réserve de 12 %). Les tiers RAM 32 GiB + fs (`TouchOnHitFsTier`, filtre d'admission `MYIA_FS_ADMIT_MIN_HITS`) restent ceux du rollback Swift — **jamais `pin=1` avec l'offload** ; à redessiner pour Qwen4 en phase 2.

**Hôte** : commit à **61,1 %** (234,5 / 383,5 Gio, marge 149,0) au 14/12 09:40Z, contre 289,4 / 383,5 sous Swift juste avant la bascule (le tier KV RAM de 32 GiB n'est plus en shmem). ⇒ la porte du tapis nb_coder (seuil 90 %) est **verte** — à re-mesurer avant tout travail lourd (CoursIA CI).

**Disques (14/12 09:40Z)** : C: 377 Go libres (10,1 %) · D: 166 Go libres.

**Surveillance** : watchdog in-stack **v6.2** (WEDGE = compteurs figés ; ne redémarre jamais un moteur dont les compteurs avancent) + watchdog hôte `Watchdog-vLLM-API` (sonde encore `localhost` : un DOWN peut n'être qu'un échec IPv6/`wsl.exe`, jamais un verdict moteur).

**Règles de geste** : sonder `127.0.0.1`, jamais `localhost` · `docker logs --tail` seulement (`--since` est infiable) · toute fenêtre moteur s'annonce sur `global` **avant** · `gh` en REST, `gh api user` vérifié avant chaque écriture · jamais `--enforce-eager` · ne pas remonter `GPU_UTIL_QWEN4` (0,86 ; marge GPU 0 ≈ 1,3 GiB) · **montage vers Ubuntu = forme antislashs** (`'\\wsl.localhost\Ubuntu\…'`) + contrôle `/proc/mounts` (`/dev/sde … ext4`) avant toute écriture ; `//wsl.localhost/…` écrit dans la RAM de la VM.

**Historique de l'état** (bumps v0.26→v0.34, incidents 26-27/11, fenêtres, mesures) : [`docs/history/current-state-history.md`](myia_vllm/docs/history/current-state-history.md).

## Related Resources

- [vLLM Documentation](https://docs.vllm.ai)
- [Qwen3.6-35B-A3B-AWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen3.6-35B-A3B-AWQ-4bit)
- [Qwen3.6 Official Blog](https://qwen.ai/blog?id=qwen3.6-35b-a3b)
- [Qwen3.5-35B-A3B-AWQ on HuggingFace](https://huggingface.co/cyankiwi/Qwen3.5-35B-A3B-AWQ-4bit) (previous model)
- [GLM-4.7-Flash on HuggingFace](https://huggingface.co/zai-org/GLM-4.7-Flash) (legacy)
- [Unsloth vLLM Guide](https://unsloth.ai/docs/basics/inference-and-deployment/vllm-guide)
@AGENTS.md
