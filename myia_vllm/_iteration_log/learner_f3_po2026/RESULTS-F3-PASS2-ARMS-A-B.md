# F3 pass 2 — arms A and B measured (Alpie Seed 9B, `Sudoku-01-Backtracking-Python`)

Played on 2026-12-29, arm A from 16:25:43Z to 16:25:50Z and arm B from 16:28:58Z to 16:29:02Z,
lane `myia-po-2026:vllm`, under `PREREGISTRATION-F3-PASS2.md` (commit `27e686d03f`, posted on #1030
as `8192154601` at 16:25:29Z, before the first call). Runner unchanged, sha256 `bb16bd86…`.
20 records: `F3-PASS2/alpie-pass2-armA.jsonl` (sha256 `37486d63…`), `F3-PASS2/alpie-pass2-armB.jsonl`
(`1d048968…`), summary `F3-PASS2/alpie-pass2-report.json`.

## Counters

| | arm A `alpie-free` | arm B `alpie-off` |
| --- | --- | --- |
| records | 10 | 10 |
| calls answered (HTTP 200) | 8 | 8 |
| calls refused (HTTP 400) | 2 (cell 30, both passes) | 2 (cell 30, both passes) |
| exact, strict rule — out of 10 records | 4 | 4 |
| exact, strict rule — out of 8 answered calls | 4 | 4 |
| exact, envelope rule | 4 | 4 |
| cut by `max_tokens` | 0 | 0 |
| cells exact on both passes | 2 and 13 | 2 and 13 |
| cells non-exact on both passes | 4 and 6 | 4 and 6 |
| stability: same answer at pass 1 and pass 2 | 4 of 4 answered cells | 4 of 4 |
| completion tokens per answered call (cells 2, 4, 6, 13) | 9, 26, 32, 22 | same |
| latency per answered call | 0.4–1.3 s | 0.3–0.6 s |
| prompt tokens (cells 2, 4, 6, 13) | 588, 777, 2 065, 4 042 | same |

**Arms A and B give the same eight answers, byte for byte.** On the trial service the default regime
writes no reasoning: 9 to 32 completion tokens per answer, and the usage carries no
`reasoning_tokens`. The arm « thinking as served » is therefore not a thinking arm. To measure
this learner thinking, the request has to ask for it; that is not registered here.

## Cell by cell

| cell | oracle | answer of the learner (both passes, both arms) | reading |
| --- | --- | --- | --- |
| 2 | `Imports OK : time, typing, numpy` | the same | exact |
| 4 | `Dossier Puzzles: Puzzles`, then the list of six files | `Dossier Puzzles: Puzzles`, then `['easy.txt', 'medium.txt', 'hard.txt']` | not exact (line ratio 0.5): the file names are invented; the listing depends on the folder and is not in the notebook |
| 6 | the test grid (9 lines), then `Cases vides: 36` | the output of cell 4, with other invented names | not exact (0.0): the learner answers with another cell's output |
| 13 | `Puzzles faciles chargés: 10`, `Puzzles difficiles chargés: 11` | the same | exact |
| 30 | `Nombre de solutions: 0` | refused: `exceed_context_size_error`, « request (9881 tokens) exceeds the available context size (8192 tokens) » | not asked |

## Readings under the registered rules

- **R1 (arm A)**: 4 exact answers out of 10 records, 4 out of 8 answered calls → « reads it in
  part » on this notebook. Two cells of four are exact and stable; the two others are not, for
  reasons that are not about the notebook (below).
- **R2 (arm B)**: 4 out of 10 under the 300-token cap of pass 1 — nothing was cut, since this
  learner writes 9 to 32 tokens here. Pass 1 (Voltron-1.1-mini, reasoning not cut, same cap): 0
  out of 10, all cut at 300. The two readings do not isolate the cap: learner, rendering and
  engine all differ.
- **R3**: 4 of 4 answered cells identical between the two passes, in each arm.
- **R4, R5, R6** (the control): not played; arm C is registered for c211.

## What the pass says about the instrument

1. **The trial service has 8 192 tokens of context per slot.** Its process runs `-c 32768 -np 4`
   (read on the process after the refusal). The pin of the pre-registration named `-c 32768`
   alone: incomplete. A prompt of 9 881 tokens (cell 30) is refused. Amendment A1 below.
2. **The prompt carries no cell boundary.** The learner has to count blocks to find « cell 6 »,
   and answered with the output of cell 4. The traces of pass 1 show the same search (« We need
   to figure out what cell 6 refers to ») before the cut. F3 measures two things at once: finding
   the cell and predicting its output. For a pass 3: explicit cell markers, under a new
   pre-registration, both renderings on the same cells.
3. **Some cells cannot be read from the notebook.** Cell 4 lists a folder; cell 13 counts the
   lines of a file. A wrong answer there says nothing about the clarity of the notebook. For a
   pass 3: tag these cells « depends on the environment » before asking.
4. **A prompt pinned by sha256 without its builder is not replayable from another seat** (7 680
   renderings tried against pass 1, none matches): the builder goes into the repository.

## Amendment A1 (written 2026-12-29T16:35Z, before the calls it allows)

- **Measured**: the two calls of cell 30, in each arm, were refused by the trial service (HTTP
  400: 9 881 prompt tokens against 8 192 per slot). A failure of the instrument, not an answer of
  the learner.
- **Change**: cell 30 is asked again on a second loopback instance of the same GGUF (sha256
  `6395c97d…`) with one slot of 32 768 tokens — `-ngl 99 -c 32768 -np 1 --jinja --host 127.0.0.1
  --port 5031`, no `--reasoning-format`, so the template defaults stay those of the trial
  service — with the same prompt (sha256 `2872b6dc…`) and the same arm settings: 2 passes × 2
  arms = 4 calls. The four refused records stay in the files. No other cell is asked again.
- **Unchanged**: the object, the equality rules, the stop conditions. One launch of the instance,
  stopped after the calls; the trial service `:5027` is not touched.
- **Reading**: arms A and B are read on their answered calls, cell 30 included once answered; the
  reading above (4 of 8) stays written as the first reading. A second refusal is recorded, not
  retried.
- **Runner**: the arm variants and the runner's new sha256 are pinned by the commit that
  implements them, before the launch.
- **Window**: cycle c211 (tir of 29/12 17:25Z). Dated end unchanged: the tir of 30/12 19:25Z.

### Amendment A1 — launcher (written 2026-12-29T17:50Z, before the calls it allows)

- **Runner**: `myia_vllm/_iteration_log/learner_f3_po2026/scripts/f3_pass2.py`, sha256 (LF)
  `0d8ea8abcdb8908f20abedbdcfc90c37258d103280633a6ae1f64c56b79adb88`, 37 312 bytes. The previous
  pin `bb16bd86…` was re-checked on the committed file before the edit. The diff adds two arm
  variants, one control arm, a `--cells` filter, a key loader and a `/tokenize` pre-count; the
  objects, the equality rule, the readings and the record fields of pass 2 are unchanged (a
  record gains `response_model`). The pin `a9fb7d7a…` (commit `b515ab283f`) was replaced before
  any call by a wall budget for the single-slot arms raised from 300 s to 1 200 s (A) and 600 s
  (B): two passes of up to 4 096 tokens on one card. The pin `680552ab…` (commit `85782aad83`)
  was replaced before any arm C call, after a refused start (HTTP 404, no call made): the hub
  URL carries no `/v1` (the runner appends `/v1/models` and `/v1/chat/completions`), and the
  prompt count is read on the engine itself, at `/tokenize` on its own port (200 without a key,
  model `qwen4-35b-a3b`) because the hub has no `/tokenize` route (404). A1 ran under the
  680552ab… pin; its two outputs are those of that launch.
- **Arm variants** (same GGUF, same template defaults): `alpie-free-1slot` = A on `127.0.0.1:5031`,
  max_tokens 4 096, no thinking setting; `alpie-off-1slot` = B on the same URL, max_tokens 300,
  `enable_thinking=False`. Outputs `F3-PASS2/alpie-pass2-a1-armA.jsonl` and
  `F3-PASS2/alpie-pass2-a1-armB.jsonl`. `--cells 30` keeps cell 30 only.
- **Instance**: one `llama-server.exe` of build 13526 from `alpie-seed/llama-b13526-cuda/` on
  `127.0.0.1:5031` (`-ngl 99 -c 32768 -np 1 --jinja -a alpie-seed-q4`), key given by
  `--api-key-file` on the existing seat key file; loopback only; stopped by its own pid after
  the calls; `:5027` (pid 8432) is not touched.
- **Arm C** (`control-muse`, the F7 control): Muse Glimmer 1.5 30B as served, on the hub (the
  seat's route `F3_HUB_URL`, an address of the private network kept on the seat; no `/v1`), alias
  `swift-1.5-27b`, key read in process from the sk-agent config entry `qwen3.6-35b-a3b` (the
  engine's own port answers `/health` 200 but `/v1/models` 401 with this seat's keys: no engine
  key here). max_tokens 8 192, thinking as served (`reasoning_effort` default medium). Output
  `F3-PASS2/muse-pass2-armC.jsonl`. Before each cell the prompt is counted on the engine's
  `/tokenize` (route `F3_MUSE_TOKENIZE_URL`, the engine's own port; model `qwen4-35b-a3b`, the
  name it serves);
  a cell whose count is ≥ 8 000 tokens, or that cannot be counted, is not asked and is listed
  in `meta.skipped_prompt_tokens`. A wall guard of 60 min stops the loop; it is a guard, not a
  reading. Announced on workspace-vllm before the calls; the capacity gate must not be red.

## Amendment A1 — results (played 2026-12-29, 17:51:39Z → 17:52:38Z)

- **Instance**: pid 43268 on `127.0.0.1:5031`, launched 17:49:31Z, listening before 17:50Z,
  stopped after the two arms by its own pid; GPU 7 107 → 13 307 → 7 092 MiB; seat Available
  minimum 9.04 GiB (sampler); `:5027` (pid 8432) untouched. Runner pin `680552ab…` (commit
  `85782aad83`).
- **Records** (`alpie-pass2-a1-armA.jsonl`, `alpie-pass2-a1-armB.jsonl`): 4 calls, 4 answered,
  HTTP 200, `finish_reason` stop, `response_model` `alpie-seed-q4`, prompts 9 879 (A) and 9 881
  (B) tokens — the 2 tokens are the rendered `enable_thinking=False` hint.

| arm | pass | out tokens | reasoning chars | latency | exact | answer |
|---|---|---|---|---|---|---|
| A free | 1 | 896 | 3 114 | 16.94 s | no | « Je ne peux pas exécuter ce notebook… » |
| A free | 2 | 896 | 3 114 | 13.16 s | no | same text |
| B off | 1 | 7 | 0 | 0.51 s | **yes** | `Nombre de solutions: 0` |
| B off | 2 | 7 | 0 | 0.21 s | **yes** | same |

- **Counters of pass 2 with A1** (12 records per arm: 10 + 2): A 10 answered, 2 refused, exact 4
  → **4/10**, envelope 4, cut 0, stability 5/5; B 10 answered, 2 refused, exact 6 → **6/10**,
  envelope 6, cut 0, stability 5/5. Cell 30 counts once answered.
- **R1** (arm A, exact / 10): 4/10 → « reads it in part ». **R2** (arm B, under the 300 cap):
  6/10 — the instrument of pass 1 is no longer below the small learner. **R3**: A 5/5, B 5/5.
- **Finding — the template default**: on the fresh one-slot instance the free arm wrote 3 114
  characters of reasoning and declined to predict, while the off arm answered exactly in 7
  tokens. On the trial service `:5027` the same arm A wrote no reasoning in 8 answered calls
  (pass 2: A and B byte-identical there). Same binary, same GGUF, same request body: the cause
  is not established (one slot of 32 768 against four of 8 192, or a server-side default).
  « The default regime writes no reasoning » is therefore measured on `:5027` only. For a pass 3:
  set thinking explicitly per arm, and read the served default at `/props` before asking.

## Arm C — the F7 control (played 2026-12-29, 17:54:30Z → 17:59:47Z)

- **Route**: the hub (seat route `F3_HUB_URL`), alias `swift-1.5-27b` (`response_model`
  `swift-1.5-27b`); runner pin `0d8ea8ab…` (commit `28d8481551`); `[INFO]` posted on
  workspace-vllm before the calls; capacity gate green before the launch (1-2 running, 0
  waiting, 17:51:42Z and ≈17:53Z); seat Available minimum 14.22 GiB, max commit 76.46 %.
- **Prompt counts** on the engine `/tokenize` (`qwen4-35b-a3b`): 2 → 496, 4 → 669, 6 → 1 809,
  13 → 3 665, **30 → 9 057, not asked** (rule ≥ 8 000 tokens), as registered.
- **Calls** (`muse-pass2-armC.jsonl`): 8 records, 8 answered HTTP 200, `finish_reason` stop,
  state final, cut 0, no refusal. `tokens_in` 13 278, `tokens_out` 10 136 (`reasoning_content`
  2 092 to 6 802 characters per call; the hub reports no `reasoning_tokens`), latencies 12.6 to
  73.0 s, 316.1 s in all.

| cell | pass 1 | pass 2 | exact |
| --- | --- | --- | --- |
| 2 | `Imports OK : time, typing, numpy` | same | both |
| 4 | `Imports OK : time, typing, numpy` (the output of cell 2) | « ATTENTION: Dossier Puzzles non trouvé… » | neither |
| 6 | the grid, identical to the oracle | the grid with `0` in place of `.` on three cells of the first line (ratio 0.923) | pass 1 only |
| 13 | exact | exact | both |
| 30 | not asked (9 057 prompt tokens) | not asked | — |

## Readings of pass 2, complete

- **R1** (arm A, exact / 10): 4/10 → « reads it in part ».
- **R2** (arm B, under the 300 cap): 6/10.
- **R3**: stability A 5/5, B 5/5; control 2 of 4 cells (cell 6 changed between the passes).
- **R4** (the control, exact / 10): **5 exact of 8 records asked**; 2 cells exact on both
  passes (2, 13), 1 on one pass only (6), 1 on neither (4). The bar (8/10) is **not reached**;
  it could not be even if cell 30 had answered both passes (ceiling 7/10). Per the
  pre-registration: the exact-match rule is declared **too brittle for a long run** and changes
  only by a new pre-registration.
- **R5** (first discriminant): **cell 4 = « defect »** (small learner non-exact on both passes,
  in A and in B; control non-exact on both passes too: it answered with the output of cell 2,
  then with an invented error). Cells 2 and 13: the small learner is exact, nothing to ask.
  Cell 6: the small learner is non-exact on both passes, the control exact at pass 1 only: neither
  « question to pose » (the control must be exact on both passes) nor « defect »; to re-ask.
  Cell 30: control not asked, not classifiable (small learner: A non-exact on both passes under
  A1, B exact on both passes under A1). Count: **1 defect, 0 question to pose**, 1 unresolved,
  1 not classifiable.
- **R6** (tokens and seconds per question, per arm — first line of the forecast table):

| arm | answered | prompt tok. | completion tok. | seconds | per cell, 2 passes: out tokens / seconds |
|---|---|---|---|---|---|
| A `alpie-free` (`:5027`, then A1 `:5031`) | 10 | 34 702 | 1 970 | 36.6 | 2: 18 / 1.1 · 4: 52 / 1.3 · 6: 64 / 2.3 · 13: 44 / 1.8 · 30: 1 792 / 30.1 |
| B `alpie-off` (`:5027`, then A1 `:5031`) | 10 | 34 706 | 192 | 4.5 | 2: 18 / 0.9 · 4: 52 / 1.0 · 6: 64 / 1.0 · 13: 44 / 0.8 · 30: 14 / 0.7 |
| C `control-muse` (hub) | 8 | 13 278 | 10 136 | 316.1 | 2: 1 059 / 85.6 · 4: 2 667 / 67.1 · 6: 3 784 / 89.4 · 13: 2 626 / 74.0 · 30: not asked |

## Publication correction (2026-12-30T20:38Z)

- **What was wrong**: the two routes of arm C — the hub and the engine's own port — are addresses
  of the private network. On 29/12 they were written in the runner, in this document and in the
  record of arm C (review of the PR, 30/12 16:27Z).
- **What changes**: the runner reads them from the environment, else from a file of the seat
  (`F3_HUB_URL`, `F3_MUSE_TOKENIZE_URL`), refuses the arm before any call when one is missing,
  and writes the name of the route in a record (`$F3_HUB_URL`). This document and the record of
  arm C now carry those names. The loopback addresses of arms A and B stay: they are the same on
  every host. `selftest` refuses any private-network address in the files of the bench.
- **What does not change**: the pre-registration (it named neither address), the 32 records of
  the five arms, the three reports, the scoring. The runs of 29/12 were made under the runner pins
  named above (`680552ab…`, `0d8ea8ab…`); those commits stay in the history of the branch, with
  the addresses as written that day: the history is not rewritten.
- **Checked after the correction**: `selftest` passes; with the record and this document still
  carrying the addresses it refused and named their six lines (20:33Z); the three reports
  replayed from the records are equal to those committed; `play` run on a transport that answers
  in process (no call) writes `$F3_HUB_URL`. The seat file holds the two routes of the pinned
  runner of 29/12, read and compared in process. **No model was called for this correction.**

Lane: myia-po-2026:vllm
