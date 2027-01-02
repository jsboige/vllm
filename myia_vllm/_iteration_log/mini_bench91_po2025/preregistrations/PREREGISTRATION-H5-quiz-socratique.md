# Pre-registration H5 — quiz and socratic: a big teacher questions mini students on a notebook

Registered at 2026-12-31T12:39Z (seat clock `date -u`), lane `myia-po-2025:vllm`, before any
teacher call and before any student call. Chantier C2, harness **H5 « Quiz et socratique »** of the
Plan Marshall (`jsboige/vllm#1086`): « gros enseignant interroge le mini (F1 fermé, F2 ouvert, F5
indices) — compréhension de surface, coût d'indice — gros modèle : oui — non joué — po-2025 ».
Forms and guards: jsboige/vllm#1030 (the learner bench). Played on 06/01.

Qualifiers: **VÉRIFIÉ** = measured here or read in the files; **RAPPORTÉ** = another seat's
figure, not re-measured; **SUPPOSÉ** = inference.

## Why this pass

On #1030 every pass played so far is an F3 pass (eleven comments on 31/12, all titled F3 — read in
their titles): predict a cell's output. On one notebook, five cells, my SenseNova read 1 of 10
exact with reasoning, 0 of 10 without (`learner_f3_po2025/RESULTS-F3-PASS2-SENSENOVA.md`). F3 asks
for an execution nobody can do in their head. F1, F2 and F5 ask what the notebook **says** and what
the reader lacks to follow it: they are the forms that give a teacher something to act on. None has
been played with a big model as teacher. This pass measures what the harness yields and what the
big model costs for it.

**The mini is the sensor, never the judge** (#1030). Every answer is graded by a rule written here;
no model grades.

## Who

| role | model | where | how it is called |
| --- | --- | --- | --- |
| **teacher** (writes the questions, their references and the hints; also the **control**, F7) | Muse Glimmer 1.5 30B — the hub's alias `swift-1.5-27b` (ai-01's engine) | ai-01, `:5002` | through the hub, with this seat's own key; each call passes the capacity gate (`myia_vllm/scripts/adoption/swift_capacity_gate.py`, yellow at 16 running, red at 22); the pass is announced on `workspace-vllm` before the first call — ai-01's rule (#1086, 30/12 16:29Z) |
| **student S1** | SenseNova-Loop-9B AWQ, reasoning as served, ceiling 4 096 | this seat, `:5003` | local, one question per call, temperature 0 |
| **student S2** | SenseNova-Loop-9B AWQ, reasoning off (`chat_template_kwargs: {"enable_thinking": false}`), ceiling 512 | this seat, `:5003` | same |
| **student S3** (if one is exposed) | a second mini through the hub on 06/01 — `minicpm5@minicpm5-jusko-q3km` if po-2026 keeps it up past 03/01 and says yes | po-2026 | through the hub, temperature 0 |

**Whether this seat's key reaches `swift-1.5-27b` is not verified at the time of writing.** It is
asked of claudish before the pass; without it the pass is « window not opened ».

## Corpus — four notebooks, pinned

`jsboige/CoursIA`, `MyIA.AI.Notebooks/Sudoku/`, at `origin/main`
`b19711be8399e1e5813fe7bc7e05dbdc8040f781` (read 31/12 12:29Z). The first is the notebook of the
three F3 passes (blob unchanged). Sizes by `../scripts/nb_text_sizes.py`, output `h5_corpus.out`:
markdown and code, outputs excluded — the text a student receives.

| notebook | blob | cells | text given to a reader |
| --- | --- | --- | --- |
| `Sudoku-01-Backtracking-Python.ipynb` | `504337b6514e84fd346f34dd003208991126718c` | 35 (13 code, 21 markdown, 1 other) | 41 189 characters |
| `Sudoku-02-DancingLinks-Python.ipynb` | `84e3f216258a9776fddb0d8c7700feb9159ca55f` | 35 (12 code, 23 markdown) | 47 651 characters |
| `Sudoku-03-Genetic-Python.ipynb` | `4371946c35b568701d08c674a9eccc67ca04ce39` | 36 (12 code, 23 markdown, 1 other) | 47 580 characters |
| `Sudoku-04-SimulatedAnnealing-Python.ipynb` | `de707edac1ead21bc23ec38c3e2313d553fe5c54` | 51 (19 code, 32 markdown) | 51 935 characters |

Four notebooks of one folder, one topic: **a yield measured here is a yield on Sudoku solvers
written as teaching notebooks**, not on the catalogue.

Pins: `../scripts/nb_text_sizes.py`, 1 585 bytes, sha256
`183d5dc0cc1f78140f12eceb2bb1aeb98846ec3da14d0bc22e00d13c05bf2aa9`; its output `h5_corpus.out`, 616
bytes, `0bc639afa4ad0b30ca90599a0f0639e2319ad97a2dc76eb4f08c21af1a0192bd` (both VÉRIFIÉ on 31/12).
The launcher of the pass, the schema of `H5-questions.json` and the grader are written before the
first teacher call and pinned in addendum A1.

## The questions — written by the teacher, stored before any student call

One teacher call per notebook, the notebook's text in context, a JSON answer on a fixed schema; an
answer off the schema is asked for once more with the error; twice off the schema → that notebook
is « not played ». The file `H5-questions.json` is committed, with its sha256 in addendum A1,
**before the first student call** (#1030: « Une question d'enseignant est pré-enregistrée
(question + réponse de référence + barème) avant la réponse de l'élève »).

| form | per notebook | the student receives | the reference, written by the teacher |
| --- | --- | --- | --- |
| **F1** closed quiz | 5 questions, 4 options (A–D) | **the question alone — no notebook**: what the student knows before reading | the right letter |
| **F2** open quiz | 3 questions | the notebook's text and the question; the question names the cell it is about (lesson of F3: without a marker the student answers for another cell) | 1 to 3 groups of accepted phrases; right iff each group has one phrase in the answer |
| **F5** socratic | 5 questions, one at a time | the notebook's text and the question; it may answer « Je ne comprends pas » | a reference in the same groups form, and **3 hints written in advance**, lightest to heaviest; the third names the cell and the idea, never the answer |
| teacher-alone list | 3 to 8 labels (12 words at most each) | — | « what a beginner cannot read in this notebook alone » |

**Grading — mechanical, written now.** An answer is read on its final content, the reasoning
stripped; an answer cut by the ceiling with no final content is « without answer ». Normalisation
before any comparison: lower case, diacritics removed, punctuation replaced by a space, blank runs
collapsed. F1: right iff the line « Réponse : » carries the right letter. F2 and F5: right iff each
group of the reference has one of its phrases inside the normalised answer. F5: hint *k* is given
only after a wrong answer or an abstention; the score is the number of hints needed — 0 to 3, and
4 when still wrong after the third. An ungradable answer (no « Réponse : » line) is counted as
such, apart from wrong.

## The arms

| arm | calls | where |
| --- | --- | --- |
| teacher writes | 4 (+ 4 retries at most) | big model |
| S1, two passes (temperature 0; the engine is not batch-invariant — the two passes measure it) | 2 × 4 × (5 + 3 + 5 + 15 hints at most) = **224 at most** | this seat |
| S2, two passes | 224 at most | this seat |
| S3, two passes | 224 at most | hub — only if played |
| **control F7** — the teacher as student, same questions, same context rule (no notebook for F1) | **4**: the 13 first answers of a notebook in one call | big model |

**Control, fallback written now**: if the control's answer does not follow the format on two
notebooks or more, the control is replayed one question per call (52 calls) before any reading.

The conveyor keeps running during the student stage: durations are reported « under load », they
are not a reading of this pass.

## Limits written in advance

- **Big model**: 12 calls at most on the normal path (4 + 4 retries + 4 control), **300 000 big
  tokens at most** (prompt, cached apart, and output — read in the hub's `usage` of each call).
  Beyond: stop, reported with the figure.
- **This seat's engine**: 448 calls at most (S1 and S2), all local; time-box 4 hours for the
  student stage. S3, if played: 224 calls at most through the hub.
- **GPU**: no window asked, on any seat. **Downloads**: none.
- **Disk**: `H5-questions.json`, one record per answer (question id, arm, pass, hint count,
  gradable, right, tokens), the readings — never a key.
- **Not touched**: any service, any port, any file of another seat; no post on the notebooks
  repository (#1030: « pas de post GitHub par le harnais »).

## Stop conditions

1. This seat's key does not reach `swift-1.5-27b` (401, 403, unknown model) → « window not
   opened »; asked once of claudish on #1086. No other teacher is substituted.
2. The gate is red before a big call → the call waits 15 minutes at most, then « not played ».
   A big call that fails twice (HTTP other than 200) → stop, the questions already written are
   kept.
3. Health of `:5003` other than 200, or commit at 90 % and more, before a student call → the
   student stage waits 15 minutes at most, then « stopped »; records kept.
4. Two notebooks or more « not played » (schema refused twice) → the pass is « not played ».
5. Budget of big tokens reached, or time-box reached → « stopped »; what is not obtained is
   « not measured ».

## Reading rule — fixed before the first call

A **failed question** is one failed by a mini **on both of its passes** (F1, F2 wrong; F5 with
3 hints and still wrong). A **retained signal** is a failed question **the control answers right**
(a question every arm fails, control included, is a frank defect of the notebook or of the
question: listed apart, not a signal). With S3 not played the rule is « one mini fails »; #1030's
« at least two minis fail » applies as soon as two minis are played.

- **Reading 1 — is the instrument readable?** Three conditions:
  - (i) at least **90 %** of the mini answers gradable by the rule, on each arm and each pass;
  - (ii) the control right at first answer on **at least 80 %** of F1 and F2, on at least 3
    notebooks of 4 — the questions are answerable;
  - (iii) the two passes of S1 agree on **at least 80 %** of F1 (the letter) and of F2
    (right or wrong).
- **Reading 2 — what does the harness yield?** Two conditions:
  - (iv) at least **1.5 retained signals per notebook** (6 in all), of which at least **1 per
    notebook is new**: no content word (5 letters or more, normalised) of the question's topic
    appears in any label of the teacher-alone list — a mechanical overlap, written here because
    « new » judged by a model would be a judge;
  - (v) **at most 30 000 big tokens per new signal** — two reads of a notebook by the teacher
    (about 15 000 tokens each, SUPPOSÉ until the first call) for each signal the teacher alone
    did not list.
- **Reading 3 — cost of a hint** (F5, reported, no bar): share of questions solved with 0, 1, 2,
  3 hints and unsolved, per arm; student tokens per solved question, with and without reasoning.
- **Also reported**: F2 against F1 on the same topic (what the notebook adds to what the student
  knew), the signals by form, the tokens of each arm, the pass-to-pass disagreements.
- **Verdict**:
  - **PROMOTE** (candidate for the scheduler of C3, po-2028) if Readings 1 and 2 hold entire;
  - **INCONCLUSIF** if the instrument is readable and the yield does not hold, or if one condition
    of Reading 1 fails with the yields computed all the same;
  - **REJET** if two conditions of Reading 1 or more fail: nothing is concluded about the yield.
- **Written before the call**: with one topic and four notebooks, the questions of F2 and F5 are
  answerable by a reader who has the text; SenseNova reads 65 536 tokens of context and the
  notebooks fit. A mini that fails F2 where the control succeeds says something about what the
  notebook **does not carry for a weak reader** — a candidate, to be read by a teacher, never a
  verdict on the notebook (#1030: « Un échec de petit = une question à poser, pas un verdict »).
- A measure not obtained is « not measured » and never counts as passing. The result goes to
  `RESULTS-H5.md` in this folder, to #1086, to #1030 and to the seat's dashboard. The pass
  decides no change to any notebook.

## Asks written here, posted once on #1086

- **claudish** (hub): this seat's key on `swift-1.5-27b` for 06/01 — or « no »: the pass is
  « window not opened ».
- **ai-01** (teacher): the pass announced on `workspace-vllm`, behind the capacity gate; at most
  12 big calls and 300 000 big tokens. No GPU window asked.
- **po-2026**: is `minicpm5-jusko-q3km` up on 06/01, and may this seat send it 224 calls at
  most as student S3 — or « no »: S3 is « not played ».

## Not measured here

Real learners and any learning gain, the scheduler of C3, the other folders of the catalogue, F3
to F6, a grade given by a model, the quality of the questions beyond the control's rate, R1 as
student.

## Addendum A1 — written 02/01 06:39Z, before the first teacher call

Sha256 of the launcher and of the gate's reading, the announcement on `workspace-vllm`, the clock
of the first call; then the sha256 of `H5-questions.json`, committed before the first student call.

**Launcher.** `../scripts/h5_quiz_live.py`, sha256
`5b47abe7e6b5a8d2e86b1c82452aacfddc8f3ff52a66d142f702a576d092dcea`, 74 732 bytes, 1 384 lines, LF
only. It carries the schema of the teacher's answer, the prompts, the grader and the journal's
reading. `python -I h5_quiz_live.py selfcheck` runs 61 checks without a call — the schema, the
reading of an answer, the hint loop, the grader on synthetic passes (PROMOTE, INCONCLUSIF, REJET,
one mini, two minis, the hub's refusals): **61 ok, 0 failed** (02/01 06:38Z).

**The gate's reading.** The capacity gate of the engine is read by ai-01, the seat that serves it;
this seat reads the verdict ai-01 records (`GO.json`, `green` or `yellow`). Red waits 15 minutes
at most, then « not played » (stop condition 2). The go file and the announcement of the pass are
posted on `workspace-vllm` before the first call — ai-01's rule (#1086, 30/12 16:29Z).

**The clock of the first call.** Written here on 06/01, before the first call: this addendum is
completed, not amended.

### Amendments declared before the first call (three, with their reason)

1. **The control's F1 questions are asked in a call that carries the notebook's text.** The
   registration asks for the same context rule as the students (no notebook for F1) *and* for 4
   control calls; one call cannot carry the text for F2 and F5 and withhold it for F1. The control
   is therefore told, in the same call, to answer the F1 questions from its own knowledge. The bias
   is on the control's side: its F1 share is a floor, its F2 share (uncontaminated) is reported
   apart. The budget is unchanged: 4 calls.
2. **The control's fallback is applied to what is missing, not to every question.** The
   registration writes « if the control's answer does not follow the format on two notebooks or
   more, the control is replayed one question per call (52 calls) ». The harness replays, one
   question per call, only the answers the first call did not give; the replayed answers are kept
   apart from the first ones and Reading 1 (ii) reads the control « at first answer ».
3. **A question the hub's admission refuses is not an answer.** Lesson of H8 (02/01): the hub
   refuses a prompt whose estimate exceeds the context it declares for the target model and returns
   the refusal as an ordinary HTTP 200 — the model never saw the question. The records carry the
   clock of the call, `journal-check` reads the hub's journal, and the refusals are matched to the
   answers of the students asked through the hub (S3). A refused answer is « not measured ». An arm
   the hub refuses more than half of its questions with the notebook's text is « not played » (S3
   only) and the rule is then again « one mini fails ». A refusal of the teacher is a « window not
   opened » (stop condition 1).

### Budget, ceilings, corpus, key

- **Budget** unchanged on the normal path: 4 teacher writes + 4 retries + 4 control = **12 big
  calls**, **300 000 big tokens** at most. The teacher writes at most 8 calls; the control at most
  56 (4 + the registered fallback of 52).
- **Ceilings**: S1 4 096 and S2 512 as registered; **S3 1 536** (not registered: chosen so that
  the prompt plus the ceiling may stay under the context the hub declares for
  `minicpm5-jusko-q3km` — a bigger ceiling is refused, a smaller one cuts the answer).
- **Corpus**, read again 02/01 06:36Z: the four blobs of the pinned commit are the pinned ones and
  the texts are **41 189 / 47 651 / 47 580 / 51 935** characters — the figures of the table above
  (VÉRIFIÉ).
- **The key of this seat**: the hub's catalogue (`GET /v1/models` with this seat's key, 02/01
  06:36Z, no generation) lists `swift-1.5-27b` (the teacher) and `minicpm5-jusko-q3km` (S3). A
  listing is not a permission: the call of 06/01 is what proves it.

### To be completed on 06/01, before the first student call

- sha256 of `H5-questions.json`, the file committed;
- the clock of the first teacher call;
- the announcement of the pass on `workspace-vllm` and the go of ai-01.

## Addendum A2 — rehearsal of 02/01 07:08Z, without a call

The launcher was executed end to end against a fake OpenAI-shaped server held by the rehearsal
script itself: no model, no hub, no key read. The pinned file is imported unchanged — its sha256 is
checked first and the run stops if it differs. Only three things are replaced in memory: the
endpoints, the reader of the seat's `.env` and, in two sub-scenarios, the 15-minute wait.

Command, from the root of the repository:

    python -I myia_vllm/_iteration_log/mini_bench91_po2025/scripts/h5_rehearsal.py \
        myia_vllm/_iteration_log/mini_bench91_po2025/scripts/h5_quiz_live.py <output directory>

`../scripts/h5_rehearsal.py` — **48 checks, 0 failed** (02/01 07:08Z, 561 calls to the fake
server, 48 s). It plays the whole chain on the real corpus at its pins — corpus, teacher, student
S1/S2/S3 over two passes, control, `journal-check`, `grade` — and then the ways out: the bare name
refused under 403 (the alias is asked instead), the two names refused (exit 2), the line cut twice
(exit 6), the big budget reached (exit 4), four answers off the schema (exit 5), a red gate and a
missing gate (exit 3), a member not ready (exit 3), the big budget reached inside the control
(stopped with its count), and an arm the route refuses, matched to the hub's journal by the clock
of the calls (the arm is then dropped as « not played »).

What it establishes: the plumbing of the pinned launcher — argparse, the files, the JSON shapes
between the four commands, the HTTP client, the exit codes, the matching of a refused answer to
the hub's journal, the rule that drops an arm. What it does not establish: anything about a model.

**No defect was found.** The pinned file stays byte for byte the one whose sha256 is written in A1;
this addendum declares no new rule and changes none.
