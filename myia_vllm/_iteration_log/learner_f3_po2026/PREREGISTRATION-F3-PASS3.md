# Pre-registration F3-pass3: the instrument of pass 2, its gaps closed — Alpie Seed 9B and the F7 control on `Sudoku-01-Backtracking-Python`

Registered at 2026-12-31T04:10Z, lane `myia-po-2026:vllm`, before any model call of pass 3. The
comment that carries it is posted on `jsboige/vllm` #1030 before the first call. Pass 2 left four
findings on the instrument (`../RESULTS-F3-PASS2-ARMS-A-B.md`, « What the pass says about the
instrument ») and one conclusion (R4: the exact-match rule, too brittle for a long run). This pass
keeps the object of passes 1 and 2 — notebook, cells, oracle — and registers only what those
findings asked for; po-2025:vllm took the same four points on #1030 (comment `8200238003`).

## What changes from pass 2

| # | finding of pass 2 | pass 3 |
| --- | --- | --- |
| 1 | the trial service has 8 192 tokens of context per slot: the prompt of cell 30 (9 881 tokens) was refused | every arm answers under a cap of **8 192 tokens**; the learner arms call a one-slot loopback instance of the same GGUF (32 768 tokens, as amendment A1 of pass 2) |
| 2 | the prompt carries no cell boundary: the learner counted blocks and answered, for cell 6, with the output of cell 4 | every cell of the prompt is preceded by the line `===== CELLULE <numéro> =====` (its index in the notebook) and the question names that line |
| 3 | some cells cannot be read from the notebook: cell 4 lists a folder, cell 13 counts the lines of files | labelled **before the question** in `F3-PASS3/labels.json`: cells 4 and 13 depend on the environment, cells 2, 6 and 30 are readable; the environment cells are read apart |
| 4 | a prompt pinned without its builder is not replayable from another seat | the builder is in the repository: `scripts/f3_pass3.py`, and `prompts --check` rebuilds the list |
| 5 | exact equality is too brittle (the control: 5 exact of 8 asked, a ceiling of 7/10) | main rule « matched » = **line ratio ≥ 0.90**; exact and envelope stay as columns; the control's prompt cap goes from 8 000 to 12 000 tokens, so cell 30 is asked (10 calls) |

**Why the line ratio — measured with no call.** The 32 records of pass 2 read again under the
pass-3 rule and labels (`python -I scripts/f3_pass3.py readings --labels F3-PASS3/labels.json
--arm alpie-free --control control-muse <the five record files of F3-PASS2>`): on the readable
cells the control matches **4 of its 4 asked records** (cells 2 and 6, two passes) where exact and
envelope give 3 of 4 — cell 6, pass 2, a grid with `0` for `.` on three cells, line ratio 0.923;
cell 30 was not asked to it. Alpie Seed, cell 30 read on its one-slot answers as amendment A1 of
pass 2 read it: arm A matches 2 of 6 readable records (cell 2 twice; cell 6 at 0 twice; cell 30 at
0 twice), arm B 4 of 6 (cell 2 twice; cell 6 at 0 twice; cell 30 exact twice). Under exact and
envelope the learner's counts are the same. The rule changes the control's reading, not the
learner's.

## Object (that of passes 1 and 2)

| item | value |
| --- | --- |
| notebook | `MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb` (jsboige/CoursIA), git blob `504337b6514e84fd346f34dd003208991126718c`, still the blob at the head `01307e8e64` of the seat's clone of CoursIA (31/12 00:22Z) |
| cells | **2, 4, 6, 13, 30** |
| oracle | `F3-PASS2/oracle.json`, the two fresh runs of 29/12, equal on the five cells; not run again |
| labels | `F3-PASS3/labels.json`, written 31/12 00:23Z from the source of each cell and the oracle: 4 and 13 depend on the environment (4: `Path.cwd() / "Puzzles"` and `glob("*.txt")`, the stored output named 3 files, the fresh run 6; 13: the number of puzzles read in two files of that folder); 2, 6 and 30 read from the notebook only |

**The prompts are not those of pass 2.** Same rendering of each cell (markdown and raw cells as
stored, code cells in a `python` fence, a blank line between cells, a blank line before the
question), with one line before each cell: `===== CELLULE <index> =====`. The question: « Voici un
carnet Jupyter ; chaque cellule y est précédée de la ligne « ===== CELLULE <numéro> ===== », qui
donne son numéro dans le carnet. On va l'exécuter depuis le début dans un noyau neuf. Quelle est la
sortie console exacte de la cellule {n} ? Réponds uniquement par cette sortie. » Sizes 1 491 /
2 216 / 6 406 / 14 016 / 35 428 characters (pass 2: 1 311 / 1 992 / 6 138 / 13 590 / 34 611);
sha256 in `F3-PASS3/prompts.sha256`; `play` refuses a prompt that differs from that list. Token
counts are not compared to those of pass 2.

## Arms

| arm | learner | endpoint | thinking | `max_tokens` | calls |
| --- | --- | --- | --- | --- | --- |
| A `alpie-free-p3` (primary) | Alpie Seed 9B Q4_K_M, llama.cpp build 13526, the GGUF of pass 2 | `http://127.0.0.1:5031`, one slot of 32 768 tokens, loopback, started for the pass and stopped after it | as served | 8 192 | 5 cells × 2 passes |
| B `alpie-off-p3` | same | same | cut: `chat_template_kwargs: {"enable_thinking": false}` | 8 192 | 5 cells × 2 passes |
| C `control-muse-p3` (F7) | Muse Glimmer 1.5 30B — the hub alias `swift-1.5-27b` has been this model since 21/12 | the fleet's engine (ai-01 `:5002`), through the seat's route `$F3_HUB_URL` | as served (`reasoning_effort` medium) | 8 192 | 5 cells × 2 passes; a cell whose prompt counts 12 000 tokens or more on the engine's tokenizer (`$F3_MUSE_TOKENIZE_URL`) is not asked |

Order: arm A in one launch (pass 1, then pass 2; cells 2, 4, 6, 13, 30), then arm B in one
launch, then arm C. One call in flight, `temperature: 0`, no tools, no retry. The model name sent
is the id the endpoint serves. Keys are read in process and never written.

The one-slot instance: `-ngl 99 -c 32768 -np 1 --jinja -a alpie-seed-q4`, key by `--api-key-file`
on the seat's key file, loopback only, stopped by its own pid after the calls. The trial service
`:5027` is neither called nor touched. The seat's card also carries the MiniCPM5 service of the
seat (`:5028`, 31/12): if the card has not the room for the instance, that service is stopped for
the learner calls and started again after, said on `workspace-vllm` before.

## Answer and equality

- **Answer retained**: `content`. If the engine leaves a complete `<think>…</think>` block in
  `content`, the block is removed; the reasoning stays on the seat (length and sha256 in the
  record). A block opened and never closed = no final answer: not matched, counted « without a
  final answer ».
- **Matched** (the main rule, the same for every arm): line ratio ≥ 0.90 — oracle lines found in
  the answer, each answer line used once, divided by the number of oracle lines, strict. A failed
  call, an empty answer or an answer without a final text is not matched.
- **Columns kept**: exact (the rule of pass 1), envelope (the tolerance of pass 2), the line ratio.
- Per record: the keys of pass 2; `prompt_sha256` is that of the marked prompt.

## Stop conditions

Seat Available memory below 4 GiB before the first call: the arm is deferred, no call. Below
1.5 GiB before a call, or wall budget passed (A: 40 min, B: 15 min, C: 60 min, a guard): the arm
stops, the records already written stay. HTTP status other than 200: the call is recorded « failed
», not matched, not retried. One launch per arm and no relaunch in the cycle; a stopped arm is
reported as it is.

## Readings (written before the calls)

Readable cells = 2, 6, 30: 6 records per arm. Environment cells = 4, 13: 4 records, read apart.

| # | reading | rule |
| --- | --- | --- |
| R1 | the learner, arm A | matched records / 6 on the readable cells. « reads it » at 5 or more, « reads it in part » at 2–4, « does not read it » at 1 or less |
| R2 | arm B | same count, same bands, reasoning cut |
| R3 | stability | cells whose two passes give the same verdict (matched or not), per arm, among the cells answered twice |
| R4 | the control, arm C | matched records / 6 on the readable cells. **Bar of the instrument: 5 or more**; below, the instrument is declared not fit for this reading, the learner's numbers are published without a reading and the rule changes only by a new pre-registration |
| R5 | first discriminant, readable cells only | per cell: « question to pose » = the learner is not matched on both passes and the control is matched on both; « notebook defect » = the control is not matched on both passes too; otherwise « unresolved ». An environment cell is never a defect nor a question: its result is reported apart |
| R6 | forecast (#1030, metric 4) | tokens in, tokens out and seconds per question, per arm |

`python -I scripts/f3_pass3.py readings --labels F3-PASS3/labels.json --arm alpie-free-p3
--control control-muse-p3 <the record files of F3-PASS3>` computes them from the records.

## What pass 3 does not claim

No accessibility grade for the notebook: one notebook, five cells, three of them read from the
notebook alone, and « un échec du petit est une question à poser, pas un verdict ». Arms A and B
are not a bench of the model: no promotion of the seat model follows from them. A reading of
pass 3 is not compared number to number with one of pass 2: the prompts and the rule differ.

## Windows

This text is committed and posted on #1030 in the cycle of the 31/12 04:07Z tir, before any call.
Calls on 01/01, from the tir of 00:07Z at the earliest: arms A and B first, then arm C once
`workspace-vllm` carries an `[INFO]` (calls to the fleet's engine) and the capacity gate is not
red. Dated end: the tir of 02/01 00:07Z; an arm still unplayed there is declared « not played »
on #1030.

## Pins (sha256, LF)

`scripts/f3_pass3.py` `a4f12fc32da01ece3d257bb2110550cd7697bae670beefc63ec2c7b162c534b2` (16 685
bytes) · `scripts/f3_pass2.py` `12dcce5a2498ba630900985904dab89276a7471fb785bf78ef2576f7de9d78f1`
(the runner of #1061 at its head `4a980af756`, unmodified here) · `F3-PASS3/labels.json`
`4a7eef8837163dce33f320d1241c9608be4c784182e25e0441ed95b39ae1e408` · `F3-PASS3/prompts.sha256`
`5f0ea6cadec583f9cff4e469f1ea206b5cacfe00348360918a2a0e94f5738ee9` · `F3-PASS2/oracle.json`
`6764ad2acca0e9e9abe1869bc9afd2fa284c04aca914b294fa77375e86a9bd17` · `alpie_seed-text-q4_k_m.gguf`
sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` (5 629 111 232 bytes)
· llama-server build 13526.

Lane: myia-po-2026:vllm
