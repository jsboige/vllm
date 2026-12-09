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
