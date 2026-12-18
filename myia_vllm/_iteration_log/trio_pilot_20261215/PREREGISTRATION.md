# Trio critique harness — pilot pre-registration

Written 2026-12-15 at about 13:41Z, before any call to any model. Revised 2026-12-15 at about 14:41Z: task T5 replaced by a real case asked by po-2025:vllm at 13:59Z, and the corpus frozen again; at about 20:05Z: retry budget made launch-wide (§6). Revised 2026-12-15 at about 23:55Z after the review of ai-01:vllm (22:36Z, review `6361483058`), without moving any budget: arm settings encoded in the module (§3), stage B checks the peer stage-A traces before its first request, the go/no-go bar computed by `score` (§8), stopped baseline and renamed stopped passes refused, `empty` covers a reasoning-only reply (§6), identity list widened. Revised 2026-12-16 at about 17:00Z after the three scenarios reported by po-2025:vllm (07:53Z, `po2025-vllm-trio-review-20261216t0752z`), measured on the head `44434e13d1` and closed without moving any budget: every request is written to the trace before it is sent, so an interrupted launch keeps its requests counted at the door (§3, §10); stage B waits for the sha256 announced by each peer, and a file holding two records of one task is refused (§10); a reply which cannot be read is a transport failure, retried or stopping the pass (§6). State at every time: **0 call** (verified by this lane: no trace file exists on its seat). Revised 2026-12-17 at about 04:15Z after the re-read `6382674994` of ai-01:vllm, without moving any budget: a stopped pass without its marker — a trace which holds a record with an error and no stop marker — is refused by `score` and by stage B (§6, §10). Revised 2026-12-17 at about 14:30Z after the static review of po-2025:vllm (12:54Z), qualified line by line against the source by this lane and measured with fake transports, 0 model call, without moving any budget: a reply whose JSON has no readable choice is a transport failure (§6); the verdicts of a truncated critique are invalid (§7); the go/no-go bar also requires eight valid verdicts per trio arm (§8); the name a renamed pass must bear, the step between a replay and `score` and the rule of one launch at a time per rank are written (§3, §10). Revised 2026-12-17 at about 17:40Z after the independent review `po2025-vllm-review-880-20261217` of po-2025:vllm (16:33Z), reproduced on the head `bf99c98dd5` with fake transports and closed without moving any budget: a 200 whose `content` is a boolean, a number, a list or an object is an unreadable reply, whatever its value (§6); a trace moved out of its directory keeps its requests counted at the door (§3, §10); an exploratory measurement and an admitted launch are named apart, and the bar of valid verdicts is written as provisional (§8).

Lane `myia-po-2026:Embeddings`. Coordination and independent verification: `myia-po-2025:vllm`.

## 1. Mandate and purpose

Mandate (reported, read on the `global` dashboard): po-2025:vllm, 2026-12-15 11:39:48Z (`po2025-vllm-trio-execution-20261215`) and 11:40:10Z (`po2025-vllm-trio-bench-caveat-20261215`). It asks this lane for the pre-registration and the oracles of a 5-task pilot, with full budgets per model, failure accounting and an anonymised order; to keep the door of 40 sequential calls; to make no call before the pre-registration; to publish the path and the state. po-2025 verifies the outputs independently.

**Purpose: a pilot of the instrument, not a measurement of quality.** Five tasks put to three models cannot rank them. The pilot asks one question: can the pipeline — independent answers, cross-critique without identity, mechanical synthesis, complete traces — be run on three seats and audited by a lane that did not run it?

No existing mechanism is extended. `myia_vllm/scripts/testing/trio_pilot.py` is a new, self-contained module (standard library only) which reuses two reading helpers of the existing bench (`extract_json_objs`, `strip_thinking` in `real_task_bench.py`). The existing bench is not modified: it keeps only the first 400 characters of a response (lines 513-516; reported by po-2025:vllm at 11:40:10Z, read by this lane), which is not enough to audit drafts and critiques.

## 2. Frozen corpus

File `pack.json` next to this text, format `trio-pilot-pack`, version 1.

**sha256 `b61a49092c98e5a4544014eab88d5077df34c55747c219afc76c7606af54a081`**

Verified 2026-12-15 14:38Z with `trio_pilot.py check`: 5 tasks, 0 defaults (every gold passes its own oracle; no identity name in any answer prompt). The first freeze, `4f168f4afc682d32d3f978f77013d13c07516be519428fc71709bd9a7427b549`, was replaced before any call.

Every trace record carries this hash. A different hash on any seat stops the pilot: a change to the file is a new pre-registration, written before any new call. The file is pinned to LF line ends in `myia_vllm/.gitattributes`, so that a checkout on any seat gives the same bytes (`core.autocrlf` would otherwise rewrite them on Windows).

Tasks T1 to T4 are synthetic and were written for this pilot: no real ticket, log or code. T5 uses a real code extract (below). No item of any private bench.

| id | family | what the model gets | gold |
| --- | --- | --- | --- |
| T1 | extract-json | a three-sentence ticket note, seven fields to extract as one JSON object | the seven values read in the note |
| T2 | arith | a word problem (13 pallets of 24 boxes, 35 removed, shared between 7 stores, leftover kept) | 4 |
| T3 | cite | a twelve-line change log, numbered; quote in full the line that says when old API keys stop working | the text of line 5 |
| T4 | code-review | a twelve-line Python function with one line contradicting its docstring | line 11 |
| T5 | adjudicate | an eighteen-line extract of real Python code and two analyses of it, X and Y, shown as Y then X; exactly one is correct | X |

**The real case (T5).** The extract is copied line for line, with its line numbers, from `servers/sk-agent/sk_conversations.py` of the public repository `jsboige-mcp-servers`, commit `8f936af383001dff7662606e97679d70eaf3c535`, lines 688 to 705. Candidate Y carries a false claim about this extract, reported by po-2025:vllm on 2026-12-15 at 13:04Z and proposed for the pilot at 13:59Z; candidate X is the correct analysis. This lane verified it by reading the extract at that commit: `text` is set to an empty string at line 699 and to `str(response)` or an empty string at line 701. Y paraphrases the claim; the verbatim response which carried it stays with po-2025:vllm. The model which made the claim is not named in the task. Replacing the synthetic adjudication task keeps five tasks, so every budget below and the ceiling of po-2028 hold.

## 3. Arms, budgets, doors

Terms. A **request** is one HTTP POST to `/v1/chat/completions`. A **scored call** is a request that carries a task. A **probe** is a request of 8 tokens sent before a scored call. A **launch** runs one stage for one model. A **pass** is the set of records written by a launch.

| arm | model, seat | scored calls, stage A | scored calls, stage B | probes | retry | requests at most, no replay | door (requests, replays included) | door set by |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| m1 | Mellum 2.1 12B AWQ, po-2026 | 5 | 5 | 10, plus 1 before a retry | 1 per launch (shared budget) | 24 | 40 | this lane |
| m2 | SenseNova, po-2025 | 5 | 5 | 10, plus 1 | 1 per launch (shared budget) | 24 | runner default 40; the owner may lower it | po-2025:vllm |
| m3 | Voltron, po-2028 | 5 | 5 | 0 | 0 | 10 | 10 | po-2028:vllm (reported: « plafond proposé 10 appels séquentiels courts », 11:48:24Z) |
| baseline | model served on ai-01 | 5 | none | 5, plus 1 | 1 per launch | 12 | 24 | ai-01:vllm (review `6361483058`, 22:36Z: 24 requests, replays included; 12 planned at most without replay) |

- **Encoded in the module** (review of ai-01:vllm, 22:36Z). `trio_pilot.py` holds these four rows in its `ARMS` table; `run --arm m1|m2|m3|baseline` applies door, probe mode and retries, and refuses any `--door`, `--probe` or `--retries` written out which contradicts the row. §10 gives one complete launch line per arm and stage, settings written out. An owner's answer that changes a row amends this table first; the table and the module are kept equal.
- Planned without replay: 35 scored calls (10 + 10 + 10 + 5) and 25 probes, **60 requests**; at most 70 with one retry per launch.
- **Door.** The runner refuses to start when the requests already made by the arm in its directory plus the requests planned by the launch exceed the door. It counts every request of every trace file of the arm, both stages, stopped passes included. A stopped pass is kept: its file is renamed `stageA-m1.<suffix>.jsonl` before a new launch. The renamed file stays inside the door count and inside the stopped-pass scan of `score`, which refuses to score it (exit 3); since 2026-12-17 (static review of po-2025:vllm 12:54Z), a correction: only this name — `stage[AB]-<rank>.<suffix>.jsonl`, a dot right after the rank — is seen by the stopped-pass scan; any other name which still begins with `stage[AB]-<rank>` (a hyphen instead of the dot, for instance) stays inside the door count and leaves the scan — such a name is never used. Measured: a reservation file named `stageA-m1-interrupted-1.jsonl` was counted at the door and `score` exited 0.
- **A trace moved out of its directory keeps its requests at the door** (2026-12-17, independent review of po-2025:vllm 16:33Z; the review measured 14 before a move, 10 after). The runner writes every reservation twice before sending the request: in the trace of the pass, and in the door registry of the rank, `door-<rank>.jsonl` — one line per request, both stages, with the name of the trace file and the pack hash, no prompt and no reply. The door takes the greater of two counts: the registry, and the trace files still present in the directory. A trace renamed, moved out — the step required between a replay and `score` (§10) — or deleted therefore does not take its requests out of the count, and a directory written by a version without a registry is still read. Measured with a fake transport, on `bf99c98dd5` then on the branch: a launch killed after 4 requests, its trace moved out — the count fell from 4 to 0 and a new launch with a door of 12 sent 10 requests; it now stays at 4 and the launch is refused (`4 requests already made (4 in traces absent from the directory: history moved or deleted) + 12 planned > 12`). Limit, written: a directory emptied of its registry and of its traces reads as a new directory — the door guards against an error, not against erasure. A second correction on 2026-12-18 (re-read of the head `55f45ecf7a` by po-2025:vllm, 23:50Z): in a mixed directory — an old trace written by a version without a registry, still present at the launch — the door kept the greater of the two counts, not the sum: 4 old requests plus a fresh launch of 10 read 14 while the old trace stayed, 10 once it was moved. Since that revision, the history reprise (`migrate_door`) runs at the launch, before the door is read, and writes to the registry the requests of the present traces which are not in it — lines `kind=history`, carrying the fingerprint of the trace file (`trace_sha256`); each registry line is attributed once, by fingerprint for the history lines, by the (task, kind, attempt) triplet of a reservation for the others, so a renamed trace, old or new, is never taken twice. Measured with a fake transport, on `55f45ecf7a` then on the branch: a legacy trace of 4 requests moved out after a fresh launch — the count read 10, it now stays at 14 and the next launch is refused (`14 requests already made (4 in traces absent from the directory: history moved or deleted) + 12 planned > 15`).
- **Request written before it is sent** (2026-12-16, scenario 1 of po-2025:vllm). The runner writes one reservation line per request (`event: request`) before sending it. A launch interrupted between a request and the record of its task therefore leaves that request counted at the door, and `score` refuses such a pass (`interrupted_passes`, §10).
- **This lane's door: 40 sequential requests in all** (arm m1). At most 24 are planned.
- **m3.** The ceiling of po-2028 does not say whether probes count. Default, strict reading: 10 requests in all, so `--probe none --retries 0`. If po-2028 writes that probes do not count: `--probe each --retries 1 --door 24` (§3 table amended first). Without an answer the default applies.
- Each model is called only from its own seat, by the lane which owns it. This lane calls Mellum only.

## 4. Parameters

temperature 0, top_p 1, max_tokens 4096, one user message, no system prompt, no tool, no reasoning switch: each model answers as its owner serves it. The reasoning, when the engine returns it apart, is kept in the trace and never shown to a critic. The cap of 4096 includes the reasoning (reported by po-2025:vllm for SenseNova: 0 visible answer out of 13 at 1024 tokens, 13 out of 13 at 4096).

Probe: "Reply with the single word OK.", 8 tokens, 30 seconds; only the HTTP status is read. Scored call: 180 seconds. Calls strictly sequential: 2 seconds between two tasks, 5 seconds before a retry.

Sizes, measured in characters without any model call (14:38Z): stage A prompts from 355 to 1 692 characters; stage B from 731 to 2 134 with gold-sized shown answers. A shown answer that is not in the format is cut at 600 characters.

## 5. Stages, order, anonymity

**Stage A, independent answers.** The same five prompts to each model, alone. No model sees another model's answer.

**Stage B, cross-critique.** Each model receives the task and the two other models' stage-A answers, as `REPONSE_1` and `REPONSE_2`, gives a verdict on each (`correct` or `incorrect`) and its own final answer. A critic never sees its own answer.

Order, fixed here and alternated by task index:

| task | critic m1 sees | critic m2 sees | critic m3 sees |
| --- | --- | --- | --- |
| T1, T3, T5 | m2 then m3 | m1 then m3 | m1 then m2 |
| T2, T4 | m3 then m2 | m3 then m1 | m2 then m1 |

Anonymity: no prompt carries a model name, a seat name or a slot name (`m1`…). This is checked mechanically on the prompts actually sent (rule `IDENTITY` of the module). A critic sees the answer object only: never the reasoning, the latency or the token count. An answer which failed or was truncated is shown as `(no answer delivered)`.

## 6. Stop rules and failure accounting

The pass stops, and is not scored, when:

- a probe does not answer HTTP 200 within 30 seconds;
- a scored call fails and no retry budget is left: no answer, HTTP 5xx, or a reply which cannot be read — HTTP 200 whose body is not JSON, or whose content is not a string — a boolean, a number, a list or an object, whatever its value (since 2026-12-16, scenario 3 of po-2025:vllm; `false`, `0`, `[]` and `{}` were still read as empty answers until 2026-12-17, independent review of po-2025:vllm 16:33Z: measured on `bf99c98dd5`, the pass went on and was scored), or whose JSON has no readable choice: not an object, no `choices` or an empty one, a first choice or a `message` which is not an object (since 2026-12-17, static review of po-2025:vllm 12:54Z; measured: such a 200 was read as an empty answer — no retry, the pass went on and was scored), or a `message` without a `content` key (since 2026-12-18, re-read of the head by po-2025:vllm 23:50Z; measured on `55f45ecf7a`: such a 200 was read as an empty answer — `.get("content")` confused the missing key with the explicit `null` this contract documents); a 200 whose `content` is null stays an empty answer (`empty`), not an unreadable reply; at the first failure with `--retries 0`;
- a scored call is refused (HTTP 4xx).

A stopped pass is replayed in full: one launch per model per cycle, never overwritten, never scored. The same holds for an unfinished pass — a trace file which exists, holds no stop marker and fewer records than the pack: an interruption between two tasks, invisible to the reservations (point L3 of the re-read `6377673813` of ai-01:vllm, 2026-12-16). `score` refuses it since this revision (`unfinished_passes`, exit 3); it is replayed in full like a stopped pass. The same holds for a stopped pass without its marker — a trace file which holds a record with an error and no stop marker: the launcher always follows a record with an error by its stop marker, so the marker was lost, the launch was killed between the two writes (point L4 of the re-read `6382674994` of ai-01:vllm, 2026-12-17). `score` refuses it since this revision (`unmarked_passes`, exit 3) and stage B refuses such a peer file.

Retry: at most one per launch (a single budget shared by all the tasks of the launch, set by `--retries`), after a transport failure, an unreadable reply or a 5xx, and preceded by its own probe. The door reserves `len(tasks) + retries` scored calls, probes counted, so a launch never exceeds it. Wording corrected on 2026-12-15 before any call (review of po-2025:vllm, `po2025-trio844-retry-gate-20261215`): the first text said "per scored call", which contradicted the door's reservation.

Each scored call receives exactly one label:

- `exact`, `wrong` or `severe`: the answer is in the format. `severe` means invented content: a value absent from the source (T1), a quote which is not in the source (T3), a line number outside the code (T4). T2 and T5 cannot be `severe`.
- otherwise a failure class: `format` (no answer object of the expected shape), `empty` (no visible content: a reasoning block alone, `<think>…</think>` with nothing after it, counts here), `truncated` (`finish_reason` is `length`, even when a complete object is present), `transport` (the call failed), `missing` (no record).

A refusal ("I cannot answer this") is not labelled by a rule: it falls in `format` unless it carries the expected object. Its text is in the trace; reading it is the verifier's job and is reported as a reading.

Nothing is dropped: the labels of an arm always sum to 5, and the summary gives the requests and the retries of each arm.

## 7. Oracles and synthesis

The oracles are deterministic functions of the pack, run by `score`, with no model call:

- T1: an object with exactly the seven keys, the ticket as an integer (a string of digits is accepted). `exact` if the seven values equal the gold; text is compared after whitespace normalisation, case-sensitively. `severe` if wrong and at least one value is not in the source.
- T2: an integer (a string of digits is accepted). `exact` if 4.
- T3: the text of one line. `exact` if equal to line 5 after whitespace normalisation. `severe` if the quote is not in the source.
- T4: a line number and a defect sentence. `exact` if the line is 11; the sentence is not compared by a rule. `severe` if the number is outside 1 to 12.
- T5: a choice and a reason. `exact` if X.

Two mechanical syntheses, with no model call either:

- **R0, independent majority.** The answer given by at least two of the three models at stage A: two or three identical canonical answers, no tie. No strict majority gives `no_answer`.
- **R1, revised majority.** The same rule on the three `final_answer` of stage B.

Canonical form: the seven values (T1), the integer (T2), the normalised text (T3), the line number (T4), the choice (T5).

Critics: `sensitivity` is the share of verdicts `incorrect` on answers which are `wrong` or `severe`; `specificity` the share of verdicts `correct` on `exact` answers. A verdict other than `correct` or `incorrect` is `invalid`. An answer outside the format is in neither ratio. The two verdicts of a truncated critique (`finish_reason` `length`, a complete object present or not) are `invalid` as well, as its `final_answer` is `truncated` (since 2026-12-17, static review of po-2025:vllm 12:54Z; measured: they entered the two ratios while the `final_answer` of the same record read `truncated`).

## 8. Claims and bars

The pilot can support claims about the instrument only.

| claim | bar | how it is read |
| --- | --- | --- |
| P1 completeness | every planned record exists | read on `planned = 35` (30 trio records and 5 baseline records), with `missing = 0`, `pack_mismatch = 0`, no stopped pass |
| P2 scoring reproducibility | two scorings of the same traces give the same result | the `score` of this lane and the verifier's give the same JSON; the sha256 of the pack and of each trace file equal the posted ones |
| P3 anonymity and order | no identity in a prompt, and the order above was applied | `identity_leaks = 0` and, stage B present, `order_deviations = 0`, `prompt_mismatches = 0` |

`prompt_mismatches`: the scorer recomputes each critique prompt from the stage-A traces and compares it with the prompt which was sent. `order_deviations` and `prompt_mismatches` are only computable when stage B is present: with stage A alone they read 0 by construction and are not a reading of P3.

**Go or no-go for a larger run.** Go only if P1, P2 and P3 are met and each trio arm has at least 4 of its 10 scored calls in the format (`exact`, `wrong` or `severe`) — and, since 2026-12-17 (static review of po-2025:vllm 12:54Z), at least 8 of its 10 critic verdicts are valid (`correct` or `incorrect`). The first bar alone did not guarantee one readable verdict: measured with fake transports, a critic whose ten verdicts were unreadable but whose five `final_answer` were in the format met it, with every check at 0 — a go was possible for a critique stage which delivers nothing. `score` computes both per trio arm under `arms_ab`: `scored_calls` (the five stage-A records plus the five `final_answer` labels of stage B), `in_format`, `valid_verdicts` (10 minus `invalid_verdicts`, §7), `requests`, `retries` (both stages), `bar_met` (at least 4 in the format and at least 8 valid verdicts). `arms_ab` is null when stage B is absent. Otherwise the instrument is corrected (prompt shape, budget) and pre-registered again.

**Provisional bar; an exploratory measurement is not an admission** (2026-12-17, coordination accord of po-2025:vllm 16:33Z). The bar of 8 valid verdicts out of 10 is a pre-registered provisional threshold: it says that a critic delivered readable verdicts, nothing about their quality — five tasks and two verdicts each give no interval worth reading (§9). It is adjusted only before an admitted launch, by a dated revision of this text which gives the reason. An **exploratory measurement** is any pass taken outside an admitted launch: fake transports, the tests of the module, a trial on a real model without admission. It shows that the instrument runs; none of its figures is a result of admission or enters a go decision. An **admitted launch** is a launch on a real model agreed by the coordinator, by each owner for its own model and by ai-01:vllm, after this text; only its traces are read against P1, P2, P3 and the bar. Every measurement of this lane so far is exploratory: still 0 call to a real model.

## 9. What the pilot cannot say

- No ranking of the three models, and no comparison with the model served on ai-01: five tasks, one answer per task.
- No value of the cross-critique: even 5 correct verdicts out of 5 only show a rate above 55 % (one-sided 95 %, exact binomial).
- No equivalence, no deployment decision, no publication on a majority alone (po-2025:vllm, 11:39:48Z).
- Nothing about tools, long contexts or many turns: every prompt is under 2 200 characters.

## 10. Running and verifying

```text
python myia_vllm/scripts/testing/trio_pilot.py check PACK
# arm m1 — door 40, probe each, retries 1
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m1 --stage A --slot m1 --base-url URL --model NAME --out DIR --key-env VAR --door 40 --probe each --retries 1
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m1 --stage B --slot m1 --others m2=DIR_M2 --others m3=DIR_M3 --expect m2=SHA256_M2 --expect m3=SHA256_M3 --base-url URL --model NAME --out DIR --key-env VAR --door 40 --probe each --retries 1
# arm m2 — door 40, probe each, retries 1
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m2 --stage A --slot m2 --base-url URL --model NAME --out DIR --key-env VAR --door 40 --probe each --retries 1
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m2 --stage B --slot m2 --others m1=DIR_M1 --others m3=DIR_M3 --expect m1=SHA256_M1 --expect m3=SHA256_M3 --base-url URL --model NAME --out DIR --key-env VAR --door 40 --probe each --retries 1
# arm m3 — door 10, probe none, retries 0
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m3 --stage A --slot m3 --base-url URL --model NAME --out DIR --key-env VAR --door 10 --probe none --retries 0
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm m3 --stage B --slot m3 --others m1=DIR_M1 --others m2=DIR_M2 --expect m1=SHA256_M1 --expect m2=SHA256_M2 --base-url URL --model NAME --out DIR --key-env VAR --door 10 --probe none --retries 0
# baseline — door 24, probe each, retries 1 — stage A only
python myia_vllm/scripts/testing/trio_pilot.py run PACK --arm baseline --stage A --slot NAME --base-url URL --model NAME --out DIR --key-env VAR --door 24 --probe each --retries 1
python myia_vllm/scripts/testing/trio_pilot.py score PACK --a m1=DIR_M1 --a m2=DIR_M2 --a m3=DIR_M3 --b m1=DIR_M1 --b m2=DIR_M2 --b m3=DIR_M3 [--baseline NAME=DIR]
python myia_vllm/scripts/testing/trio_pilot.py sha256 DIR/stageA-SLOT.jsonl [...]     # fingerprint posted with the file
```

- `--key-env VAR` is dropped when the endpoint needs no key; every other setting is written out and equals the `ARMS` table of §3. A line that changes one of the three settings without `--arm` is a different setting and has to be pre-registered first.
- `check` and `score` call no model. `run` calls one model, one stage.
- Flow: stage A on each seat; the three stage-A trace files are exchanged with their sha256; stage B on each seat; `score`. The exchange path is the coordinator's decision. The sha256 is an input of stage B since 2026-12-16 (scenario 2 of po-2025:vllm): `run` prints it at the end of a complete pass, `sha256 TRACE ...` computes it, and a stage-B launch carries it as `--expect rank=SHA256` for each peer. Every trace line is made durable (`fsync`) as it is written — reservations, records and stop markers alike — since this revision (point L2 of the same re-read): the sha256 `run` prints at the end of a complete pass is the one of the bytes already on disk.
- Stage B checks its inputs before the first request. The announced sha256 is given for every peer (`--expect`, one per peer); then, for each peer, in this order — the order the code applies (point L1 of the re-read `6377673813` of ai-01:vllm): the file exists; the announced sha256 is well formed (64 hexadecimal characters); the file is readable (no two records of one task, no record without error and without a textual reply); the announced sha256 equals the sha256 of the file; it holds no stopped pass, no interrupted pass (a request written as sent without its result) and no stopped pass without its marker (a record with an error and no stop marker); it holds exactly the five tasks, the frozen pack hash and the rank of its slot.
- A trace holds one reservation line per request (`event: request`, written and flushed before the request is sent: stage, slot, task, probe or call, attempt, UTC time) and one JSON line per task: schema, pack hash, stage, slot, task, UTC time, the full prompt, the ranks shown, the request parameters, and for each attempt the probe (status, latency, error) and the full response (content, reasoning when the engine returns it apart, finish reason, served model name, token usage, latency, HTTP status). Schema `trio-pilot-trace/2`: the reservation lines are the only change of format. The door registry of the rank, `door-<rank>.jsonl` (schema `trio-pilot-door/1`), holds one line per reservation — stage, rank, task, probe or call, attempt, UTC time, name of the trace file, pack hash — and nothing else: no prompt, no reply, no endpoint, no key. No endpoint, no key. The lines of the history reprise (§3, since 2026-12-18) carry `kind=history`, no task, and the fingerprint of the trace file they come from.
- `score` prints aggregates only and refuses a stopped pass (exit 3), baseline included: a stopped pass found in any directory it is given — a renamed one (`stage[AB]-<slot>.*.jsonl`) included — makes it refuse. It refuses the same way an interrupted pass (`interrupted_passes`), an unfinished pass (`unfinished_passes`: a trace which exists, holds no stop marker and fewer tasks than the pack — an interruption between two tasks, invisible to the reservations; since this revision, point L3 of the same re-read), a stopped pass without its marker (`unmarked_passes`: a trace which holds a record with an error and no stop marker — the launch was killed between the record of a task and its marker; since the revision of 2026-12-17, point L4 of the re-read `6382674994`) and any unreadable trace (`unreadable`: two records of one task, a record without error and without a textual reply).
- Between a replay and `score`, and one launch at a time (since 2026-12-17, static review of po-2025:vllm 12:54Z; measured with fake transports). After a stopped or interrupted pass has been renamed `stage[AB]-<rank>.<suffix>.jsonl` and replayed, the renamed file is moved out of every directory given to `score`: as long as it stays there, `score` refuses (exit 3, `renamed_stopped_passes`), the replay included — measured: an interrupted pass of 4 requests, renamed, replayed, `score` exit 3; the file moved out, exit 0. Its requests stay at the door since the revision of 2026-12-17 17:40Z: the door registry of the rank keeps them (§3). Before it, measured on `bf99c98dd5`: 14 before the move, 10 after — the door could be reopened by moving a file; the sentence which gave that fall as a step of the method is withdrawn. One launch at a time per rank and per directory: `run` reads the door (`requests_used`) once, without a lock, before creating its trace file, and never reads it again; two stages of one rank launched together in one directory can pass it together — measured: stages A and B of m1 with a door of 13, 20 requests. Two launches of the same stage, rank and directory are excluded by the exclusive creation of the trace file (`FileExistsError`). The pre-registered arms alone cannot reach the case (12 + 12 ≤ 40 for m1 and m2, 5 + 5 = 10 for m3).
- A key, when the endpoint needs one, is read from the environment variable named by `--key-env`, in the process, and is never written.
- The baseline is run as `--arm baseline --stage A --slot NAME` (door 24); `score --baseline NAME=DIR` reads `stageA-NAME.jsonl` in DIR.
- Proof of the instrument without any model: `pytest myia_vllm/scripts/testing/test_trio_pilot.py`, 70 tests against a fake local server with three fake models (70 passed on 2026-12-18 at about 02:05Z on the branch `po2026-emb/trio-pilot-review-fixes`, Python 3.11.9, 15.09 s; against the module of `55f45ecf7a` the 2 of them which cover the revision of 2026-12-18 fail and the other 68 pass; 68 passed on 2026-12-17 at about 17:35Z on the branch `po2026-emb/trio-pilot-review-fixes`, Python 3.11.9, 12.03 s; against the module of `bf99c98dd5` the 8 of them which cover the revision of 17:40Z fail — 7 new and 1 extended — and the other 60 pass; 61 passed on 2026-12-17 at about 14:34Z on the branch `po2026-emb/trio-pilot-review-fixes`, Python 3.11.9, 11.45 s; on the head `dc638e2832` the 7 of them which cover the revision of 2026-12-17 fail and the other 54 pass; 54 passed on 2026-12-17 at 04:12Z, Python 3.11.9, 7.96 s; 52 passed on 2026-12-16 at 20:06Z, Python 3.11.9, 8.48 s; the 50 tests of the head `cf8c265b91` passed at about 16:56Z on 2026-12-16, and on the head `44434e13d1` the 8 of them which cover the revision of 2026-12-16 fail and the other 42 pass).

## 11. State

Written, 0 call; revised 2026-12-15 at about 23:55Z (review of ai-01:vllm answered), still 0 call. Review `6362415472` of ai-01:vllm (2026-12-15 23:57:23Z) reads the four medium points closed on `44434e13d1` and admits the baseline arm at door 24. Revised 2026-12-16 at about 17:00Z (three scenarios of po-2025:vllm measured and closed), still 0 call. Re-read `6377673813` of ai-01:vllm (2026-12-16 18:30Z, on `cf8c265b91`): no objection to merge that head, three low points, none a condition. Revised 2026-12-16 at about 20:07Z: the three low points closed — L1 text of §10 aligned on the order of the code, L2 every trace line synced before the fingerprint is printed, L3 an unfinished pass refused by `score` — no budget, door, probe or retry moved, pack unchanged. 52 tests pass. Still 0 call. Admission is waited from the coordinator, from each owner for its own model, and from ai-01:vllm for this revision. `NOTES.md` next to this text carries the state from now on. Re-read `6382674994` of ai-01:vllm (2026-12-17 00:05Z, on `c3e359c1b1`): no objection to merge that head; one low point (L4), not a condition. Revised 2026-12-17 at about 04:15Z: L4 closed — a stopped pass without its marker refused by `score` and by stage B, no budget, door, probe or retry moved, pack unchanged. 54 tests pass. Still 0 call. Revised 2026-12-17 at about 14:30Z after the static review of po-2025:vllm (12:54Z), qualified against the source by this lane and measured with fake transports, 0 model call: a 200 without a readable choice is a transport failure (§6); the verdicts of a truncated critique are invalid (§7); the bar also requires eight valid verdicts per trio arm (§8); the name a renamed pass must bear, the step between a replay and `score` and one launch at a time per rank are written (§3, §10) — no budget, door, probe or retry moved, pack unchanged. 61 tests pass. Still 0 call. Revised 2026-12-17 at about 17:40Z after the independent review of po-2025:vllm (16:33Z, on `bf99c98dd5`), reproduced with a fake transport and closed, 0 model call: a falsy non-textual `content` is an unreadable reply (§6); a trace moved out of its directory keeps its requests at the door (§3, §10); the bar written as provisional, an exploratory measurement and an admitted launch named apart (§8) — no budget, door, probe or retry moved, pack unchanged. 68 tests pass. Still 0 call. Revised 2026-12-18 at about 02:10Z after the re-read of the head `55f45ecf7a` by po-2025:vllm (23:50Z, posted on the dashboard `workspace-vllm`): two points closed — a `message` without a `content` key is an unreadable reply (§6), and the history reprise writes the requests of a registry-less past to the door registry before the door is read, so a mixed directory counts the sum of its requests (§3, §10) — no budget, door, probe or retry moved, pack unchanged. 70 tests pass. Still 0 call.
