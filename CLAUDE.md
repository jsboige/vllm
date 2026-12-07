# CLAUDE.md

Guidance for Claude Code in this repository: a **vLLM fork** whose `myia_vllm/` directory
self-hosts LLMs on **3× RTX 4090** (ai-01, WSL2 + Docker Desktop), served behind
`*.text-generation-webui.myia.io` and the claudish hub.

## Keep this file lean

This file is loaded on **every request** of every session in this repo. Until 2026-12-06 it
had grown to 145 KB (~36k tokens re-read per request). The full text up to that date is
preserved verbatim, blob `f19c0e89`, in
[`myia_vllm/docs/history/CLAUDE-md-until-20261206.md`](myia_vllm/docs/history/CLAUDE-md-until-20261206.md)
(cited below as **H:line**).

- **Here:** decisions in force, the current deployment, rules that prevent known failures, and
  one-line pointers. Target under 20 KB.
- **Elsewhere:** measurements, incident narratives, benchmarks and window logs. They go to
  `myia_vllm/_iteration_log/<topic>/NOTES.md` or `myia_vllm/docs/`, so every seat can read them.
- **When something changes:** replace the line it supersedes. Never stack dated layers.

## Current production (ai-01)

**Swift-1.5-Qwen3.8-27B W4A16-AWQ, NVFP4 KV, multi-tier KV GPU → RAM → fs**, `127.0.0.1:5002`,
GPUs 0/1, TP=2. GPU 2 belongs to CoursIA (training or eval). A loaded GPU 2 is not a vLLM anomaly.

- **Profile** `myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml`, run with
  `--env-file myia_vllm/.env`. Containers: `myia_vllm-medium-swift15-27b`,
  `myia_vllm-watchdog-swift15-27b`, `myia_vllm-wedge-telemetry-swift15`.
- **Image** `vllm-openai-v0340-fsadmit:v1`. It is stock v0.34.0 by digest plus two of our changes:
  - our fix for the tiering race `Chunk … not found in cache`;
  - the fs-tier admission filter `MYIA_FS_ADMIT_MIN_HITS=2`: a block reaches disk only after its
    second hit (PR #589, H:20).
  Overlay sources live in `myia_vllm/configs/docker/overlay_v0340_*`.
- **Model** `ukisai/Swift-1.5-Qwen3.8-27b-W4A16-AWQ`, pinned by `--revision 9dba8a05…`. It is
  served under two names: `qwen3.6-35b-a3b` (legacy alias, consumers unchanged) and `swift-1.5-27b`.
- **Key settings**
  - Memory and context: gpu-util 0.71 (`GPU_UTIL_SWIFT15`), `--disable-extensible-kv-cache`,
    **KV 793,516 tokens**, 262,144 context.
  - Batching: batch 8192, `max-num-seqs 48`.
  - No `--long-prefill-token-threshold`: Q90 applied it on 2026-12-06 and removed it the same
    evening (aggregate decode −22 %, starved samples 24.5 → 39.8 %). Record:
    `myia_vllm/_iteration_log/decode_starvation_long_prefill/NOTES.md`.
  - Prefix cache: prefix caching with `sha256` hashing, `--prefix-match-unit 16` and
    `--mamba-ssm-cache-dtype float16` (PR #37, H:734). `--enable-prompt-tokens-details` makes
    cache reads visible to clients (H:697).
  - Parsing and defaults: `qwen3_coder` tool parser, `qwen3` reasoning parser,
    `preserve_thinking` and `reasoning_effort: medium` on by default, vision with 4 images,
    middleware `error_source_capture`.
- **KV tiers**
  - RAM tier: `KV_OFFLOAD_GB_FSTIER=32`, set in `.env`; the profile default is 24.
  - fs tier on WSL ext4, pruned by the systemd timer `fstier-prune.timer` **inside** the
    Ubuntu distro. The Windows task `fstier-prune` is disabled (H:38).
  - Units are in `myia_vllm/scripts/monitoring/systemd/`.
- **Container limits:** `mem_limit 48g`, `memswap_limit 48g`, `pids_limit 512`. The RAM tier is
  shmem inside that limit: never lower the cap without lowering the tier.
- **Rollbacks (armed)**
  - Image only: `VLLM_IMAGE_SWIFT15=vllm-openai-v0340-tierpin:v1`.
  - Admission filter only: `MYIA_FS_ADMIT_MIN_HITS=0`.
  - Profile: `medium-swift15-27b.yml`.
  - Model: `medium-qwen36-stock-tq.yml` (Qwen3.6-35B-A3B MoE + TurboQuant k8v4, stock image).
  - The Genesis rollback is **not armed**. Its tars are on `F:\Backups-Cloud\vllm_image_backups\`
    and must be `docker load`ed first (H:77).
- **Remove the overlay** once an upstream release carries an equivalent tiering fix. The current
  candidate is vllm#71363, which supersedes our #63551. The fs admission filter stays ours.
- History of this deployment (Swift promotion, the v0.30 → v0.34 bumps, tiers): H:20-40 and
  H:678-760. Per-topic records are in `myia_vllm/_iteration_log/` (`swift15_promotion`,
  `v0320_fstier`, `v0340_bump`).

## Rules that prevent known failures

- **No engine restart or config change without an explicit user GO.** Announce every window on
  the `global` dashboard first, with its start time and expected duration. An unannounced restart
  killed two consumer sub-agents mid-run on 2026-11-01.
- **Never `pin=1`.** Keep `VLLM_WSL2_ENABLE_PIN_MEMORY=0` while offload is active:
  `cudaHostRegister` on the shm region crashes under WSL2, and the engine then serves
  `/health 200` with dead workers (H:40). **Only a real generation proves liveness.**
- **Keep the scheduler default `scheduler_reserve_full_isl=True`.** Disabling it admits
  200K-token prompts chunk by chunk and regulates by preemption (H:328).
- **Never `--enforce-eager`.** It costs 3-4× on every metric.
- **Keep `VLLM_MAX_REQUEST_BODY_BYTES=0`.** The 512 KB 413 guard turned a fallback overflow into
  a cluster-wide cascade outage (H:833).
- **Keep `VLLM_USE_FLASHINFER_SAMPLER=0` and `--no-enable-flashinfer-autotune`.** FlashInfer
  JIT paths corrupted CPython lock descriptors under load and deadlocked the engine (H:79-85).
- **Watchdog v6.2** declares a WEDGE only when the counters are frozen, and never restarts an
  engine whose counters advance. A slow decode probe under saturation (`fail 1/2`) is expected.
- **`--kv-offloading-size 0` does not disable offload**: the config tests `is None`. Size the
  RAM tier at **≥ 1.5× GPU KV**, otherwise it is a write-only sink.
  `kv_offload_cpu_cache_usage_perc` is an in-flight gauge, not a fill gauge.
- **Never put `#` comment lines inside a backslash-continued `command:` block.** The comment
  swallows every flag after it. The signature is `speculative_config=None` in the boot banner.
- **`autoheal` (from the Qdrant stack) restarts every unhealthy container.** Every vLLM service
  carries `labels: ["autoheal=False"]`, with a capital F. `docker restart` does not increment
  `RestartCount`: a flat count does not prove that no restart happened (H:763).
- **HF cache bind mount:** use the long syntax with `create_host_path: false`, plus the
  entrypoint guard. The short syntax silently substitutes an empty directory, and vLLM then
  re-downloads the model. Discriminate with `du -sh` on the model directory (H:801).
- **Logs:** `docker logs --since` is unreliable here, so use a small `--tail N` and check
  `wc -l`. A `--tail` larger than the live segment returns 0 lines, not the whole segment.
- **Sidecars:** restart them with `docker start` or `up -d --no-deps <svc>`, never a plain
  `compose up`, which recreates the engine on config-hash drift.
- **Compile cache:** one volume per image. A new base image gets a new volume.
- **Probing:** probe `127.0.0.1`, not `localhost` (the IPv6 branch fails in episodes). A host
  watchdog `DOWN`/`RESTAURE` pair is **not** an engine restart. Check
  `StartedAt`/`RestartCount` and the in-stack decode probes before acting.
- **An NVIDIA driver upgrade under a running WSL VM** kills the engine and breaks the GPU hook
  for every `--gpus` container. Do not touch the profile.
  - Remedy: `wsl --shutdown` first, then a host reboot as fallback. Both are escalated
    (`global` + `machine`), never done unilaterally (H:773-792).
  - While the hook fails, `RestartCount` stays 0 because `docker create` fails.
- **Host commit headroom** is the binding host limit. Check it before any heavy host-side job:
  a 32-thread `lake build` took Docker Desktop down on 2026-09-24.
- **`/dev/shm`:** we are the only `ipc:host` user. An orphaned offload file blocks the boot; the
  entrypoint purges it (PR #318). Alert above 45G.
- **GPU 2 containers:** `--gpus device=2` alone no longer isolates under WSL2, because CUDA
  index 0 can be prod GPU 0. Always add
  `-e CUDA_DEVICE_ORDER=PCI_BUS_ID -e CUDA_VISIBLE_DEVICES=2`.
  - The DXG tax is ~2 GiB per card, which caps gpu-util at about 0.91.
  - Never use `expandable_segments` there.
  - Details: H:851-857 (GPU-2 container facts).
- **`hf download`:**
  - Through the `\\wsl.localhost` 9p bind with Xet, it can leave a ~0-byte stub. Use
    `HF_HUB_DISABLE_XET=1` and verify with `du -sb` inside WSL.
  - A Xet download saturates ai-01's uplink and starves GitHub traffic. Measured 2026-12-06:
    10.8 MB/s while a `git pull` crawled at 6 KB/s. For large pulls, use plain HTTP with
    `--max-workers 2`.
- **Timezones:** the host is Europe/Paris; containers and logs are UTC. `Get-Date -Format u`
  prints **local** time with a `Z` suffix. Take UTC from `date -u` or
  `[DateTimeOffset]::UtcNow`.
- **Secrets:** never print a key. Publish `sha256(value)[:12]` fingerprints only. Rotating a key
  needs a compose **recreate**, not `docker restart`.
- **Old HF token:** the local branch `feature/secure-configs` holds 13 unpushed commits that
  contain an old HF token, fingerprint `04368a99`, whose revocation is pending with the user.
  Never push that branch, and purge it once the token is revoked. The served token is
  `769d40e66497`.

## Decisions and their trigger to revisit

- **Speculative decoding: closed, 0 adoptions in 5 measurements.**
  - DFlash: −15 % at 5 users.
  - DSpark: −33 % at N=16.
  - ngram: −67 to −88 %.
  - MTP k=3 on Swift (overlay `s58813`): −36 % single-stream, −17.6 % KV (H:48).
  - Re-test MTP only if upstream fixes FlashInfer's eager metadata rebuild. The DSpark gate is
    lifted (#60229), but a re-test needs a user GO and a window.
- **TurboQuant k8v4:** dominated by NVFP4 on this host (−33 % at N=1). Do not re-test; the old
  trigger, #40798, was closed unmerged.
- **NVFP4 KV:** adopted for capacity (×1.75 KV) at a cost of −13/−17 % decode (H:678).
- **Window A/Bs use the logit-KL gate** `myia_vllm/scripts/testing/logit_kl_gate.py`. Compare
  floor and candidate at the same `--concurrency` (H:50).
- **Marlin → Humming (vllm#65560):** when SM89 flips the default, run a window A/B with the KL
  gate. `VLLM_MARLIN_USE_ATOMIC_ADD=1` is inert here; drop it at the next image bump together
  with the three compile-hash leftovers named in the profile (H:57).
- **Model candidates**
  - **Qwen4-35B-A3B (MoE).** Eval profile `eval-qwen4-35b-a3b.yml` (PR #731). The quant is
    Tech2wild W4A16-FP8PLE with `--engram-config.disk_offload` (the PLE table stays on disk).
    The user gave the GO (Q87) and the trial window is announced for 2026-12-07 05:35Z→06:20Z,
    preflight at 05:05Z. Prep notes: `myia_vllm/_iteration_log/qwen4_35b_a3b_prep/NOTES.md`.
  - **Inkling 2 Mini.** Paired bench not conclusive, tools 81 vs 100 % (2026-11-29), so no
    migration (`myia_vllm/_iteration_log/inkling_sm89_gpu2/NOTES.md`).
  - **Closed or parked:**
    - Qwen3.8-27B on GPU 2 at TP=1 is infeasible.
    - K2-Horizon is parked until CUDA supports its quantized `v_experts`.
    - Rejected models are listed at H:870 ("Models rejected").
- **GGUF:** the vllm-gguf-plugin integration (PR #169, draft) and the GPU-2 benches against
  llama.cpp are recorded in `myia_vllm/_iteration_log/gguf_plugin_recon/NOTES.md`.
- **The May 2026 performance figures are historical.** The machine itself lost ~45 % since then,
  so compare only same-night A/Bs (H:75).

## Adoption harnesses (nb_coder, nb_audit)

They live in **jsboige-mcp-servers `servers/sk-agent/harness/`**, never in this repo. The copy
here is frozen at `7a09e1ca`.

- nb_audit runs from the scheduled task `nbaudit-hourly`, at :12Z.
- The nb_coder conveyor runs from a pinned copy under `.tmp/`.
- Its capacity gate is `myia_vllm/scripts/adoption/swift_capacity_gate.py`: green, yellow or
  red, and red at a host commit of 90 % or more.

## Other seats and services

- **Embeddings:** Qwen3-Embedding-4B on po-2023 GPU 0. The engine publishes `:8005` (engine key
  only on `/v1/*`; `/metrics` is served there without a key, #657 item 3, open), the fleet goes
  through the relay on `:8004`, and the public name is `https://embeddings.myia.io`. Runbook
  `myia_vllm/docs/embeddings-po2026-runbook.md`, seat doc
  `myia_vllm/docs/seats/po2023-embeddings.md`.
- **Seat documents** (FrogNano po-2025, po-2028 vllm, po-2026 local model) are listed in
  [`myia_vllm/CLAUDE.md`](myia_vllm/CLAUDE.md).
- **TTS** moved to po-2023: Kokoro at `https://tts.myia.io/kokoro/v1`, Orpheus at
  `orpheus-tts.myia.io`.

## Common commands

```powershell
# Prod (state above). Every restart needs a user GO and an announced window.
docker compose -f myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml --env-file myia_vllm/.env up -d
docker logs --tail 200 myia_vllm-medium-swift15-27b

# Read-only checks
curl -s -o /dev/null -w "%{http_code} %{time_total}s\n" http://127.0.0.1:5002/health
docker inspect myia_vllm-medium-swift15-27b --format 'RC={{.RestartCount}} StartedAt={{.State.StartedAt}}'
```

The surveillance cycle spec is `.claude/commands/vllm-surveillance.md` (ai-01 only). Its "Prod
concernée" line is authoritative if it disagrees with this file.

## Key directories

```
myia_vllm/
├── configs/docker/profiles/   # compose profiles (prod: medium-swift15-27b-fstier.yml)
├── configs/docker/overlay_*/  # our image overlays (source + tests)
├── scripts/                   # testing/, adoption/, monitoring/, quantization/
├── _iteration_log/<topic>/    # per-experiment NOTES.md (measurements live here)
├── docs/                      # guides, seat docs, history/
└── archives/                  # retired profiles and Dockerfiles
```

`myia_vllm/.env` is untracked and cannot be derived from `.env.example` (no `*_SWIFT15` key
there); without it the profile runs on its defaults (RAM tier 24 GiB). The `.gitignore` pattern
`models/` shadows nested overlay paths, so add them with `git add -f`.

## Legacy content

These sections are preserved only in the history file:

- the Qwen3.6/3.5 MoE deployment (H:387-535);
- the GLM, OmniCoder and ZwZ models;
- sampling calibration and the OWUI wrappers (H:607-676);
- the sk-agent MCP server (H:568-606);
- the logging middleware (H:558);
- the TurboQuant attempts (H:346-386);
- the Genesis history (H:67-87, H:793).

@AGENTS.md
