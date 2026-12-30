# Pre-registration 7: Alpie Seed Q4_K_M on the frozen 91-item bench, on the ruler of MiniCPM5 and Mellum (po-2026)

Registered at 2026-12-29T03:55Z (seat clock `date -u` read at 03:46:59Z, pins hashed at 03:52:13Z),
lane `myia-po-2026:vllm`, before any model call of this pass. It follows pre-registrations 3 to 6
(PR #944 / #945, #947 / #948, #949 / #950, #953): on the frozen 40-task pack, Alpie Seed Q4_K_M scores
33/40 against 20/40 for Mellum as served, 8/8 simple tool calls on both arms.

## Why this pass

The 40-task pack is this seat's own instrument. The fleet's common ruler is po-2025's frozen
91-item bench (`mech_bench_v3b_20261203.py`), profile `sense_fleet`, on which MiniCPM5 scored
85.5 and Mellum 83.5 on 06/12 — and on which **Alpie Seed, the model in seven-day trial on this
seat since 26/12, has never been run**. So « 33/40 » and « 85.5/91 » cannot be put side by side,
and po-2025's thread on the batched model (`jsboige/vllm` #583, comments of 28/12 21:22Z) asks
for passes that pair against SenseNova. This pass puts Alpie Seed on that ruler, with the same
instrument, the same profile and the same serving shape as the MiniCPM5 llama.cpp passes.

**It decides no adoption**: the trial runs until 02/01 under the user's answer to Q-P2026-10.

## References (read again on 29/12 from the pass files of 06/12)

| pass | runtime | serving | seed | score | code | tools | fr | qa | niah | truncated | wall |
| --- | --- | --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | --- |
| MiniCPM5 | llama.cpp b12977 | 1 slot × 32 768, DSpark `n_max 2` | 42 | **86** | 29/30 | 14/15 | 12/15 | 20/20 | 11/11 | f08 | 9.3 min |
| MiniCPM5 | llama.cpp b12977 | 1 slot × 32 768, DSpark `n_max 2` | 43 | **85** | 29/30 | 13/15 | 12/15 | 20/20 | 11/11 | f07, f08 | 8.9 min |
| MiniCPM5 | vLLM nightly, AWQ | 8 seqs, 32 K | 42 | **86** | 28/30 | 14/15 | 13/15 | 20/20 | 11/11 | — | 4.1 min |
| MiniCPM5 | vLLM nightly, AWQ | 8 seqs, 32 K | 43 | **86** | 28/30 | 14/15 | 13/15 | 20/20 | 11/11 | c26 | 5.0 min |
| Mellum | vLLM v0.23.0 | tool-turn middleware (PR #713) | 42 / 43 / 44 / 45 | **84 / 83 / 85 / 82** | 30/30 ×3, 28/30 | 12 / 11 / 11 / 12 | 13 / 12 / 13 / 12 | 20 / 19 / 20 / 20 | 9 / 11 / 11 / 10 | — | 4.2–5.7 min |

Two facts read in the files that the notes of 06/12 do not carry: the two llama.cpp passes are
named `bench91-llamacpp-n2-s42/43`, and the only server log of that route holding the long
prompts of the bench (`B-draft-n2.log`: 8 requests of ≥ 10 000 tokens, 2 582 lines) shows
`draft-dspark … n_max=2`, `n_slots = 1, n_ctx_slot = 32768`. The log covers one pass; the
drafter state of the second is read from its file name (SUPPOSÉ). The two vLLM passes ran at
the bench default `max_tokens` 16 384, the others at 8 192.

## Objects (pinned, hashed at 03:52:13Z; a size or sha256 mismatch stops the pass)

| Object | Pin |
| --- | --- |
| Alpie Seed GGUF | the file served by the trial, `C:\Production\vllm-po2026\alpie-seed\alpie_seed-text-q4_k_m.gguf` (`169Pi/Alpie_Seed_GGUF`, rev `e6a11c80…`), 5 629 111 232 bytes, sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` — same file as passes 1, 3 and 6 |
| llama-server | build 13526, commit `d2413cefa` (`1.2.0-dev`), `C:\Production\vllm-po2026\alpie-seed\llama-b13526-cuda\llama-server.exe` — the build of the trial service |
| Bench | `mech_bench_v3b_20261203.py`, 74 283 bytes, sha256 `5f165ea4f5f06df3e04d6403aac8a4d80c8bd86684047448791e4132de5bdc1c`, run unmodified |
| Wrapper | `scripts/bench91_wrap.py` of this folder, 1 015 bytes, sha256 `b3b14e8a1457793023bd69064966dcb0f2b4954b6678b833d20673571564d0c2` — the wrapper of the 06/12 passes (same hash as the scratch copy): checks the bench fingerprint, adds no profile |
| Runner | `scripts/bench91_alpie.ps1`, 6 407 bytes, sha256 `8426c155b55bd8017b5cd1726542a3d5246f34ad8153be77be2dc86ff96c3aea` |

Card (03:48:26Z): RTX 3080 Ti Laptop, 16 384 MiB, 7 175 used / 8 999 free with the trial service up;
host commit charge 72.8 %, 17.56 GiB of RAM free, D: 359.81 GiB free, port 5031 free.

## The arm

A **second** llama-server instance: `-ngl 99 -c 32768 -np 1 --jinja --host 127.0.0.1 --port 5031
-a alpie-seed-q4 --reasoning-format deepseek` — loopback only, no key, one slot of 32 768 tokens,
the slot shape of the MiniCPM5 llama.cpp passes, no drafter. **The trial service on `:5027`
(pid 8432) is neither stopped nor touched**: there is no cut to announce.

Through the wrapper, unmodified: `--profile sense_fleet` (thinking on, T=1.0, top_p 0.95, top_k 20),
`--sections code,tools,fr,qa,niah --seed 42` then `--seed 43`, `--max-tokens 8192`,
`--niah-max-tokens 4096 --workers 4 --budget-minutes 25`. One call before them: the bench's own
smoke (`--limit 1`, one `qa` item), read for `reasoning_chars` (thinking came through) and a
`content` free of `<think>`.

The runner stops its own instance in a `finally` block and prints each step with its UTC time.

## Limits written in advance

- Calls: 1 smoke + 2 × 91 = **183 local calls** to a 9B model on this seat. No external model API,
  no hub call, no judge model, no call to the prod engine.
- Downloads: none. No new build, no other quant, no other model.
- Time: ≤ 25 min per pass by the bench's own budget, ≤ 60 min for the whole; a pass stopped by the
  budget is read with its `skipped` count and is « not readable » at 5 skipped or more.
- Disk: three result files under the lane's scratch (`.tmp/alpie91/`, under 200 KiB each).
- Host: before each pass, commit charge < 96 % and ≥ 1.5 GiB of RAM free, else the runner stops.
- Not touched: the trial service, the Mellum container (stopped), any other port, any disk space
  that is not this lane's scratch.

## Stop conditions

1. The instance does not answer `/health` 200 within 240 s (load failure, out of memory) → the
   runner stops it, the pass is « window not opened », no other flags and no substitute build.
2. Commit charge ≥ 96 % or RAM free < 1.5 GiB before a pass → that pass is not played, written.
3. The trial service on `:5027` stops answering → the runner's instance is stopped at once and the
   lane's launcher restarts the service; the pass is « stopped », not read.

## Reading rule (fixed before the first call)

- Per pass: ok/91, by section, truncated, skipped, failed calls, wall, completion tokens.
- Let M be the mean of the two passes and T the mean of their `tools` scores. A pass with one
  failed call or five skipped items or more is « not readable »; with one pass unreadable, M and T
  are those of the other pass and it is said.
  - M ≥ 84.2 and T ≥ 13 → « clears po-2025's re-opening bar on the common ruler, at the level of
    MiniCPM5 and Mellum »;
  - M ≥ 84.2 and T < 13 → « clears on text, not on tools »;
  - 80 ≤ M < 84.2 → « below both references on the same ruler »;
  - M < 80 → « far below both references on the same ruler ».
- Pair readings, descriptive and with no threshold: `bench_headroom.py --mode pair`, Alpie seed 42
  against each MiniCPM5 pass and each Mellum pass — oracle union, intersection, items only one
  model gets right, items both miss. `--mode self` over the two Alpie passes.
- Token cost, descriptive: completion tokens per passed item, against the same quotient of the
  references.
- A measure not obtained (stop condition, unreadable pass) is « not measured » and never counts as
  passing. The result goes to `NOTES.md` (« Pass 7 »), to `jsboige/vllm` #583 and to the seat's
  dashboard. **This pass decides no adoption.**

## Not measured here

Thinking off (the trial service's default), more than one call in flight, the 131 K context,
the vision tower, behaviour over hours, token efficiency on real `nb_coder` grains, any other
candidate.
