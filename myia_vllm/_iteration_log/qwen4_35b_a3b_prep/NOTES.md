# Qwen4-35B-A3B — ground preparation (2026-12-04)

**Why this record exists.** User, 2026-12-04: « Qwen vient de sortir la première itération de
sa nouvelle génération. On aura sans doute un équivalent 27b de très grande qualité d'ici
peu, et il manque encore des qwants, mais tu peux commencer à préparer le terrain ? »
Mandate = prepare, **not** deploy. Nothing in this record changes prod.

Every number below is measured on this host or read from the checkpoint/vLLM sources named
inline; the two items that are not measured are labelled SUPPOSED.

---

## 1. What the checkpoint is (read from its `config.json`, 2026-12-04)

| Field | Value |
|---|---|
| `architectures` | `["Qwen4MoeForConditionalGeneration"]` |
| `model_type` | `qwen4_moe` |
| created / license | 2026-12-03T02:45Z / Apache-2.0 |
| layers / experts | 40 / 256 (8 routed + 1 shared active, 3B active of 57B total) |
| attention | 30 `linear_attention` (Gated DeltaNet) + 10 `full_attention` (Qwen Sparse Attention, 3:1); heads 16, kv heads 2, head_dim 256, partial rotary 0.25 |
| QSA indexer | budget 2048, compress ratio 4, 4 indexer heads, 1 kv head, head_dim 128 |
| hyper-connections | `hc_count 4`, `hc_lowrank 256` |
| N-gram / PLE | 20B params of static table, host-RAM by default: **20.5 GB FP8 / 41 GB BF16** |
| MTP | 1 layer, 2B |
| context | `max_position_embeddings` 1 048 576 |
| vocab | 248 320 |
| weights on the Hub | BF16 **113.65 GB**, FP8 **60.17 GB** (39.7 GPU + 20.5 host, per the recipe) |

Remote code: the repo ships `encoding_qwen4.py`, `processing_qwen4.py`, `qwen4_detector.py`,
`tokenization_qwen4.py` — hence `--trust-remote-code` in the recipe.

## 2. What vLLM supports (measured)

- **Latest release = v0.34.0 (2026-11-16)** — our prod base. Upstream `main` at
  `c7bd65a6f849` (2026-12-04T08:27Z).
- **`Qwen4ExpForConditionalGeneration`** (the architecture introduced by
  `Qwen/Qwen3.8-Flash-Next`) exists in main and **in our served image**: code search on
  main returns 17 hits, and `vllm-openai-v0340-fsadmit:v1` ships
  `vllm/models/qwen4_exp/` (model, qsa, qsa_indexer, ple_layer, ngram_embedding,
  host_staged_embedding, mega_moe, hyperconnection) + `qwen4_exp_qsa_warmup.py`.
- **The released checkpoint's architecture is not in v0.34.0, but it is landing**:
  GitHub code search returns **0** hits for `Qwen4Moe` / `qwen4_moe` on `main` because
  the code sits in an **open PR, not yet merged** — **#71659 "[Model] Add Qwen4 MoE"**
  (created 2026-12-03T18:41Z, 95 files +5437/−836, `mergeable_state=blocked`, **two
  APPROVED reviews on 2026-12-04 at 05:47Z and 06:21Z**). *(An earlier reading of this
  record concluded "only the image carries it"; the code search was accurate, the
  inference from it was not — an open PR is invisible to code search.)* Until it
  merges, the architecture is carried by the dedicated image the upstream recipe
  names: `vllm/vllm-openai:qwen4` (Docker Hub tag pushed 2026-12-04T02:02:47Z, index
  digest `sha256:63a160daa7b2…`, 9.70 GB amd64). ⇒ support arrives with the **first
  release after v0.34.0**: watch the release tag, not a branch. **Probed 2026-12-04
  (§7)**: that digest's registry does carry `Qwen4MoeForConditionalGeneration`, mapped
  to `Qwen4ExpForConditionalGeneration` — the mapping our v0.34.0 image lacks.
- The upstream recipe (`recipes/models/Qwen/Qwen4-35B-A3B.yaml`, PR #71737 merged
  2026-12-04T02:14Z) also names the `qwen4` tool-call and reasoning parsers, a Rust
  frontend (`VLLM_USE_RUST_FRONTEND=1`), `--kv-cache-dtype nvfp4`,
  `--attention-config.indexer_kv_dtype fp8`, and MTP k=3.
  **Our v0.34.0 image has neither the `qwen4` parsers** (only `qwen3_engine_*` and
  `qwen3_tool_parser`) **nor the architecture.**
- Two same-day upstream PRs bound the platform question:
  - **#71748 (open)**: `indexer_kv_dtype=fp8` requires **SM89+** — on SM80/SM86 the
    Triton kernels have no `fp8e4nv` lowering and the engine dies mid-load. **Our Ada
    (SM89) is at the supported edge; Ampere is not.** Found while bringing up Qwen4Exp
    on **2x RTX 3080**, i.e. same two-card shape as ours.
  - **#71768 (open)**: the recipe adds a 24 GB **SM86** non-fit note — official FP8 is
    60.2 GB (39.7 + 20.5), the recipe's own minimum is 48 GB, **"there is no
    INT4/AWQ/GPTQ vLLM checkpoint for Qwen4-35B-A3B"**, SM86 lacks the native FP8/NVFP4
    paths, and 24 GB users are pointed to GGUF runtimes.
- **GGUF is the day-0 4-bit route upstream itself points at** (same PR #71768), and it
  needs no unreleased architecture: in `vllm-project/vllm-gguf-plugin`, **PR #167
  (open, 0 comments)** adds Qwen4-35B-A3B — Q4_K_M ≈ **22 GB** language model + ≈ **10.7
  GB** PLE table, mapped to the existing `Qwen4ExpForConditionalGeneration`
  implementation; issue **#166** is the companion report. That path fits 2x4090 where
  the 25.2 GB W4A16 + 20.5 GB host table is tight. The plugin's kernels are legacy
  llama.cpp CUDA + Triton MoE, and its PRs have been stalling since November — the
  read-only comparison against llama.cpp / SGLang is recorded in
  `_iteration_log/gguf_plugin_recon/NOTES.md` (2026-12-04, PR #689): exactly one
  genuinely uncovered defect there (the missing expert-id bound, which blocks CUDA-graph
  capture), everything else already covered by open PRs.

## 3. Feasibility on this host — measured arithmetic

- Recipe `vram_minimum_gb: 48` = GPU weights x 1.2 (N-gram excluded), and its
  `supported_hardware` list contains **no consumer card** (h100/h200/b200/gb200/b300/
  gb300/rtx_pro_6000/mi350x/mi355x/m890).
- **TP=3 is impossible**: 16 attention heads / 2 kv heads do not divide by 3. TP=2 is
  the only multi-GPU shape. Usable VRAM = 2 x 24.56 GiB cards − 2 x 2.02 GiB DXG tax
  measured on this host ≈ **45 GB**.
- ⇒ **Official FP8 (39.7 GB of weights) cannot boot here**: 45 − 39.7 leaves nothing
  for activations, cudagraphs and KV. BF16 (72.7 GB) is out by 1.6x. Not a flag problem.
- 4-bit community checkpoints **do** exist and split cleanly (tree-API sums, 2026-12-04):

| Checkpoint | sha (short) | GPU-side | Host PLE | Verdict |
|---|---|---:|---:|---|
| `Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE` | `ee8dacf40c` | **25.24 GB** (w4a16 23 shards) | 20.48 GB (fp8) | best shape: compressed-tensors pack-quantized W4 g32 = **the same family as Swift**, Marlin on Ada |
| `Nicolassuez/Qwen4-35B-A3B-W4A16` | `bc31e34370` | 25.24 GB (experts 18.59 + bf16 6.65) | 20.48 GB | same split, less explicit naming |
| `primitive-ai/Qwen4-35B-A3B-NVFP4-PLE-NVFP4` | `a53b4d72fe` | ≈ 26.4 GB | **11.52 GB** (nvfp4) | halves the host table; NVFP4 *weights* on SM89 SUPPOSED (Marlin lists `float4_e2m1f` and only rejects capability < 7.5, unmeasured end-to-end) |
| `ldd19/…-W4A16-RTN` | — | ≈ 25 GB | **41 GB bf16** | RTN (no calibration) + 41 GB host table ⇒ impossible here |
| `Vishva007/…-GPTQ` | — | ≈ 25 GB | 41 GB bf16 | same host-RAM wall |
| `trymirai/…-S` | — | 25.12 GB total | int4 | **not servable**: `quant_method: qwen4_s`, `format: qwen4-s-trellis-v1`, absent from main and from our image; the repo ships its own `vllm/` module |

- At TP=2 a W4A16 + FP8-PLE candidate leaves ≈ **9.9 GB/GPU** for activations + KV. QSA
  KV is stored uint8 with in-kernel byte decoding (#71748) and the 30 GDN layers carry a
  fixed state, so a few hundred thousand tokens are plausible — **a boot is the only way
  to turn that into a measured number.**
- The host table is the second wall: container `mem_limit 48g` today, already fully
  spoken for by the 32 GiB KV tier + anon. Any Qwen4 eval profile therefore **drops the
  KV tier** and needs `mem_limit >= 32g`.

## 4. Host capacity (measured 2026-12-04 09:3xZ)

- host 191.8 GB RAM, 32.5 GB free physical, **commit 75 % (289 / 383 GB)** — user threshold 90 %.
- WSL guest: 125 GB total, 88 used, **swap 19 / 32 GB**, guest disk **262 GB free** (73 % used).
- GPU 2 = CoursIA, **16.9 GB in use** at measurement time ⇒ no free card for a boot test.

## 5. Verdicts

1. **Official FP8/BF16: cannot run on this host** — measured arithmetic, not a tuning gap.
2. **4-bit community + `qwen4` image: plausible, unproven.** Gates: (a) the architecture
   lives only in an unreleased image; (b) the quant comes from a community account with
   no calibration or benchmark evidence; (c) QSA / hyper-connection / PLE-without-UVA
   kernels on SM89 under WSL2 are untested here (fallbacks exist in the Qwen4Exp code,
   e.g. `nvidia/host_staged_embedding.py` stages PLE rows from host RAM when UVA is
   unavailable — our platform class).
3. **Prod cannot move to Qwen4 today**: no release carries the architecture, and the last
   nightly tested here (`3d7020db`, 04/12 00:xxZ) served degenerate logits on Swift
   (rollback verified). A Qwen4 prod would be a leapfrog onto unreleased code.
4. **The ~27B of the generation is not announced.** The model card names Qwen4-Max as the
   family flagship and lists no smaller or dense variant. Recorded as a watch item, with
   an explicit criterion — not as a plan.

## 6. What was prepared (this commit)

- **`myia_vllm/scripts/testing/capability_bench/`** — the paired capability harness
  (MMLU-Pro / IFEval / LiveCodeBench / tool calls, OpenAI + Anthropic paths) moved out of
  scratch and made durable: scratch paths replaced by `CAPABILITY_BENCH_ROOT` /
  `CAPABILITY_BENCH_DATA`, the IFEval verifier path made repo-relative, `items/tools.jsonl`
  committed, dataset items rebuilt by `build_items.py` (seed 0) with the sha256 of the
  reference set recorded in its README, `data/`, `results/` and the dataset items
  gitignored. **Verified**: from its new location it reproduces the recorded reference
  numbers exactly — Swift 83.8 / 89.5 / 31.2 / 100 % vs Inkling 76.7 / 93.5 / 31.2 /
  81.2 %, with the same McNemar p-values (0.0201 / 0.0215 / 1.0000 / 0.0312).
- **`myia_vllm/configs/docker/profiles/eval-qwen4-35b-a3b.yml`** — EVAL-ONLY profile,
  not applied, prod untouched; `docker compose … config -q` exits 0. Pinned image
  digest + candidate revision (both env-overridable); served name `qwen4-35b-a3b` with
  **no legacy alias**; **no KV tier**; port **5023 published on `127.0.0.1` only**
  (keyless eval engine must not be reachable from the LAN); own compile-cache volume;
  **no sidecar** — the window is monitored by hand, a watchdog restart would kill a
  bench pass mid-flight. **Fail-closed guard**: the entrypoint refuses to start while a
  `/dev/shm/vllm_offload_*` region exists. Under `ipc: host` the prod tier survives
  its process, and two `ipc: host` consumers sharing `/dev/shm` is how a tier gets
  corrupted — so the purge is an explicit runbook step (step 3), never inside this
  profile. Runbook, first-boot knobs (`GPU_UTIL_QWEN4`, `MAXLEN_QWEN4`,
  `KV_DTYPE_QWEN4`, `VLLM_SPEC_CONFIG_QWEN4`) and the flags still to validate are in
  the file header.
- This record.

## 7. Image probe (pinned digest, CPU-only container)

Measured 2026-12-04 09:12-09:16Z. `docker pull` of
`vllm/vllm-openai@sha256:63a160daa7b2c7eac713d2097c6d84d52d4ccf9a935788acdd610a563d39d286`
(34 989 917 465 B, created 2026-12-03T12:37:11Z) — `RepoDigests` reads back the same
digest, so the local image is the pinned one. Every probe ran
`docker run --rm --network none --entrypoint /bin/bash`, **no `--gpus`**: nothing on the
host was touched.

**1. Version and layout.** `vllm.__version__` = `0.1.dev26393+gf247de72b` — a nightly
build, not a release tag. It ships a **new per-model package tree** `vllm/models/`
(`qwen3_5`, `qwen4_exp`, `glm5next`, `inkling`, `inkling2`, `kimi_k3`, `minimax_m3`,
`deepseek_v4`, …) next to the classic `model_executor/models/`, and `models/qwen4_exp/`
carries `common/`, `nvidia/`, `amd/` subpackages.

**2. Qwen4 is registered in this image** (`model_executor/models/registry.py`) — this is
the fact the whole $Q87 window depends on:

| registry key | implementation |
|---|---|
| `Qwen4ExpForCausalLM` | `vllm.models.qwen4_exp` |
| `Qwen4ExpForConditionalGeneration` | idem |
| `Qwen4MoeForConditionalGeneration` | **maps to `Qwen4ExpForConditionalGeneration`** |
| `Qwen4ExpMTP` | idem (the MTP head exists) |

Meanwhile `model_executor/models/` holds **no `qwen4*.py` file** — the early "NONE" of the
first probe was a wrong path, not an absent architecture. The GGUF adapter of plugin #167
also targets `Qwen4ExpForConditionalGeneration`, so both 4-bit routes land on the same
class.

**3. Parsers — registered under the name `qwen4`, not `qwen4_engine`.** The *files* are
`tool_parsers/qwen4_engine_tool_parser.py` and `reasoning/qwen4_engine_reasoning_parser.py`,
but the registry keys in `tool_parsers/__init__.py:219` and `reasoning/__init__.py:171`
are `"qwen4"` (classes `Qwen4EngineToolParser` / `Qwen4ParserReasoningAdapter`). The
profile's `--tool-call-parser qwen4` / `--reasoning-parser qwen4` are therefore correct —
the file name would have led a reader to the wrong value.

**4. Flag audit of the whole profile, against the image.** `vllm serve --help` **cannot
run** here: parser construction itself calls device inference and dies
`RuntimeError: Failed to infer device type` (`vllm/config/device.py:46`) in a GPU-less
container. The audit was done on the dataclasses and the `add_argument` literals instead:

- `EngineArgs` has **272 fields**; present ones the profile needs: `attention_config`,
  `language_model_only`, `enable_extensible_kv_cache`, `prefix_match_unit`,
  `prefix_caching_hash_algo`, `speculative_config`, `enable_chunked_prefill`,
  `enable_prefix_caching`, `max_num_batched_tokens`, `max_num_seqs`, `enforce_eager`,
  `gpu_memory_utilization`, `kv_cache_dtype`.
- **Correction found (`--disable-extensible-kv-cache` does not exist).** The image declares
  the positive `enable_extensible_kv_cache`, and the kwargs builder gives **every** bool
  `argparse.BooleanOptionalAction` (`engine/arg_utils.py:383-385`). The profile now passes
  `--no-enable-extensible-kv-cache` (same intent: the v0.34 extensible cache resized
  itself after warmup, so it stays off). This would have been a hard boot failure.
- Three flags have **no literal** in the source but are still valid: they are declared on
  `FrontendArgs` (`entrypoints/common/cli_args.py:300`) and generated from the dataclass —
  `enable_prompt_tokens_details`, `enable_auto_tool_choice`, `middleware` (with
  `tool_call_parser`, `reasoning_parser`, `chat_template`, `api_key`, `host`, `port`).
  Their `--enable-*` names follow from the field names.
- `--no-enable-flashinfer-autotune` is legitimate by the same BooleanOptionalAction rule
  (`--enable-flashinfer-autotune` exists at `arg_utils.py:1859`).
- `--attention-config.indexer_kv_dtype fp8` uses the dotted-override form for a
  dataclass-typed argument. The field exists; the **dotted CLI syntax is the one thing not
  provable without a device**, so it stays the first thing to read in the boot log.
  Upstream #71748 says `indexer_kv_dtype=fp8` needs SM89+ — this host is exactly SM89, the
  edge of that bound.
- `docker compose -f … config -q` → **exit 0** after the correction.

**5. What the probe does not say.** A CPU-only container proves nothing about whether the
4-bit checkpoint loads, what KV capacity results, or whether `nvfp4` is accepted on the QSA
path. Those are window facts, and the profile keeps them as first-boot knobs
(`KV_DTYPE_QWEN4`, `GPU_UTIL_QWEN4`, `MAXLEN_QWEN4`).

## 8. Gates before any window (checklist for the next session)

- [x] image pulled **by digest** and probed: architecture in its registry, `qwen4`
      parsers present, vLLM version, quant methods available for `qwen4_moe` — **done
      2026-12-04, §7** (one flag corrected: `--no-enable-extensible-kv-cache`)
- [x] candidate revision pinned (sha above) and its README read (base, calibration set,
      tool) — a community quant is not evidence by itself — **done 2026-12-06**
- [x] bench items sha256 match the reference set; venv with `openai` + `datasets`
      — **done 2026-12-06** (`.tmp/inkling_bench`, Swift reference in `results/swift`)
- [ ] capacity gate and logit-KL gate floors re-measured **on the new engine**
      (`myia_vllm/scripts/adoption/swift_capacity_gate.py`,
      `myia_vllm/scripts/testing/logit_kl_gate.py`)
- [x] window announced on `global` with start time + expected duration **before** the
      prod container is stopped (standing rule); rollback = the prod profile, untouched
      — **done 2026-12-06 23:35Z, preflight 2026-12-07 05:32Z**
- [ ] acceptance order: boots -> decodes -> tool call OK (both paths) -> read KV ->
      capability bench -> paired compare against the Swift reference — **stopped at
      "decodes" on 2026-12-07, §14** (boots and KV measured; the first real request
      kills the engine)

## 9. Watch items (criteria, no plan)

| What | How to see it | Wake-up criterion |
|---|---|---|
| A release carrying `Qwen4MoeForConditionalGeneration` | `gh api repos/vllm-project/vllm/releases?per_page=3` | a release tag > v0.34.0 (none on 2026-12-06 20:4xZ). **On main since 2026-12-04 17:23:16Z**: #71659 merged as `937ab3837e` (read 2026-12-06; this row said "open" until then). Our fork `main` predates it (it has the `Qwen4Exp*` classes only, 197 commits behind `upstream/main`), so a fork sync brings the alias; nightly images built after the merge carry it |
| A Qwen4 ~27B (or any smaller/dense Qwen4) | `curl 'https://huggingface.co/api/models?author=Qwen&search=Qwen4'` | any new Qwen4 repo under author `Qwen` |
| An NVIDIA AWQ/W4A16 with provenance (RedHatAI, cyankiwi, unsloth) | same search, filter `compressed-tensors`/`awq`/`nvfp4` | a 4-bit checkpoint whose README states the calibration and tool |
| The `qwen4` image rebuild | `curl https://hub.docker.com/v2/repositories/vllm/vllm-openai/tags/qwen4` | digest != `sha256:63a160daa7b2…` ⇒ re-probe before any use |

## 10. Re-measurement commands (cheap, no window)

```bash
# architecture support upstream
gh api -X GET search/code -f q='qwen4_moe repo:vllm-project/vllm' --jq .total_count
gh api repos/vllm-project/vllm/releases?per_page=1 --jq '.[0].tag_name'
# checkpoint inventory (sizes split GPU vs host table)
python -I D:/vllm/.tmp/qwen4_prep/scripts/hf_inventory2.py   # scratch copy; see transcript
# image tag
curl -s https://hub.docker.com/v2/repositories/vllm/vllm-openai/tags/qwen4 | \
  python -I -c "import json,sys;d=json.load(sys.stdin);print(d['digest'],d['last_updated'])"
# inside the pinned image
docker run --rm --entrypoint sh vllm/vllm-openai@sha256:63a160daa7b2… -c \
  'P=/usr/local/lib/python3.12/dist-packages/vllm; grep -o "\"Qwen4[A-Za-z0-9_]*\"" $P/model_executor/models/registry.py | sort -u; ls $P/tool_parsers | grep -i qwen; ls $P/models'
```

## 11. Tested and rejected (so nobody repeats it)

- `trymirai/Qwen4-35B-A3B-S` — custom `qwen4_s`/trellis quant method, absent from main
  and from our image; ships its own `vllm/` code. Not a vLLM checkpoint for us.
- Official FP8 on 2x4090 (TP=2) — 39.7 GB of weights against ~45 GB usable; no KV room.
- TP=3 as a way to make FP8 fit — 16 heads / 2 kv heads not divisible by 3.
- Any checkpoint keeping the PLE table in bf16 (41 GB) — host-RAM wall on this machine
  (`ldd19`, `Vishva007`, `FlagRelease`, `primitive-ai` non-PLE variants).

## 12. LoRA adapters on Qwen4 (read 2026-12-06 20:5xZ, code-level only, not run)

Fine-tunes of the generation will keep arriving; the ones published as **LoRA adapters**
can share one served base instead of each needing its own 4-bit checkpoint and window.
First concrete case: `LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA` (repo sha
`afb3ded620`, Apache-2.0, 17.7 MiB; PEFT `r=37`, `lora_alpha=37`,
`target_modules=["lm_head"]` only, plus a GGUF copy for llama.cpp `--lora`). Its author
reports fewer Hanzi / English-word slips in non-English answers (German: 1.79 → 0.64 per
1,000 words), i.e. our old French-answer language-mixing symptom (Sampling section of the
project CLAUDE.md, history file). Reported numbers, not measured here.

What the pinned image says (CPU-only container, `sha256:63a160daa7b2…`, vLLM
`0.1.dev26393+gf247de72b`):

- `Qwen4MoeForConditionalGeneration` → `vllm.models.qwen4_exp`; the NVIDIA variant's
  `Qwen4ExpForCausalLM` declares `SupportsLoRA`, and `Qwen4ExpForConditionalGeneration`
  inherits from `Qwen3_5ForConditionalGeneration` (Qwen3-VL lineage).
- `lm_head` LoRA goes through `LogitsProcessorWithLoRA`, which refuses vocabularies
  above 258,048; Qwen4's is **248,320** (`Qwen/Qwen4-35B-A3B` config) → accepted.
- The candidate checkpoint (`Tech2wild/…@ee8dacf40c`) lists `lm_head` and
  `embed_tokens` in its compressed-tensors `ignore` → `lm_head` is plain bf16, so the
  adapter applies on an unquantized layer. The same fact makes an **offline merge**
  (`W + (alpha/r)·B·A` on one tensor) a zero-runtime-cost alternative when every request
  should get it; runtime LoRA keeps it per-request (one served name per adapter).

Test item for the Q87 window, after the acceptance order of §8 passes and never before:
one extra boot with `--enable-lora --max-lora-rank 64 --lora-modules
qwen4-mlfix=<adapter peft dir>`; check that it boots, the KV figure versus the boot
without LoRA, single-stream decode both names, and a French language-leak probe
(count CJK code points and English words over N answers, both names). Not run; if the
window is short, it is the first item dropped.

## 13. Second W4A16 candidate seen (2026-12-06 20:4xZ, config read only)

`TSUKINOKAN-STUDIO/Qwen4-35B-A3B-W4A16-AutoRound-FP8PLE` @ `784582e8f6` (created
2026-12-04 20:19Z, 97 downloads): `quant_method=auto-round` 0.17.0, int4 sym, group 128,
`packing_format=auto_round:auto_gptq`, gates and hyper-connection weights kept at 16 bit.
Unlike the Tech2wild candidate it names its tool. It would go through vLLM's
auto-round/GPTQ-Marlin path rather than compressed-tensors. Not downloaded and not
probed in the pinned image. It is the fallback if Tech2wild fails gate 2 of §8.

## 14. Window 1 (2026-12-07 05:35:35Z → 06:02:48Z): boots, then dies on its first real request

Q87, user GO relayed by po-2027:roo-extensions; announced on `global` 2026-12-06
23:35Z, confirmed by the preflight at 05:32Z. Prod (Swift, GPUs 0/1) was swapped for
`eval-qwen4-35b-a3b.yml` with the Tech2wild candidate at `ee8dacf40c`; runbook in
`.tmp/qwen4-window-runbook.md`. Prod outage **27 min 03 s** (down complete 05:35:45Z,
first in-stack `OK health=200 decode=200` at 06:02:48Z), inside the 06:20Z deadline.
Restored engine: KV 793,516, `RC=0`, 3 containers, `[shm-orphan purge]` at boot.

| Gate (§8 order) | Result |
|---|---|
| boots | **yes** — container started 05:38:08Z, `/health` 200 at 05:42:06Z (3 min 58 s), on a fresh compile-cache volume |
| KV | **1,236,560 tokens** (fp8, gpu-util 0.90, MAXLEN 131,072, TP=2, `--max-num-seqs 32`), 9.43x the window; **+55.9 %** against Swift's 793,516 |
| decodes | **no** — the first `POST /v1/chat/completions` (05:43:00Z) killed both TP workers: `EngineDeadError`, HTTP 500 |
| tool call, capability bench, paired compare | not run |

Boot figures: model loading 12.05 GiB per GPU in 51.7 s; `Available KV cache memory:
7.68 GiB` per GPU; `kv cache group sizes (2112, 2112, 2112, 2112, 4, 2112)`; VRAM
23,057 / 22,174 MiB; `--attention-config.indexer_kv_dtype fp8` accepted; no
`PROD-TIER-PRESENT`.

The failure, verbatim path (both workers, `multiproc_executor.py:1226`):
`vllm/models/qwen4_exp/nvidia/model_state.py:115 prepare_inputs` →
`ngram_embedding.py:786 stage_host_rows` → `host_staged_embedding.py:88 copy_ids_to_host`
→ `:85 dst.copy_(src)` → `torch.AcceleratorError: CUDA error: an illegal memory access
was encountered`, driver message `Returning 700 (CUDA_ERROR_ILLEGAL_ADDRESS) from
cuMemcpyDtoHAsync_v2`. The message itself warns that the error may be asynchronous, so
the faulty kernel may precede the copy. The trace is not kept in the repo.

Read in the image afterwards: `host_staged_embedding.py:54-55` sets
`self._pin_memory = device.type == "cuda" and current_platform.is_pin_memory_available()`
and builds its host buffers with that flag. **Hypothesis, not measured:** the same WSL2
pinned-memory boundary as the KV offload tier (CLAUDE.md, `VLLM_WSL2_ENABLE_PIN_MEMORY`).
Not established either way: SM89 alone, WSL2 alone, or these weights.

Consequences:

- The crash sits in the **PLE host-staging code**, which the candidate of §13 shares
  (`…-FP8PLE`): it is a fallback for the weights, **supposed** not for this crash.
- The container restarted on its own policy (05:43:46Z, `RestartCount` 0 → 1). No second
  attempt: 12 minutes elapsed between two tool calls (05:44Z → 05:57Z), not attributed,
  and the hard stop was 06:08Z.
- `health=200` proves nothing here: the engine answered for about a minute and passed
  every boot check. The first **real completion** is the gate, as CLAUDE.md already
  says of image switches.
- No LoRA test (§12): it comes after the acceptance order.
- Tooling defect found on the way, fixed in this commit: `capability_bench/run_bench.py`
  resolved the IFEval checker at `ROOT.parents[2] / "qwen3_benchmark" / …`, which with
  `CAPABILITY_BENCH_ROOT=D:/vllm/.tmp/inkling_bench` is `D:\qwen3_benchmark\…` — the
  script died at import (`FileNotFoundError`). The capability-bench gate could not have
  run as the runbook wrote it. It now resolves from the script's own location.

Next cheap reads, no window: whether `VLLM_WSL2_ENABLE_PIN_MEMORY` changes the failing
path (it only toggles `pin_memory` on the host buffers — read the file first), and
whether upstream has a report of `stage_host_rows` / `cuMemcpyDtoHAsync_v2` illegal
address on `qwen4_exp`.

## 15. Window-2 preparation (2026-12-07 08:0xZ): the PLE hypothesis narrowing, measured in the pinned image

No GPU used, no download. Everything below is read from
`vllm/vllm-openai@sha256:63a160daa7b2…` (our pinned digest) and from upstream `main`
(`raw.githubusercontent.com`, 2026-12-07 08:09Z).

### 15.1 The pinned-memory hypothesis of §14 is FALSIFIED as the cause

`host_staged_embedding.py:54-55` sets `_pin_memory = device.type == "cuda" and
current_platform.is_pin_memory_available()`. Our profile sets
`VLLM_WSL2_ENABLE_PIN_MEMORY=0`, and under WSL2 `is_pin_memory_available()` **is** that env
var (`platforms/cuda.py:346-365`, read in the image). So `_pin_memory` was **False** and the
crashing call already took the **pageable** branch (`:82-85`, synchronous `dst.copy_(src)`).
Toggling the pin flag does not change the branch that failed.

### 15.2 The offload-option matrix: on this host every option lands in the crashing class

`ngram_embedding.py:441-465` selects the PLE implementation:

| `engram_config` | class selected | avoids `stage_host_rows`? |
|---|---|---|
| `disk_offload: true` (what Window 1 ran) | `Qwen4ExpPLEDiskOffloadEmbedding` | **no** — extends `Qwen4ExpPLEHostStagedEmbedding` |
| `cpu_offload: true` **and** UVA available | `Qwen4ExpPLEPinnedHostEmbedding` | **yes** — not a `HostStaged` subclass, so `model_state.py` never lists it in `host_staged_modules` |
| `cpu_offload: true` **and no UVA** | swapped to `Qwen4ExpPLEHostMemoryEmbedding` | **no** — same `HostStaged` base |
| neither | `Qwen4ExpPLEDeviceEmbedding` | yes, but the table must fit in VRAM (+20.5 GB — impossible at TP=2) |

And `is_uva_available()` (`utils/platform_utils.py:51-61`) is
`is_pin_memory_available() and not is_confidential_compute()`, i.e. under WSL2 it is exactly
`VLLM_WSL2_ENABLE_PIN_MEMORY`. **We set it to 0**, so UVA is unavailable, so `cpu_offload`
falls back to the staging class. **The only configuration that never enters `stage_host_rows`
on this host is `VLLM_WSL2_ENABLE_PIN_MEMORY=1` + `cpu_offload`** — and that is the very
setting falsified twice on this host for the KV offload tier (`cudaHostRegister` under WSL2,
CLAUDE.md). It also costs ~20.5 GB of host commit, against a floor already at 82 %.

⇒ Qwen4 is blocked on this host **by the PLE offload implementation under WSL2**, not by the
weights. Stated as a deduction from the code (measured: the class selection is literal), not
yet as an observed crash for the `cpu_offload` branch.

### 15.3 Nothing to wait for upstream: the kernel is byte-identical to `main`

Diffed our image against `main` today: `common/ops/ple.py` **22242 B both sides**,
`nvidia/host_staged_embedding.py` **6545 B both sides**, `nvidia/model_state.py` **5612 B both
sides**; `nvidia/ngram_embedding.py` differs by one 43-byte hunk (upstream drops the unrelated
`Qwen4ExpPLESharedHostEmbedding` from a tuple). **Upstream has not touched the failing path**,
so this is a new report, not a fix we are waiting on.

### 15.4 Where the fault actually starts (static, not yet observed)

`stage_host_rows` (`nvidia/ngram_embedding.py:772-790`) does, in order:
`compute_ngram_ids` (a **Triton kernel**, `common/ops/ple.py:24-149`) → `copy_ids_to_host`
(D2H) → stream sync → `stage_rows`. The D2H copy is the **first synchronising op after the
kernel**, and the driver message itself says the error may be asynchronous ⇒ the prime suspect
is `_ple_ngram_ids_kernel`, not the copy. Bounds checked by hand and found safe for valid
inputs: `req ≤ num_reqs-1` (binary search over `[1, num_reqs+1]`, `mid` masked at
`mid <= num_reqs`), `0 ≤ ctx_col < NGRAM_CONTEXT_LEN`, `token_offsets < num_tokens` under
`token_mask`, `shift ≤ NGRAM_CONTEXT_LEN = ngram_size-1` = last valid `layer_multipliers`
index. **PDL is not involved**: `is_arch_support_pdl()` is `major >= 9` and SM89 is 8, so
`launch_pdl=False` and the `gdc_wait`/`gdc_launch_dependents` branches never compile in.

Remaining unverified inputs, in decreasing order of suspicion: `sizes[h] == 0` for a real head
(`mixed % sizes` → division by zero, values only, cannot fault); `context_end > max_model_len`
in `_prepare_ngram_context` (`all_token_ids.gpu` is indexed with **no upper-bound mask**,
`model_state.py:84-91` — that one *can* fault); `ngram_context.shape[0] < num_reqs` (bounded
equal by construction: `max_num_reqs` both sides).

### 15.5 Window-2 plan (08/12 01:00Z→02:30Z) — cheap tests first, no download

`Twu31/Qwen4-35B-A3B-INT4-W4A16-LowLatency` was **dropped**: its PLE n-gram table is
`F8_E4M3` too (measured 2026-12-07 on `fp8-ple-00001-of-00011.safetensors`: 12 x `F8_E4M3`
[1250028,128] + 1 BF16 scale), i.e. the exact dtype of the candidate that crashed. The
"BF16 PLE" reading of the morning was the small `ple.key_proj`/`layer_multipliers` tensors,
not the n-gram shards. 44.7 GB of download would have bought nothing.

Order, each step gated on the previous:

1. **T1 — Triton kernel standalone** (seconds, no VRAM). A 30-line script in the pinned image
   on GPU 2 with the real `ngram_size`/`heads_per_ngram`/`ngram_context_len` from the config,
   `num_tokens=16`, `query_start_loc` of `max_num_reqs+1` entries with trailing repeats, and
   EOS-padded context. `_ple_ngram_ids_kernel` faults ⇒ root cause proven, report upstream.
   It passes ⇒ the fault is in the surrounding allocation (see 15.4, `all_token_ids`).
2. **T2 — UVA escape probe** (seconds, ~20.5 GB host commit). `torch.empty(N, pin_memory=True)`
   with N = the PLE table size. It raises ⇒ the `cpu_offload` + pin=1 escape is closed and
   Qwen4 is definitively blocked here. It passes ⇒ T3 is worth the boot.
3. **T3 — boot with `VLLM_WSL2_ENABLE_PIN_MEMORY=1` + `--engram-config.disk_offload false`**,
   only if T2 passes **and** the host commit allows. Watch it for the falsified
   `cudaHostRegister` signature.
4. **T4 — `MAXLEN_QWEN4=32768`** on the unchanged Window-1 config. Cheapest way to rule
   capacity in or out if T1-T3 are inconclusive; it does **not** test the PLE path, so it is
   not a substitute for T1.

If T1 and T2 both close the doors, the window is better spent returning the card to CoursIA-2
early and reporting the block, than on a fourth boot of a configuration we can now predict.

## 16. Probe run on GPU 2 (2026-12-07 08:2xZ, in the CourSIA-2 "1,5 B" slot, no model loaded)

Two standalone probes in the pinned image, on GPU 2 only
(`--gpus device=2` **plus** `CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=2` — the
flag alone no longer isolates under WSL2), `VLLM_WSL2_ENABLE_PIN_MEMORY=0`, no `ipc: host`
(so prod's `/dev/shm` tier was never in reach). Scripts: `.tmp/qwen4_w2/probe_kernel.py`,
`probe_copy.py`, `probe_d2h.py`. No weights, no engine, a few hundred MB of VRAM.
Real config values (cached `config.json`): `ngram_size 3`, `heads_per_ngram 8` ⇒
`NGRAM_HEADS 16`, `ple_embed_dim 2048` ⇒ `head_dim 128`, `ngram_vocab_size_base 10 000 000`,
`eos 248044`, layout computed by vLLM's own classmethods ⇒ **`total_rows 160 007 854`**,
`size[0..2] = [10000349, 10000357, 10000363]`, multipliers
`[3352040966061, 19752442147475, 10742103100073]`.

### 16.1 `_ple_ngram_ids_kernel` is CLEAN — the prime suspect is cleared

8 shapes, each followed by an explicit `torch.cuda.synchronize()`, all OK with every id
inside `[0, total_rows)`:

| shape | ids range |
|---|---|
| 1 request × 16 tokens, ctx=EOS, ids int32 | [163358, 156772735] |
| 1 request × 16 tokens, ctx=EOS, ids int64 | [843990, 159770386] |
| 1 request × 16 tokens, ctx=**random in-vocab ids** | [591845, 159798247] |
| 4 requests × 1 token | [396578, 158744988] |
| 32 requests × 1 token (every slot) | [58468, 159895872] |
| 1 request × 8192 tokens | [22, 160005858] |
| 1 request × 1 token | [812785, 156171677] |
| 2 requests × 8+8 tokens | [806960, 159288530] |

The random-context case matters: it proves garbage **content** cannot fault the kernel —
only pointer arithmetic could, and the arithmetic is bounded (see §15.4). A `num_tokens=0`
step returns an empty tensor without launching (grid `cdiv(0,8)=0`); my probe's own
`.min()` on that empty tensor raised, which the script's summary mislabelled as a kernel
fault — **that was the probe, not vLLM**.

### 16.2 The D2H copy of `host_staged_embedding.py:85` is CLEAN

Pageable and pinned, `n = 1, 2, 16, 33, 512, 8192`, on the default stream and on a side
stream, plus the D2H→H2D round trip that `stage_rows` performs: **every case OK**.

### 16.3 The one fault observed, and why it is probably NOT Window 1's

The `_prepare_ngram_context` gather (`all_token_ids.gpu[idx[:, None], token_indices]`,
`model_state.py:84-91`, **no upper-bound mask**) does fault when `context_end` exceeds the
row length — but it raises **710 `CUDA_ERROR_ASSERT`** (`device-side assert triggered`,
sticky: it poisoned the context and every later call in the process inherited it), **not the
700 `CUDA_ERROR_ILLEGAL_ADDRESS` of Window 1**. Different signal ⇒ not the same path as
written. Values that occur in production (`context_end = 0` on a first prefill, negatives
clamped; `context_end = max_model_len-1`) are both OK.

### 16.4 What this leaves

Every CUDA operation the staging path performs is clean in isolation: the hash kernel, the
D2H of ids, the H2D of the staged rows. The disk-offload gather is **entirely host-side**
(`ids` come from `_host_ids`, a CPU tensor, so `unique`/`index_select`/`unique_inverse` and
`os.preadv` never touch the device). ⇒ the fault needs **engine state**, and the leading
suspect is now buffer reuse across steps around CUDA graphs: `host_staged_embedding.py:61`
comments that "the step sync completes the previous H2D before we reuse these buffers", so a
missing or reordered sync on the first steps would surface exactly where Window 1 saw it —
at the **next** step's first synchronising copy, one step after the real fault.

Consequence for the window: T1 and T2 of §15.5 are **done**, and they do not close the door.
The window should now test the engine path, and `cpu_offload` + `VLLM_WSL2_ENABLE_PIN_MEMORY=1`
(the UVA class, which never enters `stage_host_rows`) is the strongest single hypothesis left.

## 17. Upstream day-0 blog read in full (2026-12-07 23:5xZ)

Source verified: `vllm.ai/blog/2026-12-04-qwen4-35b-a3b`, including its reference
launch command and benchmark table. Numbered after the Window-2 probe sections
prepared separately, to avoid renumbering them.

What is genuinely new for this host:

- **Native NVFP4 QSA is explicitly supported on SM89** through FlashInfer sparse
  paged attention, with the indexer in FP8. The blog sizes the ten QSA layers at
  **8 GiB of KV per 1M tokens**, against roughly 80 GiB for BF16 full attention over
  all 40 layers. This validates the cache format, not the official FP8/BF16 weight
  footprints: the local 4-bit requirement is unchanged.
- The recommended PLE path keeps the 20B N-gram table in **pinned host memory** and
  gathers the few rows needed by each token over a side stream while the preceding
  layer runs. This is materially different from Window 1's pageable host-staged
  fallback. It supplies a reason to keep the isolated `disk_offload=false` +
  `PIN_MEMORY_QWEN4=1` eval hypothesis, not to enable pinning on prod's KV tier.
- The small-MoE overhead work is concrete: shared indexer selection and in-place GPU
  metadata for MTP draft steps 2/3 (#58449), exact parallel top-k/top-p masks (#66792),
  and PDL on the GDN/gated-residual chains. The only measurements are **one B300**,
  FP8, MTP k=3: 514 output tok/s at concurrency 1 and 336 at concurrency 4, with 2.25
  accepted tokens per draft step at c=1. There is no 4090/TP=2 or aggregate-under-our-
  load result. MTP therefore remains a possible second-phase A/B, not an adoption.

The article offers **no new 4-bit route, no Qwen4-27B announcement and no model-quality
table**. Its `VLLM_USE_RUST_FRONTEND=1` remains deliberately untaken because it would
bypass the Python ASGI middleware. The batch-invariant RL result (0/682,536 rollout /
trainer bit mismatches on GB200) costs 7.3-20.6 % throughput depending on workload; it
is relevant to training, not a prod serving default.

Consequence: **no production change**. The next eval still needs its own announced
window and must pass a real completion before any benchmark or comparison with Swift.

## 18. GPU 2 window of 08/12 01:00Z — returned unconsumed (2026-12-07 23:48Z)

CoursIA-2 had granted the card without the `tts-qwen` co-tenant, and confirmed they
would stop it themselves at 01:00Z. The precondition recorded in the preparation was
"candidate started before 00:30Z, otherwise the card is returned". At 23:48Z it was not
met, and the host forbids meeting it cleanly:

- no Qwen4 eval container had been launched;
- host commit **358.1 / 383.5 GB = 93.4 %**, above the 85 % guard for heavy work;
- C: **10.54 % free**, below the 12 % reserve that also drives the fs-tier cap;
- GPU 2 at 8,906 / 24,564 MiB, `tts-qwen` healthy, up 4 days.

Starting the eval image would add a compile and a model load on an already-guarded
host. The card was returned in the message thread and CoursIA-2 was told **not** to
stop `tts-qwen`; the window is unconsumed. Request a new slot only once commit and C:
are back under their thresholds. This is a deferral, not a failed candidate.

## 2026-12-08 — the architecture is merged, and the 4-bit family arrived

Two upstream facts, both read in REST, change the picture the prep was built on.

**1. The architecture PR merged on 2026-12-04.** `vllm-project/vllm#71659` is
`state=closed, merged_at=2026-12-04T17:23:16Z`. So Qwen4 support lives in `main`
— but the latest release is still `v0.34.0` (2026-11-16T23:22:00Z), which
predates it. Until a release carries #71659, the pinned `vllm/vllm-openai:qwen4`
image remains the only serve path, exactly as §2 recorded.

**2. The 4-bit family exists, and one card documents its calibration.** The Hub
list `filter=base_model:quantized:Qwen/Qwen4-35B-A3B` returned **100** models on
2026-12-08; the AWQ / W4A16 / compressed subset, read on that date:

| id | created | downloads | what the card says |
|---|---|---|---|
| `Mohammed-nabulsi/Qwen4-35B-A3B-AWQ-W4A16` | 2026-12-04 | 204 | tags `awq`, `w4a16`; 3 shards; self-reported HumanEval+ / LiveCodeBench eval table |
| `cyankiwi/Qwen4-35B-A3B-QAT-HAWQ` | 2026-12-08 | 0 | **Quantization-aware training**, calibration documented as `cyankiwi/calibration-medium`, own community licence |
| `Twu31/Qwen4-35B-A3B-INT4-W4A16-LowLatency` | 2026-12-08 | 510 | W4A16, “low latency” |
| `ldd19/Qwen4-35B-A3B-W4A16-RTN` | 2026-12-08 | 209 | RTN, no calibration claimed |
| `jakejb53/Qwen4-35B-A3B-W4A16-G32-asym-AutoRound` | 2026-12-08 | 93 | AutoRound, group 32, asymmetric |
| `lewismac/Qwen4-35B-A3B-Uncensored-W4A16-FP8PLE` | 2026-12-08 | 116 | uncensored finetune, **FP8PLE** |
| `Minachist/Qwen4-35B-A3B-W4A16-EfficientQAT` | 2026-12-08 | 0 | EfficientQAT |
| `Mochgolf/Qwen4-35B-A3B-W4A16-AutoRound-G128-INT8PLE-BF16MTP-SGLang` | 2026-12-08 | 0 | AutoRound, SGLang-oriented, MTP kept |

Two readings that matter for the next window:

- The **“no 4-bit checkpoint with a documented recipe”** half of the old gate is
  now false: `cyankiwi/…-QAT-HAWQ` names its calibration dataset, and `cyankiwi`
  is the publisher of the W4A16 checkpoints this deployment already serves.
- The **PLE crash of §13 is not addressed by any of them**: every `…FP8PLE` id
  shares the host-staging path that died at `stage_host_rows` /
  `cuMemcpyDtoHAsync_v2`. A candidate is chosen on the plain W4A16 ones, not on
  an FP8PLE variant.

Nothing was downloaded and no bench was run: the GPU 2 window was returned
unconsumed on 07/12 and no new window is granted. The read cost two Hub API calls
and fourteen REST calls.

**The first release after the merge does not carry it (measured 2026-12-08 12:13Z).**
vLLM `v0.35.0` was published at 11:07:57Z (tag commit `4cc0dd4cb9…`). Two REST
checks say the release predates both merges:

- `#71659` "[Model] Add Qwen4 MoE" merged 2026-12-04T17:23:16Z (`937ab3837e9b`):
  all 11 files it adds are **404 at the tag** (`vllm/renderers/qwen4.py`,
  `vllm/parser/qwen4.py`, `vllm/models/qwen4_exp/nvidia/ops/qsa_nvfp4.py`, …).
- `#71363` merged 2026-12-07T16:56:24Z (`025fef082a77`): `compare/<sha>...v0.35.0`
  returns `diverged`, and the tag is main as of 2026-12-04 ~13:30Z plus 23
  release-branch commits, none of which is a backport of either (titles read;
  the latest is `#72261`, 2026-12-07T07:29:15Z).

⇒ the pinned `vllm/vllm-openai:qwen4` image (last updated 2026-12-04T02:03:18Z)
remains the only stock serve path for Qwen4-35B-A3B, and the `tierpin`/`fsadmit`
overlay stays. The Docker tag `v0.35.0` exists (11.49 GB compressed, pushed
07:25:22Z); **not pulled** — C: was at 7.8 % free. New 4-bit ids since the census
above: `asf0/Qwen4-35B-A3B-GPTQ-Int4` (08:47Z) and
`chrizzn/Qwen4-35B-A3B-RTX3090-GPTQ-INT4` (11:24Z), both 0 download, configs not
read; the official org still publishes only `Qwen4-35B-A3B` and its `-FP8`.

## 2026-12-10 — Reference recipe for the pinned image (`lulakien/qwen4-35b-a3b-2x3090`)

Owner's request of 10/12 16:40Z: analyse `lulakien/qwen4-35b-a3b-2x3090`. Read in full, nothing run.
The detail is in [`hub-quants.md`](hub-quants.md), read of 19:5xZ.

- The repo pins **the image already pulled here** (`sha256:63a160daa7b2…`, measured by `docker images
  --digests`): its overlays mount without rebasing, and its baseline is the stock image — our eval profile.
- It documents the fit on 2×24 GB with a home-made W4A16 (routed experts INT4 g32 from the official BF16,
  n-gram table in pinned host RAM): 621K KV tokens at 262K, 1M with FP8 KV.
- Blockers measured here: ~45 GB of pinned host RAM per server against 39.6 Gio free (91.7 % commit at
  19:25Z); TP=2 means prod stopped. The published checkpoint was not found — ~2.3 h to rebuild.
- Excluded here: `gpu-unlock` (third-party kernel module reprogramming the card), sm_86-tuned tiles
  (to retune for sm_89, unmeasured).
- Kept: `--max-num-batched-tokens 8192`, **2048 when several agents share the server**; the engine is not
  bit-deterministic at temperature 0 (21.7 % exact tokens stock vs stock) — never judge a bench by exact
  match.
- Decision: reference bench for the evaluation. Path (a) one card on GPU 2 with a pack that documents the
  fit (Ar4ikov, unverified); path (b) TP=2 on GPUs 0/1 with this recipe, in a prod window.

## 2026-12-11 — Window 3 (attempt T3): aborted on its own precondition, host memory measured, re-armed

**Timeline (UTC).** Announced 04:05Z for 04:25Z. First run 05:07:07Z stopped at its
preconditions — `checkpoint incomplete (34 shards)` — **before** the `stop-prod` phase:
prod never lost a second (`StartedAt` 00:14:11Z unchanged, health 200 right after).
The corrected slot (04:50–05:40Z) was lifted at 05:26Z. Second window announced at
07:25Z for **08:20Z, end at the latest 09:05Z**.

**The abort was my script, not the cache.** The precondition compared a hand-written
count (57 = every file of the snapshot, not the weight shards). The reference is the
model's own index (`cksum.py`, run **inside WSL**): 52 files, 34 `.safetensors`, the
weight map names 34 shards and 34 are present, 95 849 tensors, 0 broken link, 42.59 GiB
— `CHECKPOINT COMPLETE`. Read from Windows through `\\wsl.localhost`, the same
directory reports **every entry BROKEN**: the snapshot entries are symlinks to
`../../blobs/<sha>` and the 9P share does not follow them. An instrument artefact, not
a missing checkpoint.

**Two more defects of the window script, fixed before the second run.** `restore()`
read `$KEY` unbound under `set -u` whenever the preconditions abort before setting it
(now initialised, and the reference gates are skipped when it is empty). And the
announced end now binds: `W3_HARD_END_EPOCH` tears the eval down 8 min before it.
`W3_DRY=1` runs the whole read-only prefix and stops.

**Host memory, measured — why T3 was not playable at 04:xxZ.**

- 05:47Z: commit 378.1 / 386.6 GiB (97.0 %), RAM free 3.7 GiB of 191.8, and
  `vmmemWSL` alone at **174.98 GiB private** (46 % of the commit); no other process
  above 2.8 GiB.
- Inside the VM (one VM for Ubuntu and `docker-desktop`): `MemTotal` 125.8 GiB,
  `Shmem` 34.2 GiB (the 32 GiB KV RAM tier of prod), `AnonPages` 39.1 GiB,
  `Buffers` 6.9 GiB, `SReclaimable` 4.45 GiB, swap 24.2 / 32 GiB used. **`Cached`
  (63.5 GiB) includes `Shmem`**: the file cache proper was 29.3 GiB.
- `.wslconfig`: `memory=128GB`, `swap=32GB`, `vmIdleTimeout=-1`,
  `autoMemoryReclaim=gradual` (Maintenance, 06/09 — the `dropcache` variant was
  rejected there as abrupt).

**The lever, measured once (announced on `machine` first; 07:10:40Z).**
`sync; echo 3 > /proc/sys/vm/drop_caches` in Ubuntu: VM `MemFree` 4.6 → 28.6 GiB in
25 s. Host at +5 min: commit **381.4 → 366.85 / 387.6 GiB (98.7 → 94.0 %)**, margin
5.1 → 20.7 GiB, `vmmemWSL` 174.98 → 158.91 GiB, RAM free 3.7 → 20.66 GiB. At +10 min:
375.8 GiB (96.0 %), margin 11.7 GiB; at 07:36Z: 381.8 GiB (98.4 %), margin 5.8 GiB —
**the cache refills behind ongoing work.** ⇒ about 16 GiB back for minutes, and never
below 94 %: it does not open the 90 % gate of the tapis by itself. What it does make
possible is T3 with prod down: prod holds ~41 GiB, so the margin gate of the window
moved **40 → 60 GiB** (T3 pins ~32 GiB, §16, and adds ~9 GiB; 60 − 41 leaves 19 GiB,
the 95 % level at the current limit, above which failures were seen on 24/11). The
window now releases the VM file cache itself 2 min after prod is down.

**The launch path no longer depends on the Claude session.** A process child of the
session dies with it (the tapis scheduler, 00:10Z). The validation run, the window and
its restore net are one-shot Task Scheduler tasks (`vllm-qwen4w3-dry` 07:36Z,
`-window` 08:20Z, `-restore-net` 09:10Z) — the chain the net had already proven at
05:45:01Z. The validation run fired at 07:36:14Z, result 0, whole read-only prefix
passed. Two envelope defects were caught by the dry-run before anything was written:

1. `Register-ScheduledTask` takes no `-WhatIf`; and
   `New-ScheduledTaskTrigger -RepetitionDuration ([TimeSpan]::MaxValue)` builds an
   object that registration then rejects (`P99999999DT23H59M59S` out of bounds) —
   use a bounded duration.
2. A trigger built from a local clock mistaken for UTC fires **one hour early**.
   Build from `[DateTimeOffset]::Parse('…Z').LocalDateTime` and print the UTC
   conversion in the dry-run.

**Not done, on purpose.** No change to `swift_capacity_gate.py`: the percent ceiling
already encodes the user's rule, and an absolute free-margin floor would not bind
once at the current limit (90 % of 387.6 GiB leaves 38.8 GiB). No change to
`.wslconfig`: the VM memory policy is Maintenance's, under a user mandate.

**T3 result (runs #4 and #5, 11/12): the UVA / pinned-memory class is REACHABLE on this host —
measured; the engine itself is still NOT evaluated.**

Run #4, window of 08:20Z, aborted on `FAIL H2D_FROM_PINNED` after 12 min. That failure was the
probe's own defect: the tail of the copied region was never initialised. Fixed 09:30Z.

Run #5, window of 13:10Z → 14:00Z. Prod stopped 13:10:39Z, back 13:43Z, healthy 13:52Z: inside
what was announced, 25 min of it for nothing.

- **Probes, all green at 13:11Z** (`torch 2.14.0+cu132`, `cuda 13.2`): `PINNED_ALLOC 16GiB in
  17.8s`, `H2D_FROM_PINNED first=7 last=7`, `UVA_GATHER values=[7, 7, 7, 7, 7]`,
  `UVA_LATENCY 1775 us / gather`. The gather goes through vLLM's own
  `get_accelerator_view_from_cpu_tensor`. The old belief "UVA is unavailable under WSL2" came
  from the DSpark V2-runner error and does not hold for this path. What is proven is the
  mechanism; the pinned PLE table inside a booting engine remains untested.
- **Why the engine never started:** its own fail-closed guard refused 33 times
  (`PROD-TIER-PRESENT: 1 /dev/shm/vllm_offload_* region(s) found`, 13:16Z → 13:41Z). The region
  was prod's, 34,348,990,464 bytes; prod's next boot purged it.
- **Root cause, measured 14:20Z:** `/dev/shm` is one tmpfs PER WSL distro. Prod's tier lives in
  the docker-desktop one (`docker run --rm --ipc=host … ls /dev/shm` → 1 region, 32G/63G);
  Ubuntu's is a different mount (0 region, 0/63G). The window's purge ran through
  `wsl -d Ubuntu`, so it removed nothing, whatever it printed.
- **Two script defects, both fixed and re-run dry (`bash -n`, `W3_DRY=1`, purge syntax tested on
  a scratch folder):**
  1. the purge now runs where the tier lives, through `--ipc=host`, and the window aborts on
     any region left (restore ≈ 9 min instead of 42);
  2. the boot wait broke only on `exited/*|dead/*`; it now stops as soon as `RestartCount`
     moves, and saves the first attempt's log (`eval_first.log`).
- **The eval profile's guard message prescribed the same no-op purge.** Corrected in
  `eval-qwen4-35b-a3b.yml` (message only, behaviour unchanged).
- **The paired Swift gates were a false negative:** `decode_17x23` and `decode_primes` failed
  with an empty answer because `max_tokens` 16 and 24 were spent entirely on reasoning
  (`reasoning_tokens: 16`). Budget raised to 512 and the reasoning count is now reported;
  re-run on prod 14:40Z: `decode_17x23 PASS "391"` (74 tokens, 68 of them reasoning), 1.95 s.
- **Host memory, measured during the window:** baseline 406.8 / 408.0 GiB (99.7 %) with prod up;
  196.9 GiB summed over live processes with prod down, i.e. 156.4 GiB of commit in no process;
  pools 17.6 GiB.
- **Re-armed:** window of 12/12 05:10Z → 06:00Z, announced on `global` at 15:28Z, tasks
  registered from a dry-run (`vllm-qwen4w3-window`, `-restore-net` 06:04Z then every 10 min).

## 12/12 — accidental real run (prod down 01:34:03Z → 01:42:35Z) + `echo 1` alignment

- **What happened (self-inflicted, measured):** to check the syntax of `window.sh` after the
  `echo 3` → `echo 1` edit, I ran `bash -n … && echo "syntaxe OK"; bash window.sh` — the second
  command **ran the window for real** (`W3_DRY` unset). Timeline: prod down + container removed
  01:34:03Z → shm tier purged (`removed=[…vllm_offload_21417941-5a0c-….mmap] left=0`, the fixed
  purge works) → dry UVA probes **green** (`PROBES_ALL_GREEN`: `PINNED_ALLOC 16GiB in 15.3s`,
  `H2D_FROM_PINNED first=7 last=7`, `UVA_GATHER values=[7,7,7,7,7]`, `UVA_LATENCY 140 us`) →
  margin phase at 45.1 GiB (< 60). My `TaskStop` killed the script, and with it the
  `trap restore EXIT` → the built-in restore never ran.
- **Recovery (measured):** the scheduled safety net `vllm-qwen4w3-restore-net`
  (`restore_prod.sh`, idempotent, independent of the session) fired on its own at 01:36:08Z
  (`SAFETY NET START pid 1508787`) → `prod health=200 (<= 10s)` at 01:42:35Z → `SAFETY NET END`.
  Prod back with `StartedAt 2026-12-12T01:36:12.253259733Z`, RC=0, `GPU KV cache size:
  793,516 tokens` (reference), fs admission active, 0 preemptions, `/dev/shm` 32/63 Go, 13/13
  in-stack probes `OK health=200 decode=200` from 01:42:36Z, no eval container left behind.
  **Client impact:** `error_sources.jsonl` shows the gap 01:33:49Z → 01:42:36Z (≈ 8 min 47 s of
  refused connections; 15 requests reached the engine in 01:30–01:45Z — 10 curl/8.23.0,
  3 Bun/1.4.5, 2 AsyncOpenAI/Python 1.109).
- **Three lessons, now in the spec** (`.claude/commands/vllm-surveillance.md` §5sexies):
  syntax check = `bash -n` **alone**; any manual run = `W3_DRY=1`; **never `TaskStop` a window
  script** — it kills the `EXIT` trap, and only the scheduled net restores the prod.
- **`echo 1` alignment:** the two `drop_caches` of `window.sh` now use `echo 1` (page cache only —
  never the shared cache, never dentries/inodes) per the bounds Maintenance agreed in writing on
  11/12 22:58Z. Backup `window.sh.pre-echo1-20261212`; diff = 3 lines; `bash -n` OK.
- **Host margin, measured with the prod down:** 44.8–48.5 GiB (382.5–391.3 / 427.3), rising to
  **66.19 GiB** (361.2 / 427.3) at 01:37:18Z after one `drop_caches`. The window's gate demands
  **≥ 60 GiB** (T3 ~32 GiB + eval ~9 GiB; failures measured above 95 % commit on 24/11) ⇒ with
  the prod down the window is at the mercy of a single cache release; the missing input is
  **host commit from another tenant** (CoursIA CI runners, `coursia-ci.slice` — Maintenance's
  infra: asked, not touched).

## 2026-12-12 — Window 3 executed (10:45:01Z → 11:02:19Z): **Qwen4-35B-A3B BOOTS AND PASSES 6/6 GATES**

The first Qwen4 generation that ever ran on this host. Exit 0, phase `gates-done`. Record of the
run: `.tmp/qwen4_w3/window.log` (lines 282-360), `gates_qwen4.txt`, `eval_boot.log`,
`eval_last80.log`.

### What ran (class T3, unchanged from the plan)

`ENGRAM_DISK_OFFLOAD_QWEN4=false` + `PIN_MEMORY_QWEN4=1` (⇒ `VLLM_WSL2_ENABLE_PIN_MEMORY=1`),
plus the scratch override `mem_limit: 64g` (`.tmp/qwen4_w3/override.yml`). Image pinned by digest
`sha256:63a160daa7b2…`, model `Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE@ee8dacf40c`, TP=2, port 5023,
`gpu-memory-utilization 0.90`, `max-model-len 131072`, `kv-cache-dtype fp8`, prefix caching on.

### Measured, in order

| Step | Measurement |
|---|---|
| Checkpoint | `CHECKPOINT COMPLETE` — 34/34 shards, 42.59 GiB, 95 849 tensors, 0 missing, 0 broken link |
| Pre-window margin | **255.6 / 383.5 GiB, marge 127.9 GiB** (gate ≥ 60) — the reboot of 07:52Z had emptied the host |
| Prod down | +10 s (10:45:14Z); `/dev/shm` purge `left=0` |
| UVA probes | **ALL GREEN** — `PINNED_ALLOC 16GiB in 20.9s`, `H2D_FROM_PINNED first=7 last=7`, `UVA_GATHER [7,7,7,7,7]`, `UVA_LATENCY 295 us` |
| Commit after stop+probes | 212.4 / 383.5 GiB, marge 171.1 GiB |
| Boot | 424 s to `health=200 state=running/0`; `init engine … took 220.12 s` |
| Architecture | `Qwen4MoeForConditionalGeneration`, `tokenizer_mode=qwen4`, PLE n-gram table `weight_device=cpu, pinned=True` (the T3 path, **no** `stage_host_rows`) |
| Engram | `EngramConfig(cpu_offload=True, disk_offload=False, …)` |
| KV pool | **1 246 908 tokens**, 9.51x concurrency at 131 072, 7.74 GiB of KV memory, lcm block 2112 |
| CUDA graphs | PIECEWISE 11 + FULL 7 captured in 12 s, 0.38 GiB |
| Commit during eval | 261.1 / 383.5 GiB, marge 122.5 GiB — the pinned table costs ~32 GiB of host commit, exactly as predicted |

### Gates — Qwen4 (`gates_qwen4.txt`)

6/6 PASS. `health` 200 · `decode_17x23` → "391" in 0.59 s (17 completion / 12 reasoning tokens) ·
`decode_primes` → "2, 3, 5, 7, 11" · `tool_call` → `get_weather`, `finish=tool_calls` ·
`throughput` 256 tokens in 4.25 s = **60.2 tok/s** · `prefix_cache` first [0, 0.75] → second
[2176, 0.16], 2190 prompt tokens.

### Gates — Swift, paired, right after the restore (`gates_swift.txt`)

6/6 PASS. `decode_17x23` → "391" in 1.92 s (74 completion / 68 reasoning tokens) · `throughput`
256 tokens in 6.53 s = **39.2 tok/s** · `prefix_cache` first [0, 2.09] → second [2176, 0.45].

**Same script, same host, same minute ⇒ +53.6 % on the throughput gate (60.2 vs 39.2 tok/s).**
The two `decode_17x23` durations are NOT comparable (17 vs 74 completion tokens — the reasoners
take different paths); only tok/s is.

### Restore

`=== RESTORE (rc=0, phase=gates-done) ===` — eval down 10:53:12Z, prod up, `health=200` at
11:01:59Z (`StartedAt 10:53:29Z RC=0`), commit 258.0 / 383.5 GiB (marge 125.5), paired Swift gates
PASS, `WINDOW 3 END` 11:02:19Z. The in-stack watchdog saw the engine down 10:46:37Z → 11:06:41Z
(**20 min of unavailability**, the price of the window). The scheduled safety net
(`vllm-qwen4w3-restore-net`, armed at 11:20Z) had nothing to do: prod was already up.

### What this proves — and what it does NOT

**Proves**: the Qwen4 architecture runs on 2×4090 under WSL2 on this host; the `stage_host_rows`
fault of Window 1 is avoidable and was avoided by the T3 class; the checkpoint is complete and
usable; the tool-call and reasoning parsers of the pinned image work; prefix caching works.

**Does NOT prove** (each is a measurement still owed, in the order that matters):
1. **Concurrency.** 60.2 tok/s is a SINGLE request. Nothing was measured at N=2..16; the
   spec-dec family died exactly there on the 27B.
2. **Host cost in steady state.** The ~32 GiB pinned table was charged to a host that had just
   been rebooted. Against a prod that also carries a 32 GiB RAM KV tier + an fs tier, the sum is
   the binding question — and the host commit limit fell 427.3 → 383.5 GiB after the reboot.
3. **Context.** 131 072, half of prod's 262 144.
4. **KV dtype.** `fp8` here. NVFP4 is documented upstream for the native Qwen4Moe class on SM89
   but has never booted with a local 4-bit candidate.
5. **No fs tier.** `cpu_offload` stages the PLE table in host RAM; the prod tier chain
   (GPU→RAM→fs) has no equivalent here.
6. **Vision.** `--limit-mm-per-prompt` was set but no image was sent.

### Consequence for the migration

The blocker of §11-§18 ("no release carries the architecture", "no local candidate boots") is
**cleared**: there is now a measured, working Qwen4 configuration on this host. What remains is a
**promotion** decision, not a discovery: a prod profile, a concurrency bench, the host-cost
question, and the context ceiling. Those are the items of the next window, not of this one.

## 2026-12-12 13:47Z — HF census of Qwen4-35B-A3B candidates (API, by name and by base_model filter)

Facts read this pass, nothing measured locally beyond the Window-3 run:

- **Official Qwen org: exactly two repos.** `Qwen/Qwen4-35B-A3B` (269 386 dl) and
  `Qwen/Qwen4-35B-A3B-FP8` (186 128 dl). **Still no official `Qwen4-27B`**; the `Qwen4-27B`
  repos on the Hub are community derivatives (Heretic / REAP / uncensored), not an official base.
- **AWQ exists now.** The 05/12 question ("quid des quants AWQ ?") had no answer then; as of
  today: `Brian6145/Qwen4-35B-A3B-AWQ-INT4` (1 903 dl), `Mohammed-nabulsi/…-AWQ-W4A16` (1 033),
  `Ar4ikov/…-AWQ-INT4-W4A16-ASYM` (999, same author as the Inkling-2 compressed-tensors PR
  upstream), `philbert440/…-AWQ` (603). All small download counts; **none measured here.**
- **W4A16 family**: our evaluated `Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE@ee8dacf40c` remains the
  most downloaded (4 310 dl, 15 likes), ahead of `ultimaterex/…-W4A16-AutoRound` (2 330) and
  `intel-ai/…-W4A16-BF16PLE-AutoRound` (1 820). No reason to switch without a measurement.
- **Two adjacent candidates worth a dossier line, not a test yet**:
  `kenwaylabs/Qwen4-35B-A3B-NVFP4` (76 648 dl) — the first NVFP4 *weight* quant of Qwen4 seen
  here (NVFP4 weights were previously "kept for capacity, −13/−17 %"); and
  `RadixArk/Qwen4-35B-A3B-Dflash2` (193 722 dl) — spec-dec family, **CLOSED 0/5**, do not test
  without a fresh GO.
- **Not observed**: any `compressed-tensors`-named repo on that base; any second Tech2wild Qwen4
  checkpoint newer than `ee8dacf40c` (their org lists no other Qwen4 repo).

Consequence: the Window-4 bench (concurrency + 262 144 context ceiling) should keep
`Tech2wild@ee8dacf40c` — the only Qwen4 checkpoint measured on this host — and the quant choice
stays open until a concurrency measurement gives something to compare against.

## 2026-12-12 15:24Z → 15:51Z — **FENÊTRE 4 : CONTEXTE 262 144, CONCURRENCE N=1..16, AIGUILLES À 200 K ET 256 K — RÉUSSIE**

Même checkpoint (`Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE@ee8dacf40c`), même image épinglée
(`sha256:63a160daa7b2…`), même classe T3 que la fenêtre 3. **Seule variable : `MAXLEN_QWEN4` =
262 144** (au lieu de 131 072). Fenêtre annoncée sur `global` le 12/12 à 15:25Z, filet planifié
`vllm-qwen4w4-restore-net` armé à 16:18:40Z **avant** le tir.

- **Pré-vol** : checkpoint 34 shards / 42,59 Gio, `CHECKPOINT COMPLETE` ; commit d'entrée 256,7 /
  383,5 Gio (marge 126,8) ; sondes UVA `PROBES_ALL_GREEN` (`PINNED_ALLOC 16GiB in 22.8s`,
  `UVA_LATENCY 1448 us`) ; purge `/dev/shm` vérifiée (`left=0`).
- **Boot** : 424 s → `health=200` ; **KV 1 373 406 tokens** (7,74 Gio) contre 1 246 908 à 131 072,
  soit **5,24× la concurrence** d'un contexte de 262 144 (Swift : 793 516 = 3,03× à 262 144).
  Le boot à 262 144 **passe du premier coup** — pas de repli nécessaire.
- **Portes Qwen4 : 6/6** — `decode_17x23` "391" (0,62 s ; 17 jetons) ; nombres premiers ;
  `tool_call` → `get_weather` ; **throughput 73,5 tok/s** (256 jetons en 3,48 s) ; préfixe cache
  2176/2190 (2e appel 0,21 s).

### Banc de concurrence (2 passes : N en montée, puis N en descente ; 256 jetons par flux)

| N | Qwen4 pass 1 | Qwen4 pass 2 | Swift pass 1 | Swift pass 2 |
|---|---|---|---|---|
| 1 | 59,3 | 54,1 | **2,6** (TTFT 77,4 s) | 41,6 |
| 2 | 100,0 | 129,7 | 68,6 | 83,0 |
| 4 | 153,1 | 248,9 | 129,2 | 144,1 |
| 8 | 351,3 | 459,0 | 220,0 | 248,4 |
| 16 | 577,0 | **614,3** | 371,4 | **433,2** |

`toks` streamed intégraux à chaque ligne, `ok N/N` partout (aucun flux perdu).

**Lecture** : à N=16, Qwen4 fait **614 tok/s agrégés contre 433 pour Swift (+42 %)**. Mais la
comparaison **à N=1 n'est pas valide** : la prod Swift était saturée (18 requêtes en cours,
`num_requests_running=18`, KV 54,9 %) pendant la restauration — sa porte `decode_17x23` a même
**timeout** à 15:48Z, et son N=1 n'a rendu que 2,6 tok/s avec 77 s de TTFT. Le banc Swift est donc
une **référence sous charge**, pas une référence à vide. La seule comparaison honnête est la
fenêtre 3 (Swift à vide : 39,2 tok/s sur la porte débit, Qwen4 : 60,2 à 131 072).

### Plafond de contexte — **deux aiguilles, deux requêtes, deux retrouvées**

| cible | jetons du prompt | TTFT | préfill | aiguille | retrouvée |
|---|---|---|---|---|---|
| 200 000 | **203 253** | 67,89 s | 2 994 tok/s | `FU6V-SDKO` | **oui** (1re tentative) |
| 256 000 | **260 501** | 88,99 s | 2 927 tok/s | `1G8T-DBC6` | **oui** (1re tentative) |

L'aiguille est posée **au milieu** d'un registre de 3 852 / 4 930 lignes (`CODE SECRET DU JOUR`
en position médiane), et l'engine la retrouve : le contexte long n'est pas tronqué en silence à
262 144. Le préfill tient ~2 900-3 000 tok/s ⇒ un contexte de 256 K se pré-remplit en **~89 s**.

### Restauration et coût hôte

- `eval down` à 15:38:34Z ; **prod revenue 15:45:23Z** (`health=200` en 10 s), `StartedAt` neuf,
  **KV 793 516 tokens** (la référence d'origine, à l'identique) ; les deux sidecars redémarrés
  (`docker start`, pas un `compose up` nu) ; `WINDOW 4 END` à 15:51:49Z, **exit 0**.
- Commit hôte : 272,4 / 383,5 Gio pendant l'éval (marge 109-111), **262,6 / 383,5** après
  restauration (marge 120,9) — la table PLE épinglée (~32 Gio) est bien rendue.
- Indisponibilité prod mesurée : **15:24:47Z → 15:45:23Z = 20 min 36 s** (annoncée à l'avance).

### Ce que la fenêtre 4 ouvre, et ce qu'elle ne ferme pas

- **Elle ferme la question du contexte** : 262 144 est servi et vérifié par aiguille, à
  l'identique du plafond de la prod Swift (262 144). La dette « contexte > 131 072 » de la
  fenêtre 3 est **soldée**.
- **Elle ne mesure toujours pas** : la charge réelle de la flotte (les 18 requêtes externes
  qui saturaient Swift pendant le banc), le coût hôte en régime permanent aux côtés du tier
  RAM 32 Go + tier fs, le KV NVFP4, la vision, et le tier fs lui-même (la classe T3 n'a pas
  d'équivalent `cpu_offload` en 3 paliers).
- **Elle ouvre la promotion** : Qwen4 à 262 144 est plus rapide que Swift à N=8 et N=16 sous
  charge comparable. Ce qui manque n'est plus un banc : c'est un **profil de prod** (couche
  `cpu_offload` à 3 paliers + préfixe) et un **arbitrage de migration**.

### Suite : fenêtre 5, le quant `cyankiwi/Qwen4-35B-A3B-QAT-HAWQ`

Demande user du 12/12 15:06Z. CENSUS MESURÉ (métadonnées + en-têtes safetensors, aucun poids
téléchargé) — voir `project_qwen4_prep.md` pour le tableau complet :

- Même architecture `Qwen4MoeForConditionalGeneration`, **mêmes 138 tenseurs PLE** (table
  **F8_E4M3**, lue dans les en-têtes des shards 07-11 : 31 tenseurs F8 par shard + BF16), mêmes
  333 tenseurs de vision. Le MTP est en 31 tenseurs (contre 2 333) : les experts y sont **fusionnés**
  et `mtp.` est dans la liste `ignore` ⇒ MTP non quantifié.
- **Layout des experts FUSIONNÉ** (`experts.gate_up_proj_packed`, `down_proj_packed`,
  `*_zero_point`) — c'est **exactement** celui qu'attend notre
  `compressed_tensors_moe_wna16.py` ; le layout par expert de Tech2wild est servi par
  `compressed_tensors_moe_w4a16_flydsl.py`. Quant asymétrique avec zp int8, 4 bits g64 (105
  cibles) / 5 bits g128 (70) / 4 bits g128 (25), observateur `static_minmax`.
- 47,26 Go, 11 shards, révision `dce1f6dfdeb8b257c01a8837997ad5f3343e9537`, 1 276 dl, 12 likes.
- **Compatible a priori, pas acquis** : seul un boot tranche.

**Le fait qui change la donne** : le cache HF de cette machine contient **déjà**
`models--cyankiwi--Qwen3.6-35B-A3B-AWQ-4bit` (**47 Go**) — le quant cyankiwi **qui a servi en
prod ici**. La demande user n'est donc pas une hypothèse : l'éditeur a déjà fait ses preuves
ici, sur le checkpoint précédent. Le nouveau est le même éditeur, la même famille de format
(`compressed-tensors` pack-quantized), appliqué à Qwen4.

**Place disque — CORRIGÉ PAR LA MESURE (12/12 16:1xZ).** Première lecture, fausse : « le cache HF
est dans le VHDX Ubuntu sur C: (`…\wsl\{35b80e90-…}\ext4.vhdx`), C: à 10,9 % sous la réserve de
12 %, donc les 47,26 Go ne doivent pas y atterrir ». Elle supposait que le VHDX grossirait.
**Mesuré** : ce VHDX n'est **pas sparse** (attributs `Archive` seul, `fsutil sparse queryflag`
négatif) et il est **entièrement alloué** — 1 002,1 Go logiques = **1 002,1 Go sur disque**
(`GetCompressedFileSizeW`). Son ext4 a **246 Go libres à l'intérieur** ⇒ y écrire 47,26 Go ne
consomme **aucun octet de plus sur C:** (404 Go libres avant comme après la décision). La route
est donc **le cache HF lui-même** ; D: (139 Go libres) et F: ne sont pas sollicités.
Écartées : **F:** (731 Go libres, mais `ln -s` → `Operation not permitted` dans un conteneur sur
un bind Windows, mesuré — or le cache HF lie ses snapshots à ses blobs par lien symbolique ;
c'est en outre un volume partagé avec d'autres lanes) ; **D:** (même mécanisme de bind, SUPPOSÉ,
non mesuré). Résidu assumé : `F:\hf_probe_test` (un fichier de 6 octets, un dossier vide), créé
par la sonde et laissé en place — la garde refuse toute suppression à la racine d'un volume.

## 2026-12-12 16:14Z → — INCIDENT : le téléchargement cyankiwi a écrit 35,2 Gio dans la RAM de la VM (fenêtre 5 annulée)

**Cause première, mesurée.** Le script de téléchargement (`dl_cyankiwi.sh`, 16:14Z) montait le
cache HF sous la forme `-v //wsl.localhost/Ubuntu/home/user/vllm/.cache/huggingface/hub:…`
(barres obliques). Docker Desktop ne lie **pas** le chemin d'Ubuntu : c'est un chemin de sa
**propre distribution**, dont la racine est un overlay (`lowerdir=/tmp/docker-desktop-root-ro`,
**`upperdir=/run/rootfs.upper`**), et **`/run` y est un tmpfs en RAM** (65,9 Go). Trois
conséquences, toutes mesurées :

- **Les octets vont en RAM, pas sur disque** : `df -k /run` (docker-desktop) = **36 927 928 Ko
  utilisés** à 17:19Z, tout entier sous `/run/rootfs.upper/wsl.localhost/Ubuntu/home/user/vllm/
  .cache/huggingface/hub/…`. `C:` ne bouge pas — je l'avais observé à 16:1xZ et je l'avais
  attribué à tort au VHDX « non sparse ».
- **Ils survivent à la suppression du conteneur** : `docker diff` ne montre rien (la couche vit
  hors du graphdriver) ; `df /run` est resté à la même valeur après `docker rm` (17:50Z) **et**
  après la suppression de tous les fichiers (18:12Z, 18:43Z).
- **Seule la forme antislash lie vraiment Ubuntu** : `'\\wsl.localhost\Ubuntu\…'` (celle du
  `.env` et de compose) ⇒ `/dev/sde … ext4` dans `/proc/mounts`.

**Conséquences sur la VM** (un seul noyau pour toutes les distributions ; heures UTC).

| Heure | Fait mesuré |
|---|---|
| ~16:55Z | swap de la VM plein (32 768 Mio), `MemAvailable` sous 10 % |
| 16:56:33Z → | **earlyoom** (service systemd d'**Ubuntu** : `-m 10,5 -s 50,25 -r 3600 --prefer ^lean$ --avoid ^(...\|Runner.Listener\|Runner.Worker\|...)$`) envoie des SIGTERM toutes les 10 s |
| 16:56Z → 18:59Z | **993 SIGTERM à 437 processus, 0 SIGKILL** : uid 1001 (jobs CI `coursia-linux-runner`) **299** (`MainThread` 111, `python` 66, `gh` 47, `git` 44, `du` 22…) ; `bash` root 403 (un shell de login interactif, qui ignore SIGTERM) ; `docker` 268 ; `wsl-pro-service` 4 ; `dbus-daemon`, `rsyslogd`, `unattended-upgrades` 1 chacun |
| 17:20:06Z → 17:23:45Z | passage de **mon** élagueur `fstier-prune` tué (status 143) ; idem 17:50:09Z → 17:50:40Z |
| **17:23:24Z** | earlyoom tue **`docker-desktop-user-distro`** (pid 1775, uid 0) : l'agent qui sert les liaisons `\\wsl.localhost\Ubuntu` |
| 17:23Z → | **plus aucun montage `\\wsl.localhost\Ubuntu\…` ne se crée** : `Post "http://ipc/add-mount": dial unix /run/guest-services/distro-services/ubuntu.sock: connect: connection refused` (mesuré 18:07Z) ⇒ **la prod tourne mais ne peut plus être recréée** (même effet que §5septies de la spec) |
| 18:12Z, 18:43Z | suppression des fichiers de la couche RAM (5 shards `.incomplete` = 18 935 634 672 o, puis 62 fichiers + 22 liens = 16,28 Gio), **après** contrôle SHA-256 de 4 blobs complets |
| 18:19:06Z | `echo 1 > drop_caches` (levier convenu avec Maintenance) : cache 78,5 → 68,3 Gio, aucun effet sur `/run` |
| 18:23:39Z | relance manuelle de l'agent : la commande nue n'imprime que son aide, aucun listener |
| 19:42Z | swap **0,01 % libre** (3 Mio sur 32 768), `MemAvailable` 13,4 Gio (10,4 %) ⇒ earlyoom ne tire plus que par à-coups (2 SIGTERM en 10 min, contre 143 à 18:56Z) |

**Ce qui est préservé.** 4 blobs complets du checkpoint
`cyankiwi/Qwen4-35B-A3B-QAT-HAWQ@dce1f6df…` (17 350 596 482 o = 16,16 Gio sur 47,26 Go),
SHA-256 vérifiés entre 18:36Z et 18:40Z :

| blob (nom de fichier = etag) | octets | sha256 | où |
|---|---|---|---|
| `08d469d3…` | 4 960 116 322 | `9c7b7024…` | cache HF réel (`…/huggingface/hub/hub/blobs/08/`) |
| `30e66e49…` | 2 610 433 368 | `cd842e36…` | cache HF réel (`…/hub/blobs/30/`) |
| `8eff0e07…` | 4 960 116 176 | `7cab8c23…` | `D:\vllm\.tmp\qwen4_w5\ram_salvage\blobs\8e\` |
| `91e93fac…` | 4 819 930 616 | `c9d400cd…` | `D:\vllm\.tmp\qwen4_w5\ram_salvage\blobs\91\` |

plus `ram_salvage\meta.tgz` (61 entrées : `.locks`, `CACHEDIR.TAG`, petits fichiers du dépôt,
liens des snapshots, refs). Le cache réel porte encore un `blobs/8e/8eff0e…` **partiel**
(1 288 568 832 o) que la copie de D: doit écraser.

**Ce qui n'est pas résolu à l'heure de cette note.** Les pages des fichiers supprimés restent
retenues : `df /run` inchangé, `Shmem` 60,2 Go (le tier prod en fait 34,4 ; le reste est la
couche orpheline, en partie repoussée en swap), `dentry-state` = 1 361 611 entrées dont
790 813 inutilisées. Porteur non identifié (hypothèse non vérifiée : dentries obsolètes
d'overlayfs). Un fichier témoin de 256 Mio, créé puis supprimé dans le même tmpfs, se libère
normalement. Deux remèdes proposés, **aucun exécuté** : un `echo 2 > /proc/sys/vm/drop_caches`
(accord de Maintenance requis — celui du 11/12 porte `echo 1` seul) ; un **redémarrage de
Docker Desktop** (GO user requis, Q95 au registre : vide `/run`, relance l'agent, redémarre
~55 conteneurs, `:5002` coupé ~5-7 min — effet SUPPOSÉ d'après le précédent du 11/12).

**Fenêtre 5 : ANNULÉE** (créneau annoncé 18:50Z → 19:35Z, rien tiré, aucune coupure de
`:5002`). Elle reprend quand l'incident est clos : remettre les 2 blobs de `ram_salvage` dans
le cache réel, relancer le téléchargement (~29 Go restants, ≈8,4 Mo/s mesurés), `cksum`,
`W5_DRY=1`, annoncer.

**Règles retenues.**

1. Une source de montage vers une distribution WSL s'écrit **avec antislashs**, et le script
   **contrôle `/proc/mounts` avant la première écriture** (`grep ' /root/.cache/huggingface '
   /proc/mounts` doit rendre `/dev/sde … ext4`).
2. Avant tout téléchargement en conteneur sur ce poste : `df -k /run` dans docker-desktop doit
   être proche de zéro. `//wsl.localhost/…` et tout chemin sous `/run` sont de la RAM.
3. Deux moteurs Docker cohabitent sur ai-01 : Docker Desktop (`docker` depuis Windows) et le
   **docker-ce natif d'Ubuntu** (`/var/run/docker-ce.sock`, 21 conteneurs, dont les runners CI
   `myia-ai-01-wsl-waiterb-*`). `earlyoom` et `journalctl` sont côté **Ubuntu**, pas
   docker-desktop.

### Suivi du 12/12 20:39Z → 20:52Z — qui retient les pages ?

Le tmpfs de docker-desktop affiche **toujours 36 927 928 Ko occupés** (`df -k /run` à 20:39Z et
20:47Z) alors que **le dossier ne contient plus rien** : `du -xk /run` = **596 Ko** (aucun
fichier). Trois balayages, tous en lecture seule, **n'ont trouvé aucun porteur visible** :
(1) `du` sur `/run` → 596 Ko ; (2) tous les descripteurs ouverts de docker-desktop et d'Ubuntu →
les seuls `(deleted)` sont la mémoire partagée de PostgreSQL (1 108 Mio par processus), les
sémaphores d'apache2 et les `memfd:` des workers vLLM, **aucun sur `/run`** ; (3) tous les mappings
(`/proc/*/maps`) → rien sous `/run`, rien sous `wsl.localhost`. ⇒ le porteur n'est **ni un
processus visible ni un mapping** : reste une référence hors de mes espaces de noms ou côté
noyau. **Non résolu.** Le redémarrage de Docker Desktop reste le seul remède qui libère (il
détruit le tmpfs avec la distribution).

**État `earlyoom` à 20:52Z** (journal d'Ubuntu, depuis 16:50Z) : **1 058 SIGTERM, 0 SIGKILL**,
574 « kill failed » ; **342** sur des processus uid 1001 (runners CI CoursIA) ; par heure locale :
17h→12, 18h→373, 19h→614, 20h→41, 21h→18 (jusqu'à 20:45Z) ; dernier SIGTERM **20:45:06Z** sur un
`python` uid 1001 (VmRSS 1 125 Mio). Mémoire à 20:44Z : `MemAvailable` 13 583 188 kB (10,3 %),
`SwapFree` 284 kB (0 %), `Shmem` 59 155 200 kB, service `earlyoom` actif. Les tirs restent **calés
sur les pics des jobs CI**.

**Ce que les lanes voisines ont ajouté (RAPPORTÉ, non mesuré par moi).**

- *qdrant* (19:50Z) : l'agent des montages a été **relancé à la main à 19:01:46Z** (annoncé
  avant) ⇒ les *shims* de retour sont là ; la **création** d'un bind reste refusée
  (`invalid cross distro token`) et le **redémarrage** d'un conteneur existant n'est pas testé ⇒
  ma proscription de `compose up/down` tient ; ne pas tenter un `stop`/`start` de la prod sans GO.
  Un redémarrage de Docker Desktop est compatible avec le filet de qdrant.
- *postgres* (20:15Z) : le store des 9 sièges **sera coupé pendant le geste** (2 min 21 s lors de
  la MAJ Docker du 11/12) et **revient seul** (`restart: unless-stopped`) ; **à éviter :
  01:33Z ± 10 min** (dump quotidien) ; **l'heure du geste doit être écrite sur `global`** (leur
  relevé de la fenêtre de coupure) ; sonde en lecture seule
  `myia_postgres/scripts/monitoring/pg_handshake_probe.ps1` ; `PG FAIL` alors que le conteneur est
  levé = règle du port perdue, réparation `docker restart postgres_production` par leur lane.
- *Maintenance* : ma demande d'un `echo 2 > /proc/sys/vm/drop_caches` (19:21Z) est **sans
  réponse** à 20:52Z (réponse attendue à son tick 12 h) ; l'accord du 11/12 ne couvre que `echo 1`.

**Contrôle d'absence de récidive** : sur les **64 conteneurs** du moteur Docker Desktop, **aucun**
ne porte une source de montage `/wsl.localhost` (mesuré 20:52Z) ⇒ l'erreur de forme n'est pas
reproduite ailleurs.

### Quatre quants cyankiwi — faisabilité mesurée (12/12 21:00Z → 21:16Z)

Demande user du 12/12 15:06Z : « regarder pour toi ou les autres machines l'opportunité d'utiliser »
`cyankiwi/Qwen4-35B-A3B-QAT-HAWQ`, `cyankiwi/Nanbeige4.3-3B-QAT-HAWQ`,
`cyankiwi/MiniCPM5-15B-A2.5B-QAT-HAWQ`, `cyankiwi/SenseNova-Loop-9B-QAT-HAWQ`.
Méthode : métadonnées HF (API REST), en-têtes `safetensors` lus **en Range** (aucun download),
`registry.py` + `compressed_tensors` **dans les images locales**, et des **probes GPU de 1 s** sur
l'image d'évaluation épinglée. Aucun poids téléchargé, aucun moteur lancé.

**Le fait général, réutilisable — la famille « QAT-HAWQ » est un `compressed-tensors`
`pack-quantized` à groupes asymétriques (zero-point) de largeurs mixtes.** Ce qui est mesuré :
- la **couche config** du fork accepte ces largeurs (`WNA16_SUPPORTED_TYPES_MAP` et
  `WNA16_ZP_SUPPORTED_TYPES_MAP` couvrent 2→8 bits ; `vllm/scalar_type.py` définit `uint5..uint7`) ;
- la **bibliothèque** `compressed_tensors` de l'image d'éval (**0.20.1**) **valide** la config
  HAWQ telle quelle (version déclarée `0.17.2.dev50+gab2084cf` — non bloquante) ;
- **Marlin ne couvre que 4 et 8 bits** : sur GPU 0 (SM 8.9), `check_marlin_supported` donne
  `uint4` g64 = **True**, `uint4` g128 = **True**, `uint4b8` g32 = **True** (contrôle Tech2wild),
  **`uint5` g128 = False** ; côté source, `marlin_utils.py:87-113` ne connaît que
  `uint4`/`uint4b8`, et le repack CUDA exige `num_bits == 4 || num_bits == 8`
  (`csrc/quantization/marlin/awq_marlin_repack.cu:209`) ;
- **les largeurs 2/3/5/6/7 bits tombent sur Humming**, et c'est *voulu* : le commentaire
  `inc_wna16_scheme.py:20-24` du fork l'écrit noir sur blanc — « On CUDA the Marlin/GPTQ/AWQ
  kernels only cover 4/8-bit. The remaining widths (2/3/5/6/7) have no dedicated CUDA kernel, so
  they are dispatched to the humming kernel instead. This mirrors compressed-tensors WNA16, whose
  5/6/7-bit biased scalar types also fall back to humming at kernel selection. »
  **Mesuré** : `choose_mp_linear_kernel` (image d'éval, GPU 0) renvoie
  `MarlinLinearKernel` en 4 bits et **`HummingLinearKernel` en 5, 6, 7 et 8 bits asymétriques
  g128** ; côté MoE, `_is_supported_wna16_weight_key` (`fused_humming_moe.py:99-121`) accepte tout
  scalaire entier non signé de 2 à 8 bits ⇒ **le groupe 5 bits n'est pas un bloqueur de
  compatibilité**, c'est un **changement de kernel** (Humming au lieu de Marlin), donc un
  **risque de performance**, pas une impossibilité. *Correction par rapport à une première
  rédaction de cette note, qui concluait à tort « pas de kernel ».*
  ⚠️ Reste **non mesuré** : le débit réel de Humming sur SM89 en 5 bits (le kernel Humming est
  attendu sur SM90+ ; `prioritize_humming` ne le met devant Marlin que sur cc 90, mais
  `HummingLinearKernel.get_min_capability()` = 75, donc il reste *éligible* ici).

| dépôt | arch / `model_type` | quant (déclaré) | taille | support dans les images locales | verdict |
|---|---|---|---|---|---|
| `Qwen4-35B-A3B-QAT-HAWQ` (`dce1f6df`) | `Qwen4MoeForConditionalGeneration` / `qwen4_moe` | 3 groupes : **4 bits asym g64** (105 cibles), **5 bits asym g128** (70 cibles), **4 bits asym g128** (25 cibles), observateur `static_minmax` ; ignore `visual`/`mtp`/`.ple.` | 43,99 Go (11 shards) | **OK seulement dans `vllm/vllm-openai@sha256:63a160daa7b2…`** (l'image qui a passé 6/6 sur Tech2wild) ; **MANQUE** dans l'image prod `vllm-openai-v0340-fsadmit:v1` et dans la nightly | **candidat conditionnel** : 100 % des cibles quantifiées sont des experts MoE ; le groupe 5 bits (70 cibles = 35 % des experts) bascule sur **Humming** ⇒ à mesurer avant d'engager un download de 44 Go |
| `Nanbeige4.3-3B-QAT-HAWQ` (`e1ccd49d`) | `NanbeigeForCausalLM` / `nanbeige`, `custom_code`, 22 couches, ctx 512 K | 7 groupes 4→7 bits, observateur `memoryless_mse` | 3,93 Go | **backend Transformers seul** (`registry.py` : `"NanbeigeForCausalLM": ("transformers", "TransformersForCausalLM")`) — donc **pas de chemin kernel compressed-tensors** | **dépriorisé** : 3B = baisse de gamme sur ai-01 ; utile seulement pour un siège qui veut un petit modèle pas cher |
| `MiniCPM5-15B-A2.5B-QAT-HAWQ` (`11439297`) | `MiniCPM5MoEForCausalLM` / `minicpm5_moe`, 160 experts (16 actifs), 28 couches, ctx 512 K | 8 groupes 4→8 bits, observateur `memoryless_mse` ; cibles mêlant **attention, shared_expert (dense) et experts MoE** | 9,64 Go | **natif `vllm.models.minicpm5_moe`** mais **seulement dans la nightly** `vllm-openai-nightly-3d7020db-fsadmit:v1` (MANQUE dans l'image épinglée et dans l'image prod) | **candidat fenêtre**, le moins cher des quatre : 9,64 Go, pas de table PLE, pas de vision, 2,5 B actifs — **mais** même réserve de kernel (groupes 5/6/7 bits ⇒ Humming), et image nightly **non validée** sur ce poste |
| `SenseNova-Loop-9B-QAT-HAWQ` (`88a25de3`) | `SenseNovaLoopForConditionalGeneration` / `sensenova_loop`, `custom_code`, `mhc`, `loop_settings`, `patch_conv3d`, + `mtp.safetensors` (486 Mo) | 5 groupes 4→6 bits, observateur `static_minmax` | 9,60 Go | **MANQUE partout** : ni dans les images locales, ni dans le registre du fork | **écarté** : il faudrait écrire l'implémentation du modèle, et il dépend de MTP — famille spec-dec **CLOSE 0/5** sur ce poste |

**Le point qui lie les quatre au checkpoint Qwen4.** Les tenseurs **non quantifiés** (donc BF16/FP8
en clair) pèsent, mesurés par en-tête de shard :
- **table PLE / n-gram : 19,07 Go en FP8 (`F8_E4M3`)** — **exactement** le volume de la table
  `model-fp8-ple-*` de Tech2wild (11 fichiers, 19,07 GiB mesurés), mais ici **inline** dans les
  11 shards au lieu de fichiers séparés ;
- MTP BF16 1,60 Go · vision BF16 0,83 Go · `embed_tokens`/`lm_head` BF16 1,89 Go ·
  reste du modèle quantifié 20,55 Go (dont 16,50 Go d'I32 packé) · BF16 hors experts 4,04 Go.
⇒ le checkpoint HAWQ a la **même classe de coût hôte** que le checkpoint déjà évalué : il
faudrait la même table PLE épinglée en RAM hôte (≈ 32 GiB, `VLLM_WSL2_ENABLE_PIN_MEMORY=1`,
`disk_offload=false` — classe T3), donc **le même obstacle RAM que l'incident du 12/12**. Le
modèle « utile » ne fait que ~28 Go ; le reste est la table PLE.

### Catalogue Qwen4-35B-A3B : sélection du meilleur quant (12/12 21:20Z → 22:0xZ)

Question user du 12/12 (« il y a du choix, tu dois pouvoir sélectionner le meilleur quant ») :
tri du catalogue `base_model:quantized:Qwen/Qwen4-35B-A3B` (200 repos, API REST) puis
**contrôle de compatibilité vLLM de chaque finaliste** (config + image + kernel).

**Le tri par `downloads` est trompeur** : les 200 résultats sont majoritairement des **GGUF**
(unsloth 26 M downloads, `ggml-org` 1,5 M, `lmstudio-community` 1,3 M …), qui ne sont pas
servables par vLLM. Les finalistes **non-GGUF** compatibles vLLM (`quant_method` connu) :

| dépôt | `quant_method` | format / groupes | PLE (mesuré) | taille | chemin kernel |
|---|---|---|---|---|---|
| `Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE` | `compressed-tensors` | pack-quantized, 4 bits sym g32 | **19,07 Go FP8** (fichiers `model-fp8-ple-*` séparés) | 42,58 Go | Marlin 4 bits — **déjà évalué 6/6 le 12/12** (614 tok/s à N=16) |
| **`ultimaterex/Qwen4-35B-A3B-W4A16-AutoRound`** | `compressed-tensors` | pack-quantized, **4 bits sym g128** (« Linear ») + 4 bits sym g32 (experts MTP) | **19,07 Go FP8** | 39,40 Go | Marlin 4 bits (`uint4b8` g128 = **True** mesuré) — **naming de tenseurs identique à Tech2wild** (`weight_packed`/`weight_scale`/`weight_shape` par expert) |
| **`ultimaterex/Swift-Qwen4-35B-A3B-W4A16-AutoRound`** | `compressed-tensors` | idem | **19,07 Go FP8** (11 fichiers `model-fp8-ple-*` + `model-mtp.safetensors` 0,52 Go) | 39,40 Go | Marlin 4 bits ; **base = `ukisai/Swift-Qwen4-35B-A3B`** ⇒ c'est un **Swift** quantisé, aligné sur notre prod (Swift-1.5-Qwen3.8-27B) |
| `chwar102145/Qwen4-35B-A3B-W4A16-G128-AutoRound-FP8PLE` | `auto-round` ⇒ **remappé `inc`** | `auto_round:auto_gptq`, 4 bits g128 sym | **19,07 Go FP8** | 42,37 Go | INC → Marlin 4 bits ; **Attention** : ce dépôt stocke les experts **par expert** (`experts.0.gate_proj.qweight`) alors que le chemin Marlin attend du **fusionné** (`w13_qweight`/`w2_qweight`) ⇒ à vérifier |
| `primitive-ai/Qwen4-35B-A3B-NVFP4-PLE-NVFP4` | `compressed-tensors` | `nvfp4-pack-quantized`, 4 bits g16 | **11,52 Go NVFP4** (table PLE divisée par deux) | 35,31 Go | NVFP4 sur SM89 **supposé**, jamais mesuré bout en bout ici |
| `RadixArk/Qwen4-35B-A3B-NVFP4` | `modelopt` | 4 bits g16 + 8 bits | — | 43,66 Go | NVFP4/ModelOpt |
| `intel-ai/Qwen4-35B-A3B-MXFP4-AutoRound` | `compressed-tensors` | `mixed-precision`, 8 bits g32 + 4 bits g32 | — | 43,31 Go | MXFP4 (non supporté sur Ada) |
| `Qwen/Qwen4-35B-A3B-FP8` | `fp8` | FP8 pur | BF16 ? | 56,03 Go | FP8 — trop gros pour 2×4090 avec PLE |
| `amd/Qwen4-35B-A3B-Quark-MXFP4` | `quark` | MXFP4 | — | 61,79 Go | MXFP4 |

**Les deux pistes du user, tranchées.**

1. `derikn/Swift-Qwen4-35B-A3B-int4-AutoRound-experts` — **pas plus adapté, et un point dur** :
   - `quant_method: "auto-round"` n'est **pas** un `quant_method` connu de vLLM (`get_quantization_config`
     lève « Invalid quantization method ») — mais le loader **INC** le remappe explicitement
     (`INCConfig.override_quantization_method` : « Override the `auto-round` method to `inc` »),
     et `INCConfig.from_config` **accepte** sa config ⇒ **le format se charge** ;
   - experts en **int4 g128 symétrique** `auto_round:auto_gptq`, **par expert** ;
   - **mais la table PLE y est en BF16 = 38,19 Go** (mesuré) au lieu de FP8 ⇒ c'est exactement le
     « mur RAM hôte » déjà documenté dans ces notes (« tout checkpoint qui garde la table PLE en
     bf16 (41 GB) — mur RAM hôte sur cette machine ») ;
   - et **61,44 Go** à télécharger (le plus gros des finalistes) ;
   ⇒ **écarté** : le FP8PLE de la même famille (`chwar102145`, `TSUKINOKAN-STUDIO`) garde la PLE en
   FP8 (19,07 Go mesurés) pour 40-42 Go.
2. La famille **AutoRound + FP8PLE** est la bonne famille, mais **attention au format des experts** :
   `derikn` et `chwar102145` stockent `experts.<i>.gate_proj.qweight` (par expert), alors que le
   chemin Marlin du fork enregistre des paramètres **fusionnés** `w13_qweight`/`w2_qweight`
   (`moe_wna16.py:309-332`) et ne sait mapper que les noms **fussés** (`gate_up_proj`/`w13`) ;
   `ultimaterex/*` stocke en revanche `experts.<i>.<proj>.weight_packed` (compressed-tensors), le
   **même format que Tech2wild**, dont le chargement 6/6 est déjà prouvé.

### Vérification du candidat n° 1 contre le moteur (12/12 21:50Z → 22:02Z)

Mesures faite **sans téléchargement et sans bind mount** (configs passées par variable d'env
compressée, headers de shards lus en HTTP `Range`), sur l'image d'évaluation épinglée
`vllm/vllm-openai@sha256:63a160daa7b2` (vLLM `0.1.dev26393+gf247de72b`, `compressed_tensors`
0.20.1, `transformers` 5.24.1).

**1. La config `ultimaterex` est acceptée telle quelle.** `QuantizationConfig.model_validate` puis
`CompressedTensorsConfig.from_config` passent sans erreur ; `target_scheme_map` = `Linear` +
`re:^mtp\..*\.experts\..*`, et `_add_fused_moe_to_target_scheme_map()` y ajoute `RoutedExperts`
(le chemin MoE fusionné du fork). **Le groupe `Linear` = 4 bits `int` symétriques g128** (le
groupe MTP = g32).

**2. g128 passe les contraintes du Marlin MoE fusionné.** `check_moe_marlin_supports_config`
(`marlin_utils.py:355-386`) exige `group_size ∈ [-1,32,64,128]` **et**
`intermediate_size_per_partition % group_size == 0` avec `allow_tile_padding=True`.
Qwen4-35B-A3B : `hidden_size = 2048` (2048 % 128 = 0 ✓), `moe_intermediate_size = 512` ⇒ **256
par partition en TP=2, et 256 % 128 = 0 ✓**. ⇒ g128 est **accepté**, pas seulement g32.
`check_marlin_supported` renvoie True pour `uint4` g128 sur SM89 (mesuré sur GPU 0).

**3. Correction d'une affirmation de la section précédente.** J'avais écrit que « le groupe
`Linear` couvre d'autres tenseurs que les seuls experts » comme un **risque** ; la mesure montre
que c'est un **atout**, à condition de le comprendre : `ultimaterex` quantifie en g128 **toute**
la famille `Linear` — y compris `linear_attn.in_proj_qkv` (mesuré : `weight_packed` I32
[8192, 256] + `weight_scale` F16 [8192, 16], 16 = 2048/128 ✓) — là où **Tech2wild laisse
`linear_attn` en BF16** (son `ignore` ne contient que 9 entrées, dont `re:.*linear_attn.*`).
Corollaire : `ultimaterex` est **plus petit** (39,40 Go contre 42,58 Go) **et** son attention est
quantifiée. Contrepartie : `ultimaterex` ignore **646** modules (vision, `shared_expert`,
hyper-connections, MTP non-experts) — donc `shared_expert` y reste **BF16**, alors que Tech2wild
le quantifiait en g32.

**4. Le format des experts est bien celui que le fork sait charger.** Recensement des 96 109
tenseurs de `ultimaterex` : `experts.<i>.<proj>.weight_packed` / `.weight_scale` / `.weight_shape`
— **exactement le naming de Tech2wild**, dont le chargement 6/6 est déjà prouvé. (Le format
« par expert avec `qweight` » de `derikn`/`chwar102145` reste, lui, non vérifié.) ⇒ **le point
(c) « format des experts » est tranché pour le rang 1** : il ne l'est pas pour les dépôts
`auto-round`/`GPTQ`, qui restent donc au rang 3.

**5. Ce qui change pour l'hôte : la PLE est une seule couche.** `ple_layer_ids = [2]`,
`ple_embed_dim = 2048`, `ple_embedding_dtype = float8_e4m3fn` ⇒ la table PLE est attachée à **la
couche 2 seulement**, pas aux 40. C'est cohérent avec les 11 fichiers `model-fp8-ple-*`
(19,07 Go) et c'est **la même table** que celle déjà maîtrisée en fenêtre 4 (classe T3, table
épinglée en RAM hôte ≈ 32 GiB). ⇒ **pas de mur RAM nouveau** : le rang 1 a le **même coût hôte**
que le checkpoint déjà évalué 6/6.

### Le vrai verrou de la migration : notre fork ne sait pas nommer l'arch Qwen4

Découverte de ce tour, **plus importante que le choix du quant**.

Les checkpoints Qwen4 déclarent `architectures: ["Qwen4MoeForConditionalGeneration"]` et
`model_type: "qwen4_moe"` (mesuré sur les trois finalistes). Or :

| où | `Qwen4MoeForConditionalGeneration` | adaptateur `qwen4_moe` |
|---|---|---|
| **upstream `main`** | **présent** (`registry.py:653` → `vllm.models.qwen4_exp:Qwen4ExpForConditionalGeneration`) | **présent** (`transformers_utils/config.py:448-458`) |
| **notre fork `HEAD`** | **absent** (l'alias `Qwen4ExpForConditionalGeneration` existe, pas le second) | **absent** (aucune occurrence de `qwen4_moe` dans `vllm/`) |
| image **prod** `vllm-openai-v0340-fsadmit:v1` (fork v0.34.0) | **absent** (grep = 0) | — |
| image **nightly** `vllm-openai-nightly-3d7020db-fsadmit:v1` (v0.35.0rc1.dev111) | **absent** (grep = 0) | — |
| image **d'évaluation** `63a160daa7b2` (upstream) | **présent** | **présent** |

⇒ **les fenêtres 3 et 4 ont réussi parce qu'elles ont utilisé l'image upstream**, qui sait nommer
l'arch ; **le prod, lui, est sur l'overlay fork et ne pourrait pas charger Qwen4 tel quel** — il
faudrait y porter l'alias + l'adaptateur. L'écart d'implémentation `qwen4_exp` entre le fork et
upstream est par ailleurs de **3 116 lignes** (19 fichiers `nvidia/` + `common/`), dont le
`ple_layer.py` côté fork — donc le support PLE existe déjà chez nous.

`transformers` **5.22.2** (image prod) porte bien `Qwen4ExpConfig` et `qwen4_exp`, mais **pas**
`qwen4_moe` ⇒ c'est exactement ce que l'adaptateur upstream comble (`model_type` →
`qwen4_exp`, `text_config.model_type` → `qwen4_exp_text`, `vision_config` → `qwen4_exp_vision`).

**Conséquence de migration, à traiter avant tout download de 39 Go** : deux hunks (alias de
registre + adaptateur de config), **plus** la décision de la base d'image (reprendre l'overlay
fork au-dessus d'un upstream qui porte l'arch, ou rester sur l'overlay v0.34.0). Le reste de
l'écart `qwen4_exp` (3 116 lignes) n'est pas un préalable au chargement : il touche des chemins
de performance et de spécialisation.

**Recommandation, par ordre de coût croissant.**

| rang | checkpoint | pourquoi | coût | risque restant |
|---|---|---|---|---|
| **1** | **`ultimaterex/Swift-Qwen4-35B-A3B-W4A16-AutoRound`** | Swift quantisé en **compressed-tensors 4 bits sym g128** sur **toute** la famille `Linear` (Marlin MoE **accepté** : `256 % 128 = 0` en TP=2), **PLE FP8 attachée à la seule couche 2** (même table que la fenêtre 4 ⇒ pas de mur RAM nouveau), **naming d'experts identique à Tech2wild** (chargement 6/6 déjà prouvé), **39,40 Go** (3,2 Go de moins que Tech2wild) et alignement « Swift » avec notre prod | 39,40 Go | **qualité du quant AutoRound non mesurée** (aucune porte de qualité sur ce dépôt) ; `shared_expert` reste BF16 (646 modules ignorés) |
| **2** | **`ultimaterex/Qwen4-35B-A3B-W4A16-AutoRound`** | idem sans le « Swift » | 39,40 Go | idem |
| **3** | `chwar102145/Qwen4-35B-A3B-W4A16-G128-AutoRound-FP8PLE` | PLE FP8 + int4 g128, et **sa carte modèle donne la commande de référence** (`--engram-config.cpu_offload true`, `--tool-call-parser qwen4`, `--speculative-config mtp`) | 42,37 Go | **format des experts par expert** vs paramètres fusionnés : **non vérifié** ; MTP sur notre hôte = famille close 0/5 |
| **4** | `primitive-ai/Qwen4-35B-A3B-NVFP4-PLE-NVFP4` | table PLE **divisée par deux** (11,52 Go) ⇒ la seule piste qui **dégage de la RAM hôte** | 35,31 Go | NVFP4 sur Ada **jamais mesuré** bout en bout ici |
| — | `derikn/…int4-AutoRound-experts` | PLE **BF16 38,19 Go** | 61,44 Go | **mur RAM hôte** ⇒ écarté |
| — | `cyankiwi/Qwen4-…-QAT-HAWQ` | PLE FP8, mais **groupe 5 bits** ⇒ kernel Humming au lieu de Marlin sur 35 % des experts | 43,99 Go | débit Humming 5 bits **non mesuré** ; image non prod |
| — | `Nanbeige4.3-3B`, `MiniCPM5-15B-A2.5B`, `SenseNova-Loop-9B` (cyankiwi) | voir tableau précédent | 3,93 / 9,64 / 9,60 Go | backend Transformers / nightly non validée / arch absente |

**Ce qui reste à mesurer, dans l'ordre du coût.** (a) **Porter l'arch Qwen4 au fork** (alias +
adaptateur) — 2 hunks, mais c'est le préalable à toute bascule prod ; (b) la **qualité du quant
AutoRound g128** vs Tech2wild g32 — une porte de qualité par requête suffit ; (c) le **débit
Humming 5 bits sur SM89** — un probe de kernel suffit, pas de checkpoint ; (d) le **format des
experts par expert** des dépôts `auto-round` face aux paramètres Marlin fusionnés — un test de
chargement suffit. Aucun de ces quatre ne justifie de télécharger 40 Go avant d'être tranché.

## 2026-12-12 22:39Z → 23:25Z — INCIDENT CLOS par le redémarrage de Docker Desktop ; cache cyankiwi remis en état

**Clôture (geste du user, Q95).** Le user a redémarré Docker Desktop (arrêt propre du moteur à
22:39:06Z, `aborting in-flight requests count=3`). Mesuré avant/après : `/run` de docker-desktop
**36 927 928 Ko → 596 Ko** ; swap de la VM 31/32 Go → 14/32 Go, disponible 29 Go ; `earlyoom`
**muet depuis 22:39:00Z** ; liaisons `\\wsl.localhost\Ubuntu` rétablies (`/dev/sde /probe ext4`) ;
PostgreSQL revenu seul (`pg_handshake_probe.ps1` rc=0). Prod : `StartedAt` 22:39:56Z, KV
793 516 tokens à 22:42:37Z, `fs admission` actif à 22:43:33Z, `Application startup complete`
≈ 22:43:35Z ⇒ coupure **≈ 4 min 30 s**, **1** requête en 500 (à l'arrêt, 22:39:07Z), puis
uniquement 200/401/404. `RestartCount=0`.

**Le porteur n'a jamais été identifié.** Dernier relevé avant le geste (22:38Z) : `df -i /run` =
182 inodes vivants, 5 fichiers réguliers visibles, **aucun descripteur ni mapping** sur `/run`,
`du -xk /run` = 596 Ko pour 36 927 928 Ko comptés. Le redémarrage a **réparé** sans expliquer ; ne pas
écrire « cause trouvée ».

**Cache cyankiwi — ce qui a été remis en état (et l'erreur de mon script de sauvetage).**
`restore_salvage.sh` avait jugé un blob sain « corrompu » sur le critère *sha256(fichier) = nom du
blob*, **faux** : le nom d'un blob du magasin partagé est le **hachage du hub (Xet)**, pas le sha256.
Vérité mesurée : le blob `8eff0e07…` (4 960 116 176 o) a pour sha256 `7cab8c23…` = **fragment
`model-00008-of-00011.safetensors`** de l'arbre HF à `dce1f6dfdeb8…` (`lfs.oid` + `lfs.size`
identiques) ; le blob `91e93fac…` (4 819 930 616 o) a pour sha256 `c9d400cd…` = **fragment
`model-00005-of-00011`**. Les deux sont complets et exacts. Deux faits de plus :

- le magasin partagé contenait déjà un blob `8e/8eff…` **tronqué** (1 288 568 832 o, écrit à
  18:19Z pendant l'incident) — il a été remplacé par la copie complète, après `cmp` ;
- l'agencement réel du cache est `hub/blobs/<2 hex>/<hash du hub>` (+ `.refs`, `.lock`), et les
  dépôts pointent par `models--X/blobs/<sha256> -> ../../blobs/<2 hex>/<hash du hub>` ; `refs/main`
  posé à `dce1f6df…`. Contrôle (23:15Z) : 14 entrées du snapshot résolvent, dont les fragments 5
  et 8 (4 819 930 616 o et 4 960 116 176 o) ; 3 sont **absentes** (fragments 6 et 7, index
  `model.safetensors.index.json`) — c'est ce que le téléchargement rapporte.

Restant à télécharger : **37,46 Go** sur 47,24 (9,78 Go déjà en cache).

**Téléchargement relancé vers le disque (23:19:11Z).** `D:\vllm\.tmp\qwen4_w5\dl_cyankiwi2.sh` :
préflight `:ro` puis conteneur détaché `qwen4-w5-dl`, `--memory 6g`, `hf download … --max-workers 3` ;
`dl_guard.sh` s'exécute **dans** le conteneur et sort en `exit 3` si `/proc/mounts` ne rend pas
`/dev/sd* ext4` pour `/root/.cache/huggingface`. Mesuré : préflight puis lancement →
`/dev/sde /root/.cache/huggingface ext4 rw`, 222,7 Gio libres. **Mesuré à 23:28:50Z : 215,4 Gio
libres** ⇒ 7,3 Gio écrits en 9 min 39 s ≈ **13 Mo/s** ; et `/run` de docker-desktop est resté à
**596 Ko** (0 %) pendant l'écriture — la garde et la forme du montage tiennent. Reste ≈ 30 Go à ce
débit ⇒ fin ≈ 00:0xZ (estimation, non mesurée).

**Reste, dans l'ordre.** (1) laisser finir le téléchargement ; contrôle `cksum.py` des 12 fichiers
LFS contre `lfs.oid` ; (2) `W5_DRY=1 bash window5.sh` puis `register_window5.ps1` ; **annonce
`global` avant** la fenêtre, marge commit ≥ 60 Gio, éviter 01:33Z ± 10 min ; (3) retirer
`ram_salvage` (9,2 Go sur D:) **seulement après** le contrôle (1) ; (4) les deux hunks d'arch du fork
(alias `Qwen4MoeForConditionalGeneration` + adaptateur `qwen4_moe`) restent le préalable de toute
bascule prod, quel que soit le quant retenu.

## 2026-12-13 00:17Z → 02:00Z — FENÊTRE 5 (cyankiwi QAT-HAWQ) REÇUE ; synchro amont du fork (PR #814)

**Préparation.** Téléchargement fini à 00:17Z (58 min ; 12/12 fichiers, 47 237 196 076 o) ;
`cksum.py` → `CHECKPOINT COMPLETE` (11 shards nommés, 32 347 tenseurs, 0 manquant) ; essai à blanc
`W5_DRY=1` rc=0 à 00:28Z. Annonce `global` 01:37Z (début + durée) ; tâches enregistrées 01:45:40Z
(départ 01:46:00Z, fin dure 02:31Z, filet 02:36Z) ; départ décalé de 01:22Z à 01:46Z pour éviter le
vidage PostgreSQL de 01:33Z ± 10 min.

**Fenêtre (mesuré, `window.log`).** Prod arrêtée 01:46:14Z → relancée ; **coupure 12 min 12 s**
(01:46:14Z → 01:58:26Z, health 200 en ≤ 10 s). Boot du quant : 260 s, **262 144 servi du premier
coup** (pas de repli 131 072), **KV 1 356 310 jetons** (concurrence max 5,17× à 262 144), commit hôte
jamais sous 115,7 Gio de marge (min. à 01:51Z ; 162,3 après l'arrêt de l'éval). `eval down` 01:54:25Z.

| Porte / banc (moteur au repos) | cyankiwi QAT-HAWQ | Swift 1.5-27B (même fenêtre, après restauration) |
|---|---|---|
| Portes `gates.py` | **6/6 PASS** (`391`, nombres premiers, appel d'outil, cache de préfixe 2 176/2 190) | 6/6 PASS |
| Porte débit (256 jetons) | **95,7 tok/s** | 57,8 tok/s |
| N=1 (2 passes) | 93,3 / 90,0 | 57,1 / 53,4 |
| N=4 | 296,1 / 294,0 | 185,0 / 184,1 |
| N=8 | 494,2 / 524,1 | 315,2 / 326,0 |
| **N=16** (agrégé) | **814,7 / 872,0** | 530,3 / 559,3 |
| Flux N=16 (moyenne par flux) | 51,0 / 54,6 | 33,2 / 35,0 |
| TTFT N=16 | 0,59 / 0,26 s | 0,70 / 0,44 s |

Ratio à N=16 : 814,7/530,3 = **1,54** et 872,0/559,3 = **1,56** (+54 à +56 %) ; en requête unique
93,3/57,1 = 1,63. Les 16 flux ont abouti à chaque passe (0 erreur). **Contexte** : aiguille à
**203 253** jetons (TTFT 47,2 s, prefill 4 305 tok/s) et à **260 501** jetons (TTFT 61,2 s, 4 257 tok/s),
toutes deux retrouvées au 1er essai, `cached_tokens` 0.

**Lecture, avec ses limites.** (1) Le doute noté au tri (« groupe 5 bits ⇒ kernel Humming, débit non
mesuré ») est **levé côté débit** : le quant est plus rapide que Swift et que ce que la fenêtre 4 a
mesuré pour Tech2wild, mais **les deux quants Qwen4 n'ont pas été comparés dans les mêmes conditions**
(fenêtre 4 sous charge externe) — ne pas poser un classement entre eux. (2) **Qualité non mesurée** :
2 questions de contrôle, 1 appel d'outil, 2 aiguilles ; aucun banc de raisonnement ni de code.
(3) Non mesuré : charge réelle de la flotte, coût hôte en régime permanent avec tier fs, NVFP4, vision.
(4) Le Swift de comparaison tournait juste après sa recréation (cache froid, moteur au repos).

**Restauration.** Portes Swift 6/6, KV 793 516, `fs admission` actif, 3 conteneurs, commit hôte 256,9 /
383,5 Gio, `/dev/shm` 32/63 Go ; `WINDOW 5 END` 02:00:08Z. Le filet de 02:36Z est idempotent (prod déjà
saine ⇒ rien à faire).

**Liste des quants de la base `ukisai/Swift-Qwen4-35B-A3B` (13/12, API Hub `filter=base_model:quantized:…`,
56 modèles, 0 intrus ; le paramètre `other=` est **ignoré en silence** — 96 sur 100 ids hors sujet).**
GGUF / MLX / EXL3 : hors vLLM. Chargeables par vLLM : `ultimaterex/…-W4A16-AutoRound` (compressed-tensors,
4 bits sym g128 sur `Linear`, 42,31 Go = 39,40 Gio) et sa variante *Uncensored* ; `AdrienBrault/…-NVFP4A16-4o6`
(46,87 Go) ; `TheUnderscore/…-NVFP4` (modelopt, 46,88 Go) ; `ukisai/…-FP8` (60,17 Go) ; `mph/…-MXFP8` (61,69 Go) ;
`derikn/…-int4-AutoRound-experts` (65,97 Go) et `derikn/…-B-Line-int4` (auto-round g128, 44,52 Go, PLE non lue).
Meilleur candidat pour nos cartes : **`ultimaterex/…-W4A16-AutoRound`** — **non chargé, donc supposé**.

**Synchro amont du fork — PR jsboige/vllm#814.** Compare API : `diverged`, fork +1 911 / amont **+726**,
base `302831b2da` (2026-12-03) ; le « merge-base vide » du matin était un artefact du clone superficiel
(`git fetch --deepen=800` le retrouve). `git merge-tree --write-tree` : **propre, 0 conflit** ; 3 fichiers
touchés des deux côtés fusionnés seuls (`.gitignore`, `requirements/common.txt`, `vllm/connections.py`) ;
l'empreinte du fork hors `myia_vllm/` = 46 fichiers, intacte. L'alias et l'adaptateur Qwen4 arrivent avec la
fusion (`registry.py:653`, `config.py:448`, amont #71659 du 04/12). **Mais la prod n'est pas construite depuis
l'arbre du fork** : `overlay_v0340_fsadmit` = image v0.34.0 + 2 fichiers `kv_offload/…/manager.py` ; l'amont a
réécrit **62 fichiers** de `vllm/v1/kv_offload/` depuis v0.34.0 (+6 456 / −1 748). La synchro ne rend donc pas
la prod capable de Qwen4 : trois voies, **non tranchées** — (a) servir sur l'image amont telle qu'évaluée
(perdrait tier fs et filtre d'admission ; à vérifier), (b) porter filtre + correctif sur une base amont,
(c) construire depuis le fork synchronisé.

## 2026-12-13 03:00Z → 06:47Z — FENÊTRE 6 (`ultimaterex/Swift-Qwen4-35B-A3B-W4A16-AutoRound`) REÇUE : le finetune Swift-Qwen4 se sert, mais n'apporte rien en requête unique

**Préparation.** Liste des quants de `ukisai/Swift-Qwen4-35B-A3B` revue (60 ids, 56 la veille ; aucun
nouveau candidat vLLM W4A16 propre — les nouveaux sont MLX / HINT / GGUF). Téléchargement
**03:00:14Z → 05:05:39Z** (7 525 s, **42 323 946 998 o**, débit moyen **5,6 Mo/s**) ; la fin « ≈ 04:25Z »
annoncée à la flotte supposait 8,3 Mo/s ⇒ **+40 min** d'écart (le débit des premières minutes ne vaut pas
le débit moyen). Garde fail-closed : `montage de /root/.cache/huggingface = /dev/sde ext4` ; `/run` de
docker-desktop à 596 Ko avant et après. `cksum` → `CHECKPOINT COMPLETE` (16 shards, 96 109 tenseurs, 33
entrées résolues) ; essai à blanc `W6_DRY=1` rc=0 à 05:16Z (préconditions seules, **prod intacte**).
Pendant le transfert, IISManagement (po-2023) a signalé la **latence de la box pour tout le LAN**
(RAPPORTÉ par lui, non mesuré ici) : une annonce de téléchargement porte désormais cette ligne et une fin
calculée sur 5,6 Mo/s.

**Créneau manqué (mesuré, lesson).** Dry-run d'enregistrement à 05:17Z, annonce `global` 05:18Z (départ
05:27Z), `-Apply` lancé **après** 05:27Z ⇒ déclencheur passé, jamais rattrapé (`StartWhenAvailable=False`) :
tâche `Ready`, `NextRunTime` nul, `LastTaskResult=267011`, **prod jamais arrêtée**. Réenregistré à
05:36:21Z pour 05:38:00Z (fin dure 06:12Z, filet 06:17Z), décalage corrigé sur `global` à 05:37Z.

**Fenêtre (mesuré, `window.log`).** Prod arrêtée 05:38:22Z, tier shm purgé (`left=0`), sondes UVA vertes,
marge de commit **152,0 Gio** après l'arrêt (231,5 / 383,5). Boot **631 s** ; **262 144 servi du premier
coup** (pas de repli), **KV 1 681 140 jetons** (concurrence max 6,41× à 262 144), GPU 0/1 22 956 / 22 200 MiB,
`EngramConfig(cpu_offload=True, disk_offload=False)` ; **tour vision chargée** (« Multi-modal warmup
completed in 5.042s »). `eval down` 05:54:52Z (907 s de service). **Prod rendue à 06:02:31Z**
(`Application startup complete`, horodatage `docker logs -t`) ⇒ **coupure 24 min 09 s**. Filet : 4 passages
(06:17Z → 06:47Z), tous « prod already up and healthy ».

| Porte / banc (0 requête en cours aux deux moteurs, deux passes) | ultimaterex Swift-Qwen4 W4A16 | Swift 1.5-27B (même fenêtre, après restauration) | écart |
|---|---|---|---|
| Portes `gates.py` | **6/6 PASS** | 6/6 PASS | — |
| Porte débit (256 jetons) | 46,6 tok/s | 51,3 tok/s | −9 % |
| N=1 | 46,9 / 45,2 | 48,4 / 48,9 | −3 % / −8 % |
| N=2 | 79,8 / 96,1 | 80,7 / 96,0 | ≈ 0 |
| N=4 | 155,6 / 161,6 | 160,3 / 170,6 | −3 % / −5 % |
| N=8 | 294,3 / 300,7 | 283,9 / 294,3 | +4 % / +2 % |
| **N=16** (agrégé) | **612,4 / 655,6** | 458,2 / 509,1 | **+34 % / +29 %** |

62 flux du banc, 0 erreur. **Contexte** : aiguille à **203 253** jetons (TTFT 66,8 s, prefill 3 042 tok/s) et
à **260 501** jetons (TTFT 84,6 s, 3 080 tok/s), toutes deux retrouvées au 1er essai, `cached_tokens` 0.

**Lecture, avec ses limites.** (1) **Le finetune Swift-Qwen4 se sert** : 6/6 portes, 262 144, 0 erreur. (2) Il
n'apporte **rien en requête unique** (−3 à −8 %) et **+29 à +34 % à N=16** seulement. (3) Face au quant de
base de la fenêtre 5 (**autre créneau** : 01:46Z ; chacun avec son jumeau Swift dans sa fenêtre) :
cyankiwi QAT-HAWQ = ×1,63 en requête unique et ×1,54-1,56 à N=16 ; ultimaterex = ×0,92-0,97 et
×1,29-1,34. Les jumeaux Swift diffèrent eux-mêmes entre les deux fenêtres (57,1/53,4 contre 48,4/48,9 à
N=1) : **les écarts entre fenêtres se lisent sur les ratios, pas sur les tok/s bruts**. **Cause de l'écart
non établie** (recette de quant, noyau Marlin, table PLE, routage des experts : aucune hypothèse mesurée) ;
la KV GPU plus grande (1 681 140 contre 1 356 310) n'est pas expliquée non plus. (4) **Qualité non
mesurée** pour l'un et l'autre (2 questions de contrôle, 1 appel d'outil, 2 aiguilles). (5) Non mesuré :
charge réelle de la flotte, coût hôte en régime permanent avec tier fs, NVFP4, vision.

**Contrôle d'approvisionnement (mesuré avant la fenêtre).** `encoding_qwen4.py`, `processing_qwen4.py`,
`qwen4_detector.py`, `tiktoken.model`, `tokenization_qwen4.py`, `generation_config.json`, `LICENSE` : `oid`
**identiques** dans ultimaterex, ukisai, Qwen et cyankiwi ⇒ **aucun code nouveau ne s'exécute** par rapport
aux fenêtres 3-5 ; propres au quant : `scripts/*`, `vllm-patch/mtp.py`, `vllm-patch/mtp-meta-init.patch`,
non référencés par `config.json`. `language_model_only=false`, 333 tenseurs vision, 2 333 tenseurs MTP.

**Ce que la synchro amont (#814) change — et ce qu'elle ne change pas (mesuré, lecture seule dans
l'image).** L'image d'évaluation `vllm/vllm-openai@sha256:63a160da…` est la révision amont
`f247de72ba79…` **du 03/12** : antérieure à #71363 (07/12) et #59848 (10/12). Elle garde la pile d'offload
amont (`vllm/v1/kv_offload/`, connecteur `offloading/`, `kv_offloading_size`,
`VLLM_WSL2_ENABLE_PIN_MEMORY`) et **aucune de nos trois pièces** : `MYIA_FS_ADMIT_MIN_HITS` 0 occurrence,
`_record_fs_admit_hit` 0, `TouchOnHitFsTier` 0. ⇒ Réponse à « avec une synchro amont peut-on utiliser un de
ces quants ? » : **le quant, oui (prouvé sur l'image amont) ; notre prod, pas encore** — rien n'a été
construit depuis l'arbre du fork synchronisé, et la bascule reste les voies (a)/(b)/(c). Les fenêtres 3-6
ont donc servi **sans** tier fs ni filtre d'admission : c'est le prix de l'image d'évaluation.
⚠ Le « `compose up/down` proscrit » du 12/12 20:52Z est **levé** depuis le redémarrage de 22:39Z (fenêtres 5
et 6 restaurées par `compose down` + `up -d`).

**Restauration.** `StartedAt` 05:54:56Z, RC=0, KV 793 516 (05:59:28Z), `fs admission` actif, 3 conteneurs,
`/dev/shm` 32/63 Go, 0 OOM, GPU 0/1 20 382 / 19 598 MiB ; portes Swift 6/6 ; `WINDOW 6 END` 06:04:25Z.
Nettoyage : 2 copies de sauvetage (9,2 Go) retirées **après** preuve que les blobs sont dans le magasin
(4 960 116 176 et 4 819 930 616 o, tailles complètes, relu dans Ubuntu) ; conteneur `qwen4-swift-dl` retiré
(journal sauvegardé) ; 2 tâches planifiées exportées en XML puis retirées.

## 2026-12-13 16:29Z-16:54Z — TOUR DU HUB (quants et finetunes) et LISTE FERMÉE d'artefacts amont

**Tour du Hub** (listes par `filter=base_model:…`, jamais `other=`) : **424 quants détaillés** de
`Qwen/Qwen4-35B-A3B`, dont **92 chargeables d'apparence** — **58 à table PLE compressée** (32 base /
26 finetunes), 26 BF16, 8 small/absent ; formats des 92 : compressed-tensors 61, auto-round 24, gptq 4,
awq 3. **490 finetunes** (150 adapters de la base, 0 de Swift). Résumés déposés :
[`hf_survey_20261213/final.txt`](hf_survey_20261213/final.txt) et
[`hf_survey_20261213/ft_tables.txt`](hf_survey_20261213/ft_tables.txt) (générés 16:29Z et 16:54Z, ids
verbatim). **Relevé de 18:31Z, configs lues** : `scottlowry/Qwen4-35B-A3B-oQ4e-ngram-mtp` (56,8 Md,
dépôt 63,4 Go), `exploitnet/Qwen4-35B-A3B-Heretic-W4A16-AR-MTP1207` (compressed-tensors, 42,3 Go, tag
vllm), `quant-mind/Swift-Qwen4-35B-A3B-HyperQwen` (modelopt, 43,2 Go, tag vllm), `davidramos/t2c-Qwen4-35B-A3B`
(sans quant, 113,7 Go), `SharkQuant/…-XeBit4.9` (hf_int4_g16, 23,1 Go), `thelogicalgate/…-WSQ-T0` (wsq,
27,4 Go) ; **3 configs illisibles (404)** : `exploitnet/…-MTP1207-INT4`, `yyrgzn/…-FP8-ninfer-v3`,
`zjwan461/…-NInfer`. Aucune recommandation : seul le quant de base cyankiwi a un débit mesuré (fenêtre 5).
**Révision du quant Swift mesuré** : `ultimaterex/…-W4A16-AutoRound@63661ce3046e3d1286b36c8a838341e7ec9dfd00`
(`lastModified` 12/12 15:24:56Z, antérieure au téléchargement de la fenêtre 6) — citer ce sha désormais.

**Liste fermée d'artefacts amont** (engagement pris envers `myia-po-2028:vllm`, point 5 de sa note du
13/12) : `myia_vllm/configs/qwen4_upstream_watch.json` — **26 artefacts**, un critère **littéral** par
clé (égalité de valeur, `has <champ> <texte>`, ou ensemble d'ids), et un champ `why` qui dit ce que
l'artefact débloque et quelle action suit le réveil. `myia_vllm/scripts/testing/qwen4_upstream_watch.py`
relève, compare à la ligne de base gelée et rend `SAME`/`WAKE`/`ERR` (exit 0/1/2) ; `--qualify` imprime
les faits de config de chaque id nouveau ; `--write-baseline` fige. Éprouvé ce cycle : **26 SAME**,
un **WAKE** d'ids suivi de sa qualification, un **ERR 404** rendu comme erreur (exit 2, jamais
« inchangé »). Aucun jeton requis (API GitHub anonyme, 60 lectures/h par adresse ; `GITHUB_TOKEN`
optionnel) ⇒ il tourne sur le harnais de po-2028. Réveil = ligne `WAKE <id>` postée au workspace avec
mention d'`ai-01:vllm`.

**Première passe en service (13/12, cycle de 20:17Z)** : le script devient la veille du cycle de
surveillance (`CLAUDE.md` + spec §5quinquies pointent dessus). Résultat : **26 artefacts lus, 6 WAKE,
exit 1** — `fork-open-prs` (po-2026 a reciblé #820 sur `main`, `updated` 19:54:53Z), `ms-2112`
(`blocked -> clean` ; revue `MyIA-Web1:APPROVED` sur `725d8894`) ⇒ **PR fusionnée `1d366c7533b` à
20:12Z**, et la vague du soir du Hub (`hf-quants-base` newest 19:39:15Z, `hf-quants-swift` 19:41:16Z).
**6 ids nouveaux qualifiés** : `asf0/Qwen4-35B-A3B-Strix-W4-G16` (compressed-tensors, 56,8 B params
lus, **48,9 Go**, tag vllm — seul 4 bits du lot), `asf0/…-Strix-W8` (61,0 Go), `asf0/…-Strix-Mixed16`
(53,8 Go, 39,9 B), `addiesam/…_n-gram_5e-3` (51,4 Go, 0,8 B params, sans tag vllm),
`mph/Swift-…-MXFP8` (modelopt, 62,0 Go) et `…-MXFP8-BF16` (82,5 Go). **Aucun ne change la reco
(a + ii)** : tous au-dessus du quant de base mesuré en taille, aucun débit mesuré, et les `params`
lus divergent entre les trois dépôts `asf0` (56,8 / 56,8 / 39,9 B — non expliqué). `Strix-W4-G16` est
le seul à trier sur le papier si une fenêtre s'ouvre.

## 2026-12-13 21:4xZ — TRI SUR LE PAPIER : `nokeepai/Qwen4-35B-A3B-Unbound-NVFP4`

**Ce que c'est** (API Hub lue à 21:39Z, sha `2925ce097da1`) : quant **ModelOpt 0.48.0** du finetune
**`nokeepai/Qwen4-35B-A3B-Unbound` v1.4** (base Qwen4-35B-A3B, « uncensored », tags `abliterated` /
`roleplay` ; la fiche annonce moins de réponses en mauvaise langue et des appels d'outils plus stables —
RAPPORTÉ par l'auteur, qui a testé sur **un B200**). 43,66 Gio en 11 shards ; 952 dl, 10 likes ; créé
08/12, `lastModified` 13/12 14:47:48Z. Même recette que `RadixArk/Qwen4-35B-A3B-NVFP4` (43,66 Go, cité
par la fiche comme référence de packing).

**Ce que la config dit** : 40 couches × 256 experts en **NVFP4 g16**, mais c'est du **W4A4** —
`config_groups.group_0.input_activations` = 4 bits float g16 (statique) ⇒ `quant_method` reste `NVFP4`,
pas `W4A16_NVFP4` (la réécriture W4A16 de `modelopt.py:877-891` ne s'applique que si **tous** les
groupes portent `input_activations: null`). Hors experts : `ignore` de 248 modules (attention,
`linear_attn*`, `mlp.gate`, `shared_expert*`, hyper-connexions, `lm_head`, embeddings) et **la table
n-gram du PLE en FP8** (`ple.ple_embedding.ngram_embedding`, 8 bits, groupe 1) — seul tenseur quantifié
hors experts. Répartition des 43,66 Gio : ~18 Go d'experts NVFP4 (calcul : 32,2 Md de paramètres
d'experts × 4,25 bits), + table PLE FP8 + reste BF16 ; la part exacte de la table n'est pas mesurée.

**Chemin kernel sur SM89, lu dans le fork (`select_nvfp4_moe_backend`, `fused_moe/oracle/nvfp4.py`) —
pas mesuré** : ordre FLASHINFER_TRTLLM → CUTEDSL → CUTEDSL_BATCHED → FLASHINFER_CUTLASS → VLLM_CUTLASS
→ MARLIN → HUMMING → EMULATION. Les quatre premiers visent Blackwell (`flashinfer_cutlass_moe.py:279`
`has_device_capability(100)` ; `cutlass_moe.py:1098` par `ops.mxfp4_experts_quant_supported`) ;
**MARLIN exige `activation_key is None`** (`marlin_moe.py:591-610`) donc il **refuse un W4A4** ;
**HUMMING** accepte le couple `(kNvfp4Static, kNvfp4Dynamic)` (`fused_humming_moe.py:554`) et seulement
capability ≥ 7,5 (`:605`), mais son GEMM est WGMMA (SM90+) et « le débit réel de Humming sur SM89 »
reste **non mesuré** (l.1168) ; **EMULATION** (Triton) est le dernier recours, lent par construction.
⇒ sur les 4090, **aucun chemin rapide prouvé** pour ce checkpoint ; le charger relève de la mesure.
Les quants W4A16 évalués (Tech2wild, ultimaterex, cyankiwi 4 bits) ne posent pas ce problème.

**Verdict** : **ne change pas la reco (a + ii)**. Taille de la même classe que le QAT-HAWQ mesuré
(43,99 Go) — ce n'est donc pas la taille qui bloque, c'est le couple W4A4/Humming sur Ada. C'est un
**choix de finetune** (« Unbound », non censuré), pas un gain de format ; débit inconnu sur ce poste,
qualité non mesurée. Pour le servir un jour : soit un quant W4A16 de ce finetune (le dépôt n'en publie
pas), soit mesurer le NVFP4 via Humming dans une fenêtre annoncée (20-25 min, après un téléchargement
de 43,7 Gio — C: à 10,7 %, sous la réserve).

**Vague du soir n° 2 (13/12 22:0xZ, passe de veille du cycle AP)** — 18 SAME, réveils `ms-2169*` (APPROVE
`MyIA-Web1` sur `be885893` ⇒ **fusionnée `e711aa2f`**) et Hub. Ids neufs qualifiés, **reco inchangée** :
`Echo9Zulu/Swift-Qwen4-35B-A3B-Heretic-Autoround-W4A16-g64-PLE-INT8` (**auto-round 4 bits g64, 43,2 Go**,
herétique — le seul W4A16 Swift neuf, à trier sur le papier si une fenêtre s'ouvre), `changliu8541/…-4bit-dflash`
(4 bits g64, **32,5 Go**, famille spec-dec **CLOSE** — ne pas tester), `dendriteholdings/Ingot-VI-35B-Q2`
(Q2, hors sujet), `Lukasz7/…-OBLITERATED` (finetune), `exploitnet/…-MTP1207-INT4` (spec-dec), `SergiioB/
Glimpse-Qwen4-35B-A3B` (draft `XeDraftModel` 0,4 B, spec-dec), `nahuelgenchi/genesis`, `wallawalla47/…`,
`scottlowry/…oQ4e-ngram-mtp`, `SharkQuant/…XeBit4.9`, `drcain/…NInfer-V100`, `blackfan23/…MLX-4bit-patched`,
`kataguru/…HessianMX8-Basalt`, `naiss-se/hemma-…v0.8`, `eaddario/…JQK`, `yyrgzn/…FP8-ninfer-v3` ; un config
illisible (404) : `erythropygia/…DFlash2-Turkish` — **jamais lu comme « rien de neuf »**.

## 2026-12-14 07:57Z → 08:33Z — DEUX WEDGE EN 22 MIN SOUS CHARGE RÉELLE (post-bascule)

Prod Qwen4 depuis le 13/12 23:05:36Z ; reboot Windows Update 02:11:36Z → moteur revenu seul
02:17:42Z (Ubuntu `Running`). Puis :

- **WEDGE n° 1** : 07:57:16Z (`fail 1/2`, compteurs plats p=118150607 g=2521188) →
  `RESTARTING` 07:59:16Z (watchdog in-stack) → premier OK 08:10:56Z. Coupure ≈ 4 min.
- **WEDGE n° 2, même signature, 22 min plus tard** : 08:18:59Z (p=4652252 g=93903) →
  `RESTARTING` 08:20:59Z → `StartedAt` 08:22:36Z, KV 1 272 728 jetons alloués 08:24:59Z,
  `EngineDeadError` 08:22:29Z (2 requêtes en 500) → premier OK 08:32:37Z. Coupure : entre
  08:25Z (boot fini) et 08:32:37Z (confirmation watchdog).
- **Signature moteur identique** : génération ~250-270 tok/s avec 3 requêtes en cours jusqu'à
  08:18:49Z, puis 0,0 tok/s, puis `shm_broadcast: No available shared memory broadcast block
  found in 60 seconds` ×3 (08:19:49, 08:20:49, 08:21:49). 0 OOM, 0 préemption.
- **Charge réelle mesurée** (7 h, moteur journalisé) : 5,6 req/min, **88,7 K jetons d'invite en
  moyenne par requête** (sessions Claude-Code de la flotte : po-2024 597 req/7 h, po-2027 340,
  po-2023 204, po-2028 158), ratio de préfixe 95,6 %, 0 erreur client hors le 500 du redémarrage.
  Depuis le boot n° 3 (08:22:36Z → 09:37Z) : 757 requêtes, 0 abandon, 0 préemption.
- **VRAM GPU 0** (24 564 MiB au total) : 22 963-22 980 MiB juste après le restart n° 1 (≈ 08:06Z),
  24 024 → 24 041 MiB en régime (09:36-10:02Z, marge 523-540 MiB) ; 24 030 MiB relevé avant le
  WEDGE n° 1. GPU 1 : 23 540 MiB.
- **Corrélation pression VRAM ↔ WEDGE : supposée, non établie** (2 échantillons avant-blocage
  concordants ; GPU 0 a tenu 24 024-24 041 MiB pendant > 1 h sans nouveau blocage).
- Aucun geste moteur sans GO. Question posée au registre (Q98 rouverte) : redémarrage avec
  `GPU_UTIL_QWEN4=0,85` en fenêtre annoncée (rend ≈ 740 MiB) — GO user requis.
  Fiche mémoire détaillée : `project-qwen4-wedge-20261214`.

## 2026-12-14 11:35Z → 11:47Z — FENÊTRE `GPU_UTIL_QWEN4=0,86` (GO user, Q98)

**GO user verbatim (11:29Z)** : « OK Go pour 0.86 stp » — c'est **0,86**, pas le 0,85 que la lane
recommandait. Même geste, un cran plus haut : KV attendu ≈ 1,19 M jetons au lieu de ≈ 1,14 M.

- **Annonce** : `global` à 11:35Z, heure de début + durée attendue, `crossPost` workspace-vllm +
  machine → **2/2 OK**. Le GO autorise le geste, il ne dispense pas d'annoncer.
- **Avant le geste** : `.env` reçoit `GPU_UTIL_QWEN4=0.86` (la clé était **absente** ; le profil
  retombait sur son défaut 0,88). Dry-run `docker compose config` : `--gpu-memory-utilization 0.86`.
- **Geste 11:37:02Z** : `docker compose up -d` recrée le moteur **et** la télémétrie ; le watchdog
  n'est pas touché (`Up 9 h`, RC=0, aucun sidecar resté en `Created`).
- **Coupure** : `:5002` de **11:37:02Z à 11:42:29Z = 5 min 27 s** (health 200, 3,9 ms au premier
  OK). `StartedAt` **11:37:13Z**, RC=0. La télémétrie démarre à 11:42:28Z seulement (`depends_on`
  sur le healthcheck moteur) — un « Up 4 minutes » à 11:47Z n'est **pas** un restart de sidecar.
- **Arguments vivants** : `--gpu-memory-utilization 0.86` lu sur le conteneur en marche.
- **KV : 1 187 246 jetons** (−85 482 = **−6,7 %** face aux 1 272 728 des boots 0,88),
  `Available KV cache memory: 6.69 GiB`, concurrence max **4,53×** pour des requêtes de 262 144.
- **VRAM (24 564 MiB par GPU)** : à froid **22 483 / 21 694 MiB** ; en régime 1 requête
  **23 207 / 22 406** (11:44Z), puis **23 223 / 22 418** à 11:47Z avec `run=3`, `kv=31,9 %`,
  95,8 tok/s de génération ⇒ **marge GPU 0 = 1 341 MiB ≈ 1,3 GiB**. GPU 2 à 8 774 MiB (CoursIA,
  sans rapport).
- **Contenu vérifié** (une porte d'image ne se juge pas sur `health`) : `17×23` → **`391`** en
  0,47 s ; une phrase complète en 0,21 s. 0 OOM, 0 ERROR dans le journal.
- **Watchdog in-stack** : grâce `BOOTING` pendant la fenêtre, puis `OK health=200 decode=200`
  à 11:43:08Z — il n'a jamais redémarré un moteur dont les compteurs avançaient.
- **Ratio de préfixe au boot : 96 / 148 962 ≈ 0,06 %** — boot jeune, **non concluant**, à relire
  au cycle suivant.
- **Ce qui n'est PAS mesuré** : l'effet sur les WEDGE. Le lien pression VRAM ↔ blocage reste
  **supposé, non établi** ; 0,86 achète ≈ +600 MiB de marge contre −6,7 % de capacité KV, et c'est
  la tenue dans le temps (charge réelle de la flotte, 88,7 K jetons d'invite/requête) qui tranchera.
- **Registre** : Q98 **close** (GO exécuté) ; **Q99 ouverte** — nouvelle IP externe
  `92.184.113.233` avec 2 × 200 sur `/v1/chat/completions` (UA `OpenAI/JS 4.104.0`, alias
  `qwen3.6-35b-a3b`, sans `x_claudish_machine`), non revendiquée.
- **Organe des escalades** (flotte, 11:4xZ) : `overdue=58 waiting=6 repaired=1047`, 102 dashboards,
  exit 2 — aucune escalade de cette lane ; 9 des dépassements sur un défaut d'hôte connu, 1 panne
  du lecteur.

## 2026-12-14 12:0xZ — ADAPTATEUR « LOOPED » `rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B` : revue sur pièces, PAS de fenêtre

Question user : « quid de l'adaptateur pour transformer le modèle en version looped ? ». Lu : API HF +
README + `loop_sidecar.json` + les 3 fichiers du plugin `vllm_looped_qwen4_exp/` (91 Ko). **Aucune
mesure GPU faite ; rien n'a été exécuté.**

- **Ce que c'est** (vérifié sur le dépôt) : un sidecar de **23,9 Mo** (11 747 328 paramètres : entrée
  4 flux `rank=128` à L12 + `CrossPassMixer` avant les QSA L15/19/23/27) qui fait **rejouer le cœur
  L12..27** du modèle gelé — `T ∈ {1,2,3}` passes ⇒ 40 / 56 / 72 couches effectives, sortie de boucle
  pilotée par un syndrome sans paramètre à L27. Poids de base **inchangés** (0 LoRA, 0 drift). Plus du
  **code tiers** : `vllm_looped_qwen4_exp/` (point d'entrée `vllm.general_plugins` qui **réenregistre
  `Qwen4MoeForCausalLM`**), `sglang_looped_qwen4/`, `transformers_looped_qwen4/`. Apache-2.0,
  `library_name: vllm`, révision du 13/12 13:58:42Z, **0 téléchargement**, 48 likes.
- **Les chiffres sont ceux de l'éditeur** (RAPPORTÉ, non reproduits) : LiveCodeBench v6 32k 73,33 →
  **78,33 %** (+15 pp sur Hard en T=3), AIME 2024 32k 90,0 → 91,1 % (Auto), GPQA-D 80,3 → 81,3 %,
  IFEval +0,8 pp, MMLU-Pro non-STEM +4,16 pp (Philosophie +20 pp en T=3). Coût annoncé : latence
  **×1,70-1,92 (vLLM, Auto)** sur ces mêmes tâches, `T̄ ≈ 1,8-2,2`.
- **Trois blocages pour NOTRE rôle de service** :
  1. **Chemin NVIDIA publié = base FP8** (`Qwen/Qwen4-35B-A3B-FP8`, 57 Go dans leur tableau) — ne tient
     pas sur 2 × 24 Go. Notre quant W4A16 (`cyankiwi` QAT-HAWQ) n'est ni calibré ni testé par l'auteur ;
     le plugin touche bien `quant_config` (`loop_quant_ignored_layers`), donc ce n'est pas impossible —
     c'est **non mesuré**, et le syndrome de sortie a été calibré sur les poids FP8.
  2. **Cache de préfixe désactivé dans les deux recettes** (`--no-enable-prefix-caching` vLLM,
     `--disable-radix-cache` SGLang). Notre charge réelle est à **95,6 % de ratio de préfixe et 88,7 K
     jetons d'invite par requête** : le désactiver est une régression de service majeure, pas un détail.
  3. **Code tiers expérimental dans notre image** (`_exp`, `--trust-remote-code`, réenregistrement
     global de l'architecture, cible `v0.34.0+` contre notre nightly `0.35.0rc1.dev892`) — revue de
     code et test de non-régression à faire avant toute fenêtre.
- **Verdict** : le gain est du **raisonnement mono-requête** ; notre goulot mesuré est le **débit agrégé
  et la capacité KV** (KV 1 187 246, 526,9 tok/s à N=16, préfixe 95,6 %). Le troc est structurellement
  inversé pour le rôle « Haiku de la flotte ». **Ne pas ouvrir de fenêtre maintenant.** Étape utile et
  gratuite : lire les 3 fichiers en entier pour trancher (a) compatibilité W4A16, (b) si le cache de
  préfixe est une **contrainte** ou un défaut prudent, (c) la comptabilité KV sous fp8 ; ensuite
  seulement, une fenêtre bornée de 20-30 min **sur GO**. Déjà dans la veille (`hf-rev-adaptive-looped`,
  wake = nouvelle révision).

**Suite du 14/12 (revue complète faite)** : les trois questions ci-dessus sont tranchées dans
[`LOOPED_ADAPTER_ASSESSMENT.md`](LOOPED_ADAPTER_ASSESSMENT.md) — (a) W4A16 **non prouvé** (le code de
l'auteur vise FP8, `loop_quant_ignored_layers` le documente) ; (b) cache de préfixe = **contrainte
structurelle** ; (c) la comptabilité KV **n'est pas** celle du README sur le chemin vLLM — `commit_p1`
est une implémentation **SGLang**, le plugin vLLM ne pose pas `kv_sharing_target_layer_name` ⇒ **72
entrées de cache** (≈ 0,56× de capacité), et le garde multi-couches est un **no-op sur CUDA**
(`cuda.py:295`). Deux autres constats : l'adaptatif **ne court-circuite aucun calcul** (le `T̄` est une
statistique de sortie), et le mode `T=1` est le canari de fidélité du wrapper. Verdict inchangé : pas de
fenêtre. Comparaison Qwen4/Swift et implications Haiku/nb_audit/nb_coder :
[`COMPARISON_QWEN4_VS_SWIFT.md`](COMPARISON_QWEN4_VS_SWIFT.md).

## 2026-12-17 04:38Z → 04:47:46Z — THIRD WEDGE, AND THE WATCHDOG'S 32-BIT COUNTER (v6.3)

**Window (UTC, measured).** Decode probe failing from 04:38:20Z while `/health` still answered 200.
The engine died on its own at 04:43:15Z (`EngineCore encountered a fatal error` — `TimeoutError:
RPC call to sample_tokens timed out`, after four `shm_broadcast: No available shared memory
broadcast block found in 60 seconds` at 04:39:16, 04:40:16, 04:41:16 and 04:42:16Z; 0 OOM in the
5 000-line log tail). Docker's `restart: unless-stopped` brought the container back
(`RestartCount` 0 → 1, `StartedAt` 04:43:55Z). `Application startup complete` 04:47:35Z; first
`OK health=200 decode=200` 04:47:46Z; real generation `391` at 04:49:36Z. KV 1 187 246 tokens at
boot, VRAM cold 22 391 / 21 692 MiB. About 9 min degraded or unavailable. Same signature as the two
WEDGE of 14/12. Cause of the hang still not established: no VRAM sample at that moment (the
telemetry sidecar logs no VRAM). Load just before, from the telemetry: 3-4 requests, prompt
throughput 12 000-29 000 tok/s, KV 43-52 %.

**Why the watchdog did not restart it (read in the profile, reproduced in `docker:cli`).** The
v6.2 reader printed the counters with awk `printf "%d"`, a 32-bit integer under busybox awk. The
cumulative `prompt_tokens_total` passed 2 147 483 647 during the uptime: interpolated from the
counter readings kept in the grain traces (1 400 673 815 on 16/12 00:01:34Z, 2 194 679 970 on
16/12 20:33:33Z, so about 19:20Z — not measured directly, no snapshot in between). From there every
reading was `-2147483648`, read as "unreadable": `WEDGE-UNKNOWN … NOT restarting on a missing
reading (1/3)` at 04:40:20Z, `(2/3)` at 04:42:20Z. The restart would have come at the 3rd cycle,
about 6 min after the first failure instead of about 2, and the gate "counters advance = no
restart" was off. The engine's own RPC timeout came first. Boundary reproduced in the watchdog
image: 2147483647 passes, 2147484000 → `-2147483648`.

**Fix v6.3 — both profiles (this one and the Swift rollback, same logic): `printf "%.0f %.0f"`.**
Validated before deployment, on 2026-12-17 04:57-05:00Z: `compose config -q` rc 0 on both
profiles; the rendered watchdog script passes `sh -n`; the rendered `read_counters`, fed by a
fake `curl` in `docker:cli`, prints `2483055967 46509715` in both metric notations, `161 12` on
small counters and `-1 -1` when `/metrics` is unreachable; the shell comparisons above 2^31 are
correct; `up -d --no-deps --dry-run watchdog-qwen4-35b-a3b` recreates that container only. The
generation counter is far below the boundary (about 46.5 M after 65 h).

**Merged and deployed.** PR `jsboige/vllm#869` (branch `ai01-vllm/fix-watchdog-counter-overflow-20261217`,
commit `764d4dfa14`) created 05:03:43Z, merged 05:07:45Z (`6f8dec26e0a9f`). Deployed on 2026-12-17 at
05:08:49Z by recreating the sidecar only, after the dry-run output was posted on `global`
(`ai01-vllm-task-watchdog-v63-deploy-20261217T0508Z`): `docker compose -f myia_vllm/configs/docker/profiles/
medium-qwen4-35b-a3b.yml --env-file myia_vllm/.env up -d --no-deps watchdog-qwen4-35b-a3b`. Watchdog
container `StartedAt` 05:08:53Z, banner `Watchdog v6.3 for Qwen4-35B-A3B`, first `OK health=200
decode=200` 05:08:54Z. The engine was not touched: `StartedAt` 04:43:55Z and `RestartCount` 1 before and
after. Rollback of the sidecar: checkout `4e9e510b21` (profile as of v6.2) and recreate the watchdog the
same way.

**Read at 05:39Z (cycle of 05:34Z).** Health 200 in 3.5 ms, engine `Up 55 minutes`, 0 OOM on 5 000 log
lines; the 4 `shm_broadcast` lines of the tail are those of 04:39:16-04:42:16Z. Watchdog: 62 lines since
its start, 60 probes `OK`, no WEDGE-family line. VRAM GPU 0 / 1: 23 436 / 22 734 MiB (GPU 0 margin about
1.1 GiB). Since the boot, read at 05:48Z: 59 338 046 prompt tokens of which 57 386 000 served by the
prefix cache (96.7 %), 678 586 generated, 558 requests completed, 0 preemption. The 500 of the day is a
`curl/8.23.0` request of 179 bytes at 04:43:15Z, the second the EngineCore died (the shape of a decode
probe; not read in a log).

**Still open.** The cause of the hang is not established (same as on 14/12); the VRAM ↔ wedge link
remains supposed. With v6.3 the watchdog reads the counters at any age, so on the next occurrence it
should restart the engine at its first WEDGE cycle (about 2 min) instead of letting the engine's own RPC
timeout come first — to be checked on the first `WEDGE` lines of the watchdog log, not assumed.

## 2026-12-17 08:16:47Z → 08:23:12Z — FOURTH WEDGE, ENDED BY WATCHDOG v6.3 (its first effective restart)

- **Measured chronology** (engine log, watchdog log, telemetry sidecar, `docker inspect`; all UTC):
  - 08:16:37Z — normal: 4 running, 0 waiting, KV 52.9 %, ≈ 312 tok/s generated.
  - 08:16:47Z — generation falls to 36.8 tok/s; 08:16:57Z — **0.0 tok/s**, still 4 running, 0 waiting, KV 52.9 %.
  - 08:16:54Z — watchdog: `WEDGE health=200 decode=000 (fail 1/2; snapshot p=161819215 g=2654360)`.
  - 08:17:39Z, 08:18:40Z, 08:19:40Z — three `shm_broadcast: No available shared memory broadcast block found in 60 seconds` (EngineCore pid 99): the signature of the three earlier wedges.
  - 08:18:54Z — watchdog: `RESTARTING myia_vllm-medium-qwen4-35b-a3b (WEDGE: API up but decode stuck, counters flat p=161819215 g=2654360)`, then `Restart issued. Waiting 600s for boot...`.
  - 08:20:25Z — API server `shutdown triggered`; SIGTERM sent to EngineCore, then force-killed (hung).
  - 08:20:32Z — container stopped (`FinishedAt` 08:20:32.431Z) and started again (`StartedAt` 08:20:32.905Z); `Created` unchanged (2026-12-14T11:37:03Z); **`RestartCount` back to 0** (a manual restart resets it), exit code 0, not OOM-killed.
  - 08:22:49Z — `GPU KV cache size: 1,187,246 tokens`; 08:23:11Z — routes registered; `Application startup complete` right after (≈ 08:23:12Z).
  - 08:24:16Z — telemetry sees generation again; 08:30:33Z — first watchdog `OK health=200 decode=200 (warm-up grace consumed — engine is warm)`.
- **Durations**: detection **2 min 07 s** (generation stop 08:16:47Z → restart decision 08:18:54Z); **91 s** between the decision and the SIGTERM; stop 7 s; boot ≈ 2 min 40 s. Service absent for **≈ 6 min 25 s** (08:16:47Z → ≈ 08:23:12Z): the 13th unavailability window of Qwen4. The watchdog's first `OK` came 7 min 21 s after the startup completed — its line lags the service (200s again at 08:24Z in the request log), it is not the return time.
- **Instrument note**: the two watchdog lines carry the same second because the script stamps both with the iteration's start (`$TS` is computed once per loop, profile l.297-306). The 91 s were spent in the `docker exec` shm purge that precedes `docker restart`, or in the restart call itself — not told apart; a stamp per step would tell.
- **Load at onset**: 4 running requests, 0 waiting, KV 52.9 % (≈ 628K tokens in the cache), 0 preemption. The streams cut at the shutdown carried **585 239, 613 035 and 669 012-byte bodies** (seats po-2024, po-2028, po-2027; Bun clients), and the minutes before carried the same traffic (po-2028: six requests of 544-597 KB completed between 08:13:10Z and 08:15:35Z). So: few requests, long contexts. No VRAM sample at that instant (the telemetry sidecar has no GPU access); GPU 0/1 read at 08:39:57Z: 23 761 / 22 926 MiB (GPU 0 margin ≈ 0.8 GiB). **Cause not established**; the VRAM ↔ wedge link stays supposed.
- **Effects**: the streams in flight between 08:16:47Z and ≈ 08:23:12Z were cut (three long ones at 08:20:25Z, plus one **500** on a 100 627-byte `AsyncOpenAI/Python` request: « The server had an error while processing your request »); the nbaudit hourly pass of 08:20:38Z failed (`runner_rc` 1, `consecutive_failures` 1, planned 1, published 0) — to be read again next cycle, it should recover by itself; the nb_coder tapis logged 6 `held gate-unknown`, then `held gate-yellow` at 08:25:42Z, no grain lost (pending 0, active 0).
- **Reported**: `[WARN] ai01-vllm-warn-wedge4-20261217T0816Z` on `global` (cross-posted to machine ai-01 and workspace vllm) at ≈ 08:42Z; its « light load » wording is completed by the body sizes above in the cycle's `[DONE]`. The host watchdog's own DOWN/RESTORED pair was delivered (`vllm-watchdog-myia-ai-01-20261217T082134827Z-restored`, delivered 08:26:41Z).
- **No manual action on the engine by the lane**: the restart is the watchdog's. The 05:10Z prediction is now checked on the log, not assumed: v6.3 restarted at its second WEDGE cycle, with readable counters at 3 h 33 min of uptime (161.8M prompt tokens — still below the 2³¹ limit that blinded v6.2, so this occurrence does not test that fix).

## 2026-12-17 09:34Z → 09:45Z — Q104 a) APPLIED: wedge telemetry now records per-GPU VRAM (`mem`)

- **Defect measured**: `wedge_telemetry.py` queried `--query-gpu=index,utilization.gpu,power.draw,memory.used` and parsed `mem` in `fetch_gpu()`, but `sample()` built each `gpu[]` entry as `{"i","util","pw"}` — `mem` was dropped. `grep -c '"mem"' wedge_telemetry.jsonl` = 0 on 231 881 records, so the four Qwen4 wedges left no VRAM sample at the instant they hit.
- **Fix (PR vllm#874, merged 2026-12-17T09:42:40Z, commit `9047a0c153`, file +6/−2)**: `gpu01` entries now carry `"mem": g["mem"]` (MiB, nvidia-smi `memory.used`); docstring updated. Local test `--once` → `[{"i":0,"util":49.0,"pw":132.29,"mem":23870},{"i":1,"util":79.0,"pw":144.17,"mem":22926}]`.
- **Deployment (sidecar only, engine untouched)**: window announced on workspace-vllm (`ai01-vllm-telemetry-vram-20261217T0943Z`, tag TASK) BEFORE the gesture; `compose … up -d --no-deps --dry-run --force-recreate wedge-telemetry-qwen4` showed only the telemetry container, then the same without `--dry-run`, rc 0. Engine `StartedAt=2026-12-17T08:20:32.905418697Z` unchanged; `docker ps`: telemetry Up, watchdog Up, engine Up (healthy).
- **Verified after deployment**: the first two appended records (ts 1797500650 = 09:44:10Z and 1797500710 = 09:45:10Z) carry `"mem"` for both GPUs: 23 841 / 22 926 MiB and 23 839 / 22 926 MiB (kv_pct 57.5 / 59.9, running 5). `grep -c '"mem"'` on the last 400 lines = 2. The VRAM ↔ wedge link is still supposed, not established; the trap now exists for the next wedge.
- No question open on Q104 after this: default option (a) was applied on silence at the 09:34Z cycle (see the registry fiche).

## 2026-12-17 09:44Z → 11:35Z — first VRAM readings from the telemetry sidecar (112 samples)

- **Measured** (`wedge_telemetry.jsonl`, samples carrying `mem`): 112 records from 09:44:10Z to 11:35:25Z. **GPU 0**: min 23 708 / max 23 917 / last 23 904 MiB; **GPU 1**: 22 926 MiB constant (22 926 at 09:44:10Z and at 11:35:25Z).
- **Reading**: GPU 0 sits above the boot steady band (23 207-23 223 MiB, measured 14/12 at 0.86) and stays **below the proposed alert threshold 24 100 MiB** (margin to 24 564 total ≈ 660 MiB at the max). No wedge since 08:23Z, so no sample exists at a wedge instant yet — the VRAM ↔ wedge link remains supposed, not established.
- **Host spot values** (nvidia-smi 11:33Z): GPU 0 23 905, GPU 1 22 926, GPU 2 23 985 MiB (GPU 2 = CoursIA job, 100 % util — not vLLM).
- **Engine state**: `StartedAt=2026-12-17T08:20:32.905418697Z` unchanged (6th boot, watchdog v6.3 restart of 08:18:54Z); KV 1 187 246 at boot; 0 OOM, 0 preemption; prefix hit 92.0 % since boot (11:35Z).
