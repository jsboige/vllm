# Pre-registration F3-pass2: learner n° 2 (Alpie Seed 9B) and the F7 control on `Sudoku-01-Backtracking-Python`

Registered at 2026-12-29T16:25Z, lane `myia-po-2026:vllm`, before any model call of pass 2. The
comment that carries it is posted on `jsboige/vllm` #1030 before the first call. It keeps the
object of the pre-registration of pass 1 (`8176686065`, po-2028) — notebook, cells, question,
oracle rule, equality rule — and registers what pass 1 left to each lane: its learner and its call
settings (« passe 2, chacun son banc local contre le même blob, sans échange de clés »).

## Object (that of pass 1)

| item | value |
| --- | --- |
| notebook | `MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb` (jsboige/CoursIA), git blob `504337b6514e84fd346f34dd003208991126718c`; still the blob of `main` at `174719c26b4f` (29/12 15:20Z) |
| cells | the five candidates of pass 1, found again by the same scripted rule read on this seat: **2, 4, 6, 13, 30** |
| oracle | this seat's own fresh execution, twice: `nbclient`, a new `python3` kernel per run, cells 0 to 30 in order, cwd = the notebook's folder, `Puzzles/` taken from CoursIA `main` at commit `174719c26b4f` (seven files there, six `.txt`); 14.3 s and 13.2 s |
| oracle result | the two runs are equal on the five cells, none withdrawn; **equal to the oracle pass 1 published**, on the five cells; the stored output differs on cell 4 only (the three `Sudoku_gen_*.txt` came after the capture) — the finding of pass 1 |
| question | the wording of pass 1, after the text of the notebook up to the target cell, code cells without their stored outputs |

**The prompts are not those of pass 1.** Pass 1 published one sha256 per prompt, not its builder.
7 680 renderings (cell forms × separators × joins of the question) were tried locally against its
five sha256: none matches (0/5). The rendering registered here: markdown and raw cells as stored,
code cells in a `python` fence, a blank line between cells, a blank line before the question.
Sizes 1 311 / 1 992 / 6 138 / 13 590 / 34 611 characters; sha256 in `F3-PASS2/prompts.sha256`;
`play` refuses a prompt that differs from that list. Consequence: token counts are not comparable
to those of pass 1.

## Arms

| arm | learner | endpoint | thinking | `max_tokens` | calls |
| --- | --- | --- | --- | --- | --- |
| A `alpie-free` (primary) | Alpie Seed 9B Q4_K_M, llama.cpp build 13526 | `http://127.0.0.1:5027`, the trial service, loopback | as served | 4 096 | 5 cells × 2 passes |
| B `alpie-off` | same | same | cut: `chat_template_kwargs: {"enable_thinking": false}` | 300, the budget of pass 1 | 5 cells × 2 passes |
| C `control` (F7) | Muse Glimmer 1.5 30B, served name `muse-glimmer-15-30b` — the alias `swift-1.5-27b` has been this model since 21/12 | ai-01 `:5002`, the fleet's engine | as served (`reasoning_effort` medium) | 8 192 | 5 cells × 2 passes; a cell whose prompt counts 8 000 tokens or more on the engine's tokenizer (`/tokenize`) is not asked to the control |

Order: arm A in one launch (pass 1, then pass 2; cells 2, 4, 6, 13, 30), then arm B in one launch.
One call in flight, `temperature: 0`, no tools, no retry. The model name sent is the id the
endpoint serves. Keys are read in process and never written.

## Answer and equality

- **Answer retained**: `content`. If the engine leaves a complete `<think>…</think>` block in
  `content`, the block is removed; `reasoning_content` stays on the seat (the record keeps its
  length and its sha256). A block opened and never closed = no final answer: not exact, counted
  « without a final answer ».
- **Exact** (the rule of pass 1): equal after normalisation — line ends in `\n`, end-of-line spaces
  removed, leading and trailing empty lines removed; nothing else.
- **Envelope** (added here, the same for every arm, a second column): exact, or equal once a
  Markdown fence around the whole answer is removed, or equal once an indentation common to all
  its lines is removed.
- **Line ratio**: oracle lines found in the answer, each answer line used once, divided by the
  number of oracle lines; strict.
- Per record: the keys of pass 1 plus `arm`, `status`, `at`, `finish_reason`, `answer_state`,
  `match_envelope`, `cached_tokens`, `reasoning_tokens`, `reasoning_chars`, `reasoning_sha256`.

## Stop conditions

Seat Available memory below 4 GiB before the first call: the arm is deferred, no call. Below
1.5 GiB before a call, or wall budget passed (A: 25 min, B: 10 min): the arm stops, the records
already written stay. HTTP status other than 200: the call is recorded « failed », counted
non-exact, not retried. One launch per arm and no relaunch in the cycle; a stopped arm is reported
as it is. The trial service `:5027` is only called: nothing is started or stopped on the seat.

## Readings (written before the calls)

| # | reading | rule |
| --- | --- | --- |
| R1 | the learner, arm A | exact answers / 10. On this notebook: « reads it » at 8 or more, « reads it in part » at 4–7, « does not read it » at 3 or less |
| R2 | the instrument of pass 1, arm B | exact answers / 10 under pass 1's 300-token cap, reasoning cut |
| R3 | stability | cells of five whose two passes give the same answer, per arm |
| R4 | the control, arm C | exact answers / 10. **Bar of the instrument**: 8 or more out of 10; below, the exact-match rule is declared too brittle for a long run and changes only by a new pre-registration |
| R5 | first discriminant (only once arm C is played) | per cell: « question to pose » = the small learner is non-exact on both passes and the control is exact on both; « defect » = the control is non-exact on both passes too |
| R6 | forecast (#1030, metric 4) | tokens and seconds per question, per arm: the first line of the forecast table |

## What pass 2 does not claim

No accessibility grade for the notebook: one notebook, five cells, and « un échec du petit est une
question à poser, pas un verdict ». Arms A and B are not a bench of the model: no promotion of the
seat model follows from them.

## Windows

Arms A and B: in the cycle of the 29/12 15:25Z tir (c210), once this text is posted. Arm C: from
c211 (17:25Z tir) at the earliest, after an `[INFO]` on `workspace-vllm` (calls to the fleet's
engine), if the capacity gate is not red; its launcher is added by an amendment that pins the
runner's new sha256, the settings above unchanged. Dated end: the tir of 30/12 19:25Z; an arm
still unplayed there is declared « not played » on #1030, before the deadline of `8170225269`
(30/12 21:00Z).

## Pins

`scripts/f3_pass2.py` sha256 `bb16bd8659e9ce98cf08ee10907137f90e0e669d6f21257934578d6191cf658f` ·
`F3-PASS2/oracle.json` `6764ad2acca0e9e9abe1869bc9afd2fa284c04aca914b294fa77375e86a9bd17` ·
`F3-PASS2/prompts.sha256` `0ce24f7db7646e6fd8209f1a9fc511b846998867597e10b5a792a30f4e49363b` ·
`alpie_seed-text-q4_k_m.gguf` sha256 `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7`
(5 629 111 232 bytes) · llama-server build 13526, pid 8432 since 28/12 01:26:43Z, `-c 32768
--jinja`, no `--reasoning-format`.

Lane: myia-po-2026:vllm
