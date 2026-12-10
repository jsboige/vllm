# Qwen4-35B-A3B W4A16 quants on the Hub — read 2026-12-07 10:5xZ

Metadata only: file list and sizes from the Hub API, `config.json` for the first
three repos. **No weight was downloaded, nothing was served.** Sizes are decimal GB.

Method: `GET https://huggingface.co/api/models?filter=base_model:quantized:Qwen/Qwen4-35B-A3B&sort=lastModified&direction=-1&limit=100`,
then `GET /api/models/<repo>?blobs=true` and `GET /<repo>/resolve/main/config.json`
for each repo below. The `other=` parameter of the Hub search page does not filter
the API (it returned unrelated repos); `filter=` does.

| Repo | Last modified (UTC) | Total | PLE table | Format |
|---|---|---|---|---|
| `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16` | 07/12 09:05Z | 45.54 GB | `ple_embedding_dtype = "float8_e4m3fn"` | compressed-tensors AWQ, pack-quantized, group 128, experts only (`re:.*mlp\.experts.*`) |
| `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-ngram-FP8` | 07/12 09:05Z | 45.54 GB | `float8_e4m3fn` | same |
| `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-ngram-BF16` | 07/12 09:37Z | **66.02 GB** | no `ple_embedding_dtype` key in `config.json`; 20.48 GB more than the two rows above | same |
| `chwar102145/Qwen4-35B-A3B-W4A16-G128-AutoRound` | 07/12 09:07Z | 66.04 GB | BF16 (tag `bf16-ple`) | GPTQ / AutoRound, `mtp-bf16` |
| `chwar102145/Qwen4-35B-A3B-W4A16-G128-AutoRound-FP8PLE` | 07/12 09:08Z | 45.56 GB | FP8, 8 shards, 20.48 GB | same |
| `chwar102145/Qwen4-35B-A3B-W4A16-G128-AutoRound-INT4PLE-G32` | 07/12 09:09Z | 37.89 GB | INT4, 4 shards, 12.80 GB | same, no `vllm` tag |
| `Mochgolf/Qwen4-35B-A3B-W4A16-AutoRound-G128-INT8PLE-BF16MTP-SGLang` | 07/12 09:37Z | 45.82 GB | INT8, 1 shard, 20.80 GB | AutoRound, `qwen4_exp`, SGLang, tagged experimental |

What this says, and what it does not:

- **The AWQ asked for on 06/12 23:53Z exists since 07/12 09:05Z**, in three variants from one author.
- The sizes agree with the config read on the first repo: `ngram_vocab_size_base = 10000000`
  and `ple_embed_dim = 2048` give a 20.48 GB table at one byte per element and 40.96 GB at two.
- **The window-1 fault was an out-of-bounds gather in the FP8 n-gram table kernel** (NOTES §15).
  The two repos with a BF16 table (`Ar4ikov …-ngram-BF16`, `chwar102145 …-AutoRound`) should
  not enter that kernel: **supposed, not measured**. Nothing here says which kernel vLLM selects
  for a BF16 table, and nothing here was served.
- **None of them fits GPU 2 alone** (24 GB): 37.9 to 66.0 GB. Whether one fits GPUs 0/1 at
  TP=2 with KV is the arithmetic of NOTES §3, not redone here.

## Read 2026-12-09 17:5xZ — the AWQ repos, found by id search

**Withdrawn statement.** Surveillance cycles N and Q of 2026-12-09 reported "0 AWQ" from the
by-date list, and the cycle-Q report generalised it to the Hub. That was wrong: the list
(`sort=lastModified&limit=100`) returns only the 100 most recently modified repos, and GGUF
re-uploads flood it — on this read it shows no AWQ repo at all. The lane's memory fiche already
counted 13 AWQ ids at 06:29Z the same day. Never derive "no AWQ on the Hub" from that list.

**Method.** `GET /api/models?search=Qwen4-35B-A3B-AWQ` (same with `awq`, `W4A16`, `INT4`): 86
distinct ids, then `/api/models/<repo>` and `/<repo>/resolve/main/config.json` for each. A name
search only finds repos whose id carries the pattern: a floor, not a census. Metadata only — no
weight downloaded, nothing served.

**Renames.** The three `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16*` repos of the table above answer
`307` and redirect to `…-ASYM`, `…-ASYM-ngram-FP8` and `…-ASYM-ngram-BF16`.

AWQ by name (8 repos, plus the 2 Ar4ikov siblings not listed here) and the reference W4A16
checkpoints. All are `compressed-tensors` / `pack-quantized` with a `float8_e4m3fn` PLE table
unless the row says otherwise.

| Repo | Created (UTC) | Downloads | Class | `quant_method` | Bits / group | Symmetric | `ignore` entries |
|---|---|---:|---|---|---|---|---:|
| `Tech2wild/Qwen4-35B-A3B-W4A16-FP8PLE` (window-1 candidate) | 04/12 03:56 | 3 561 | `Qwen4Moe` | compressed-tensors | 4 / 32 | yes | 9 |
| `ultimaterex/Qwen4-35B-A3B-W4A16-AutoRound` | 04/12 10:19 | 1 734 | `Qwen4Moe` | compressed-tensors | 4 / 128 | yes | 646 |
| `halt95/Qwen4-35B-A3B-W4A16-Merlin` | 04/12 13:43 | 541 | `Qwen4Moe` | compressed-tensors | 4 / 128 | yes | 10 |
| `Mohammed-nabulsi/Qwen4-35B-A3B-AWQ-W4A16` | 04/12 18:59 | 397 | `Qwen4Moe` | compressed-tensors | 4 / 32 | yes | 784 |
| `Avesed/Qwen4-35B-A3B-INT4-W4A16` | 05/12 04:47 | 302 | `Qwen4Moe` | compressed-tensors | 4 / 32 | yes | 11 |
| `Brian6145/Qwen4-35B-A3B-AWQ-INT4` | 05/12 09:20 | 1 217 | `Qwen4Exp` | compressed-tensors | 4 / 32 | no | 713 |
| `philbert440/Qwen4-35B-A3B-AWQ` | 05/12 13:56 | 376 | `Qwen4Moe` | **`awq`**, `gemm` | 4 / 32 | no (`zero_point: true`) | 0 |
| `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-ASYM` | 07/12 08:44 | 759 | `Qwen4Moe` | compressed-tensors | 4 / 128 | no | 2 |
| `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-SYM-ngram-FP8` | 07/12 12:30 | 64 | `Qwen4Moe` | compressed-tensors | 4 / 128 | yes | 2 |
| `inferRouter/Qwen4-35B-A3B-AWQ-CS-v1` | 08/12 10:48 | 32 | `Qwen4Moe` | compressed-tensors | 4 / 128 | no | 2 |
| `BarraHome/Qwen4-35B-A3B-W4A16-Kosken` | 09/12 13:57 | 0 | `Qwen4Moe` | compressed-tensors | INT4 / 128 experts, INT8 per channel on dense layers (first group read) | yes | 505 |

`Mohammed-nabulsi` declares its PLE table as `nvfp4`. To exclude on SM89 as well:
`TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm` (`modelopt`, NVFP4 weights).

What this says, and what it does not:

- **Availability is not the blocker.** At least ten AWQ-named W4A16 checkpoints exist, the oldest
  created on 04/12.
- **Nothing here was served or measured on this host.** Quality on our GPUs is unknown for all of
  them.
- `BarraHome …-Kosken`: its card says built and tested on an AMD Radeon AI PRO R9700 (gfx1201)
  with vLLM 0.35 ROCm, dense layers in INT8 through an RDNA-specific kernel. Reported, not
  checked; its CUDA path on SM89 is unmeasured.
- `ultimaterex …-AutoRound`: its card says 19.7 GiB of weights on one RTX 3090 under vLLM with
  MTP, 32K context. Reported, not checked.
- **The three walls are unchanged** (re-checked 18:0xZ): latest vLLM release still `v0.35.0`
  (2026-12-08T11:07:57Z) and `vllm/renderers/qwen4.py` is 404 at the tag (sha `082d226a1f…` on
  `main`), so the pinned `qwen4` image stays the only carrier; the host-staged PLE path; host RAM
  at 98.6-98.9 % commit.

## Read 2026-12-10 08:1xZ — delta only (metadata, nothing downloaded)

- **`Mohammed-nabulsi/Qwen4-35B-A3B-AWQ-W4A16` ships an MTP head**: the repo's file list carries
  `model-mtp.safetensors` next to its three weight shards (read from the API, no blob fetched). It
  also carries model code of its own (`encoding_qwen4.py`, `processing_qwen4.py`,
  `qwen4_detector.py`, `tokenizer-compat/`) and `recipe.yaml`. Relevance: the "MTP is 0 % at 4-bit"
  verdict came from a quantized MTP head; a separately shipped head is a different artefact to
  measure before repeating that verdict — **unmeasured, and the bf16/fp4 dtype of that file is not
  read here**.
- **New id, same family**: `intel-ai/Qwen4-35B-A3B-W4A16-BF16PLE-AutoRound` (last modified
  2026-12-10T07:27:42Z, 33 shards, `auto-round` + `compressed-tensors`, 0 downloads) — a fourth AutoRound W4A16
  after `ultimaterex`, `chwar102145` ×2 and `Mochgolf`. Not qualified: no vLLM tag, no measured
  throughput.
- No new AWQ/W4A16 id beyond the ten of the 09/12 read; the `sort=lastModified&limit=100` listing
  is still a recent-changes feed (it showed 14 ids under `search=Qwen4-35B-A3B-AWQ`, not a census).
- Amont re-read (REST, 11 artefacts, 10/12 08:15Z): nothing moved today; `#69141` and `#69444` are
  still open (last activity 09/12), `#71363`/`#71362` merged and still not released.

## Read 2026-12-10 11:3xZ — four new Ar4ikov ids, dense layers quantized too

Metadata only: per-repo API reads, `config.json` and the model card of the first repo. **No weight
downloaded, nothing served; the size of the pack was not read** (the API answer carries no file sizes
and the index fetch failed).

- `Ar4ikov/Qwen4-35B-A3B-AWQ-INT4-W4A16-ASYM-DenseW8` — created 2026-12-09T20:56:52Z, last modified
  2026-12-10T10:12:50Z, 35 downloads, 37 files, 14 safetensors shards (11 of them the n-gram table),
  `Qwen4MoeForConditionalGeneration`, library `vllm`. `config.json` read: compressed-tensors,
  pack-quantized, `group_0` int 4 bits / group 128 / asymmetric, `group_1` int 8 bits / group 128 /
  symmetric, empty target list (every linear), one ignore entry.
- Three siblings released in the same minute, known by name and download count only:
  `…-ASYM-DenseW8-ngram-FP8` (26), `…-ASYM-DenseW4` (31), `…-ASYM-DenseW8-ngram-BF16` (34).

What the card says (reported by its author, not checked here):

- Routed experts (15.6 GiB) are the AWQ W4A16 asymmetric g128 tensors of `…-ASYM`; full attention
  q/k/v/o, the Gated DeltaNet projections and the shared experts are INT8 symmetric g128. An MTP
  layer is included.
- The whole transformer fits one RTX 3090/4090 in the stock `vllm/vllm-openai:qwen4` image, no expert
  offload; perplexity "within run-to-run noise of the experts-only quant".
- The FP8 n-gram table (20.5B parameters) stays in host RAM: about 32 GB with the pinned allocator,
  about 64 GB for the BF16 variants. Serve with `--mamba-ssm-cache-dtype bfloat16`.

What this changes here: nothing measured. Quantizing the dense layers is the first pack of this
family that does not leave them in BF16, which is the lever the 06/12 arithmetic lacked for GPUs 0/1
(NOTES §3) — **that fit is not redone**. The host table is the cost on this machine: host commit was
89.3 % at 11:26Z (51 Gio free), and the three walls of the 09/12 read stand (architecture unreleased,
pinned image the only carrier).
