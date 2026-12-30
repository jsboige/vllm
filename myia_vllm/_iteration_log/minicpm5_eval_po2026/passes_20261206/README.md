# Passes of the frozen 91-item bench on po-2026 (06/12) — verdict tables

Verdict-only exports of the eight passes behind the quality tables of `../NOTES.md` and of
`harness_synergy_po2026/NOTES.md`: po-2025's frozen bench `mech_bench_v3b_20261203.py`
(sha256 `5f165ea4f5f06df3e04d6403aac8a4d80c8bd86684047448791e4132de5bdc1c`), profile
`sense_fleet` (thinking on, T=1.0, top_p 0.95, top_k 20), all on the same card (RTX 3080 Ti
Laptop, 16 384 MiB). Published on 29/12 so that another seat can pair its own passes against
them without a private loan: issue `jsboige/vllm` #583 asks for `bench_headroom.py --mode pair`
readings of SenseNova against MiniCPM5 and Mellum.

## The eight files

| file | model | runtime | seed | score | code | tools | fr | qa | niah | truncated | `max_tokens` |
| --- | --- | --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | --- |
| `minicpm5-llamacpp-s42.jsonl` | MiniCPM5-15B-A2.5B Q4_K_M | llama.cpp b12977 | 42 | 86 | 29/30 | 14/15 | 12/15 | 20/20 | 11/11 | f08 | 8 192 |
| `minicpm5-llamacpp-s43.jsonl` | MiniCPM5-15B-A2.5B Q4_K_M | llama.cpp b12977 | 43 | 85 | 29/30 | 13/15 | 12/15 | 20/20 | 11/11 | f07, f08 | 8 192 |
| `minicpm5-vllm-s42.jsonl` | MiniCPM5-15B-A2.5B AWQ | vLLM nightly | 42 | 86 | 28/30 | 14/15 | 13/15 | 20/20 | 11/11 | — | 16 384 |
| `minicpm5-vllm-s43.jsonl` | MiniCPM5-15B-A2.5B AWQ | vLLM nightly | 43 | 86 | 28/30 | 14/15 | 13/15 | 20/20 | 11/11 | c26 | 16 384 |
| `mellum-mw-s42.jsonl` | Mellum 2.1 12B AWQ | vLLM v0.23.0 | 42 | 84 | 30/30 | 12/15 | 13/15 | 20/20 | 9/11 | f11, n10 | 8 192 |
| `mellum-mw-s43.jsonl` | Mellum 2.1 12B AWQ | vLLM v0.23.0 | 43 | 83 | 30/30 | 11/15 | 12/15 | 19/20 | 11/11 | — | 8 192 |
| `mellum-mw-s44.jsonl` | Mellum 2.1 12B AWQ | vLLM v0.23.0 | 44 | 85 | 30/30 | 11/15 | 13/15 | 20/20 | 11/11 | — | 8 192 |
| `mellum-mw-s45.jsonl` | Mellum 2.1 12B AWQ | vLLM v0.23.0 | 45 | 82 | 28/30 | 12/15 | 12/15 | 20/20 | 10/11 | n10 | 8 192 |

Each file: a header line (`export`, `pass`, the pass's meta), 91 item lines (`id`, `section`,
`ok`, `finish`, `completion_tokens`, `prompt_tokens`, `seconds`, `reasoning_chars`), a summary
line. **No model text**: the final answers and the scorer details stay out of the repository.

## How to read them

```bash
python -I myia_vllm/scripts/testing/bench_headroom.py --mode pair  "A=<your pass>.jsonl" "B=myia_vllm/_iteration_log/minicpm5_eval_po2026/passes_20261206/minicpm5-vllm-s42.jsonl" ...
python -I myia_vllm/scripts/testing/bench_headroom.py --mode self  "A=.../minicpm5-vllm-s42.jsonl" "B=.../minicpm5-vllm-s43.jsonl" ...
```

A pass pairs only with passes of the **same instrument and profile**: same bench fingerprint,
item ids `c01…c30`, `t01…t15`, `f01…f15`, `q01…q20`, `n01…n11`. A run on another bench
(`bench16`, a 40-task pack) has no common ids and says nothing. `--mode gate` reads the final
answer text and does not work on these files; the full passes (with text, ≈ 36 KiB each) are
lent by the lane on request.

Re-read on the exports on 29/12, MiniCPM5 vLLM seed 42 against each Mellum pass: union 90 / 89 /
89 / 88, intersection 80 / 80 / 82 / 80 — the table of `harness_synergy_po2026/NOTES.md`.

## Three things the notes of 06/12 do not say

- **The two llama.cpp passes carry a drafter.** Their files are named `bench91-llamacpp-n2-*`,
  and the only server log of that route which holds the long prompts of the bench
  (`B-draft-n2.log`: 8 requests of ≥ 10 000 tokens, 2 582 lines) shows `draft-dspark … n_max=2`,
  `n_slots = 1, n_ctx_slot = 32768`. The log covers one pass; for the second the drafter state is
  read from the file name (SUPPOSÉ). The tables label them « llama.cpp ».
- **Budget**: the two vLLM passes ran at `max_tokens` 16 384, the six others at 8 192. No item
  passes only thanks to that surplus (checked item by item in `../NOTES.md`).
- **Four earlier Mellum passes are not here**: `mellum91-on8192-s42…45` (74 / 77 / 77 / 74, tools
  2 to 5 of 15) were played before the tool-turn middleware (PR #713) and are not the reference.

Exported with `myia_vllm/scripts/testing/bench_pass_export.py` from the full passes kept in the
lane's scratch; the tool drops the text and keeps the verdicts.
