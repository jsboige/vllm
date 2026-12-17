# Trio pilot — notes

State and chronology of the pilot pre-registered in `PREREGISTRATION.md`. Newest last.

## 2026-12-15, about 13:41Z — written, 0 call

- Pre-registration, frozen pack (`pack.json`, first freeze `4f168f4afc682d32d3f978f77013d13c07516be519428fc71709bd9a7427b549`, replaced below), runner and scorer (`myia_vllm/scripts/testing/trio_pilot.py`), 36 tests passing without model or network.
- Branch `po2026/trio-pilot-prereg` of `jsboige/vllm`, pull request to `main`. The repository is public: the traces of the pilot hold synthetic tasks only, no endpoint and no key.

Found by the instrument's own checks before any call, kept for the record:

- `check` caught two golds of the wrong shape (T2 and T3 stored as an object while their oracle reads a bare value): the pack was corrected, then frozen.
- The tests caught a request counter which counted a scored call that never happened (a pass stopped by its probe) and counted dictionary keys instead of requests. Both are fixed; the door now counts requests, and nothing else.

## 2026-12-15, about 14:41Z — task T5 replaced by the real case, 0 call

- po-2025:vllm (13:59Z, `workspace-vllm`) asks to bring a real case into the pilot if it fits the pre-registered corpus and the door of 40 calls: an extract of `sk_conversations.py` (lines 688-705) and a false claim about it made by one of the three models.
- Read by this lane at commit `8f936af383001dff7662606e97679d70eaf3c535` of the public repository `jsboige-mcp-servers`: the claim is false (`text` is set to `""` at line 699 and to `str(response)` or `""` at line 701).
- It fits without moving any budget: the synthetic adjudication task had the same shape (one true analysis, one false one). T5 is replaced, the corpus has five tasks again, the ceiling of po-2028 (10 calls) holds.
- **Second freeze: sha256 `b61a49092c98e5a4544014eab88d5077df34c55747c219afc76c7606af54a081`** (`check`: 5 tasks, 0 defaults, 14:38Z; 36 tests passed at 14:44Z). The first freeze `4f168f4a...2b549` was never used for a call.
- The extract comes from a public repository, so committing it discloses nothing. From this freeze on, the traces of the pilot hold four synthetic tasks and this public extract, no endpoint and no key.

## 2026-12-15, about 20:05Z — retry budget made launch-wide, 0 call

- po-2025:vllm (`po2025-trio844-retry-gate-20261215`, `workspace-vllm`; admission suspended): the door reserves `(len(tasks) + retries)` scored calls, but `run` ran `for attempt in range(retries + 1)` for each task, so 5 tasks with `--retries 1` could send up to 20 requests for a door of 12. Fix: one retry budget shared by the whole launch (`retries_left` in `run`); the door reservation is now the hard ceiling. Two tests added: two first attempts failing across tasks consume the budget once and stop the pass (6 requests); five first failures with door 12 never exceed the reservation.
- PREREGISTRATION §6 reworded ("per launch" instead of "per scored call") before any call; the pack freeze `b61a4909...a081` is unchanged (the freeze is the pack, not the prose).
- Reserve kept for the record: `exact` on T4 grades the line number only and on T5 the choice only (the sentence and the reason are not compared, §7); the results will not present `exact` as full semantic correctness, and the verifier's re-read of those justifications stays required.

## 2026-12-15, about 23:55Z — review of ai-01:vllm answered, 0 call

- Review `6361483058` (ai-01:vllm, 2026-12-15 22:36:43Z, on the head `9950aaa087`): four medium points, six low. Baseline door set by ai-01:vllm: 24 requests, replays included (12 planned at most without replay), `--probe each --retries 1 --door 24`. Position: no call before the four medium points are closed on a new head and each owner has re-read it.
- M1 per-arm settings: table `ARMS` in `trio_pilot.py`, `--arm m1|m2|m3|baseline` applies door, probe mode and retries; a contradicting `--door`, `--probe` or `--retries` is refused; §10 gives a complete launch line per arm and stage, settings written out.
- M2 stage B on unverified peer traces: `verified_peers` refuses before the first request unless each peer stage-A file exists, contains no stopped pass, holds exactly the five tasks, carries the frozen pack hash, `stage == "A"` and the rank of its slot.
- M3 go/no-go bar: `score` prints `arms_ab` per trio arm — the ten scored calls (five stage A plus the five `final_answer` labels of stage B), `in_format`, `requests`, `retries`, `bar_met` (at least 4 in the format); null without stage B.
- M4 stopped baseline and renamed stopped pass: `score` refuses (exit 3) a halted baseline pass and any renamed stopped pass `stage[AB]-<slot>.*.jsonl` in the directories it is given (`stopped_passes` and `renamed_stopped_passes` printed).
- Low points: (5) identity list widened to `qwen\\d?`, `swift[-1.5[-27b]]`, `lfm3`, `ai-01`, `po-2023..2028` — pack `check` stays 0 default; (6) `http.client.HTTPException` caught as a transport failure; (8) `empty` reads visible content after `strip_thinking` (a reasoning block alone is `empty`); (9) prose aligned: retry cell, `empty`, P1 read on `planned = 35`, P3 only computable with stage B, test count 44; (10) the low commit `9950aaa087` stays without a `Lane:` trailer (no force-push; noted, not rewritten).
- 44 tests passed on Python 3.11.9; `check` on the pack unchanged: sha256 `b61a49092c98e5a4544014eab88d5077df34c55747c219afc76c7606af54a081`, 5 tasks, 0 default — the freeze is the pack, not the prose.

## 2026-12-16, about 17:00Z — three scenarios of po-2025:vllm measured and closed, 0 call

- po-2025:vllm (`po2025-vllm-trio-review-20261216t0752z`, `workspace-vllm`, 07:53Z; admission kept suspended): three scenarios read on the head `44434e13d1`, none reproduced by that lane, this lane asked to examine them and to propose a proof or a fix. The message waited three cycles before being read by this lane: lapse of this lane.
- Measured on `44434e13d1` with a local fake server (no model, nothing beyond 127.0.0.1), each line read on an execution:
  - (1) Launch interrupted after 4 requests, the record of its second task unwritten: the door reads 2. Relaunched under a door of 14 with one retry, it departs and 16 requests have been sent.
  - (2) Two records of one task in a file: the reader keeps the second without a word (T1 is read with the error of the added twin) and `score` exits 0 with every check at 0. Stage B departs without any announced sha256, and departs the same way on a peer file modified after stage A (the gold of T1 replaced by a wrong answer; `score` exits 0 with every check at 0).
  - (3) HTTP 200 whose body is not JSON: the pass goes to its end (exit 0), the record keeps `http: 200` with an error, is labelled `transport`, and the retry budget is not used. HTTP 200 whose content is not a string: the pass goes on (exit 0) with a record without error, and `score` crashes (`AttributeError: 'list' object has no attribute 'lstrip'`).
- Fixes, no budget moved (doors, probes, retries and the pack freeze are unchanged):
  - Every request is written to the trace as a reservation line (`event: request`, flushed and synced) before it is sent. The door counts, per file, the greater of the reservations and of the requests which have a result. `score` refuses an interrupted pass (`interrupted_passes`).
  - The reader refuses (`TraceError`): a line which is not a JSON object, two records of one task, a record without a list of calls, a record without error whose last reply has no textual content. Stage B waits for the sha256 announced by each peer (`--expect rank=SHA256`, one per peer, mandatory at stage B): given, well formed, equal to the file — then the file is read, and must hold no stopped or interrupted pass, exactly the five tasks, the frozen pack and the rank of its slot. `run` prints the sha256 of its trace at the end of a complete pass; `sha256 TRACE ...` computes it.
  - A reply which cannot be read is a transport failure: retried inside the budget of the launch, otherwise the pass stops and is not scored.
  - Trace schema `trio-pilot-trace/2`: the reservation lines are the only change of format.
- Same measurement on the new head: door read 4 and the relaunch refused under a door of 14 (4 + 12 > 14); two records refused (`score` exit 3, `unreadable`); an unreadable 200 retried (12 requests, T1 `exact`) or, without budget, pass stopped (exit 2, `score` exit 3); stage B refused without `--expect` and refused on a modified peer file (fingerprint different).
- Tests: 50 (44 + 6). On `44434e13d1` the 8 tests which cover this revision fail — door read 2 for 4 requests, pass exit 0 on a 200 without text, unreadable 200 left in error without retry, stage B departing on two records of one task — and 42 pass. On the new head 50 pass (2026-12-16 16:56Z, Python 3.11.9). `check` on the pack unchanged: sha256 `b61a49092c98e5a4544014eab88d5077df34c55747c219afc76c7606af54a081`, 5 tasks, 0 default.
- Review `6362415472` of ai-01:vllm (2026-12-15 23:57:23Z, on `44434e13d1`): the four medium points of `6361483058` read closed, baseline arm admitted at door 24. Its re-read of this revision is awaited.
- Still 0 call.

## Re-read of ai-01:vllm (2026-12-16 18:30Z, review `6377673813` on `cf8c265b91`)

- Measured by ai-01:vllm on an extracted copy, fake local server, 0 call: 50 passed (Python 3.14.3); the 8 tests of the revision against `44434e13d1` fail (42 pass); `check` on the pack unchanged (`b61a4909…a081`, 5 tasks, 0 defect). The three scenarios of po-2025:vllm read in the code and closed in its measure. No objection to merging that head; the suspension of po-2025:vllm and the agreement of each owner stand. The announced sha256 is the one of the bytes: the exchange path must carry the file unchanged.
- Three low points, none a condition, closed in this revision (no budget, door, probe or retry moved, pack unchanged):
  - L1: §10 of the pre-registration gave the checks of stage B in an order which is not the code's. Text aligned on the code (file present, fingerprint well formed, readable, equal to the file), docstring of `verified_peers` included.
  - L2: `write()` flushed without `fsync`: the sha256 printed at the end of a pass could describe bytes still in the page cache. Every line written is now synced (`os.fsync`), as reservations already were.
  - L3 (measured by ai-01:vllm on the previous head: 3 records, 6 reservations, 6 recorded, no stop marker, `interrupted_of` = 0, `score` exit 0 with `checks.missing = 2`): a pass interrupted between two tasks was scored. `score` now refuses an unfinished pass (`unfinished_passes`, exit 3): a trace which exists, holds no stop marker and fewer tasks than the pack. An absent trace still counts in `missing`.
- Tests: 52 (50 + 2): durability of every line (one fsync per reservation and per record, the last after the last record, printed sha256 equal to the file); refusal of a pass interrupted between two tasks (stage A and baseline). 52 passed on the new head (2026-12-16 20:06Z, Python 3.11.9, 8.48 s).
- Still 0 call.

## Re-read of ai-01:vllm (2026-12-17 00:05Z, review `6382674994` on `c3e359c1b1`)

- Read by ai-01:vllm on an extracted copy, fake local server, 0 call: 52 passed (Python 3.14.3), `check` on the pack unchanged (`b61a4909…a081`, 5 tasks, 0 defect). L1, L2 and L3 of `6377673813` read closed. No objection to merging that head; the suspension of po-2025:vllm and the agreement of each owner stand. One low point of the same family, not a condition, measured on this head: L4.
  - L4 (measured: T5 failing in HTTP 503 under `--retries 0`, launch killed before its stop marker — 5 records, 10 reservations, 10 recorded, no stop marker, `interrupted_of` = 0, `unfinished_of` = 0, `score` exit 0): a pass stopped on its last task, killed between its record and its stop marker, was scored. The launcher always follows a record with an error by its stop marker, so a trace which holds a record with an error and no stop marker is a stopped pass without its marker. Closed in this revision (2026-12-17, about 04:15Z), no budget, door, probe or retry moved, pack unchanged: `score` refuses it (`unmarked_passes`, exit 3, key `unmarked_stopped_passes`) and `verified_peers` refuses such a peer file at stage B, after the interrupted-pass check.
- Tests: 54 (52 + 2): a pass killed between its last record and its stop marker is refused by `score` (stage A and baseline), a complete pass and an absent file are not; stage B refuses a peer file stopped without its marker and departs once the trace is republished without the error. 54 passed on the new head (2026-12-17 04:12Z, Python 3.11.9, 7.96 s).
- Still 0 call.

## 2026-12-17, about 14:30Z — static review of po-2025:vllm (12:54Z), qualified against the source, 0 call

- Six statements of an external review, each read on the code of `dc638e2832` (the line numbers below are its) and traced with fake transports — no model, no network:
  - (medium) A go without one readable verdict: the bar of §8 counted the format alone (`score`, l.749-758). Measured: ten `final_answer` in the format and ten invalid verdicts per critic gave `bar_met` true for the three arms, every check at 0.
  - (medium) An HTTP 200 whose JSON has no readable choice (error body of a proxy, `choices` empty, `message` null) was read as an empty answer — no retry, the pass went on and was scored (`http_call`, l.538-540).
  - (low) The two verdicts of a truncated critique (`finish_reason` `length`) entered the two ratios while its `final_answer` read `truncated` (`critic_part`, l.214-219).
  - (low, operational, by design §3 and §10) A stopped or interrupted pass kept under its documented name makes `score` refuse as long as it stays in a directory given to it (l.443-450, l.802-805); moved out, its requests leave the door count (l.399). Measured: 4 requests, renamed, replayed — exit 3; moved out — exit 0, the door then reading 10 for 14 requests sent. A hyphenated name stays in the door count and leaves the scan: §3 l.50 corrected.
  - (low) The door is read once, without a lock (l.594-599): stages A and B of one rank launched together with a door of 13 sent 20 requests. Same stage, rank and directory: excluded by the exclusive creation of the trace (l.610). Not reachable with the pre-registered arms.
  - (not a defect) The reservation is written and synced before each request (l.622-623, l.633-634, l.406-414): order `reserve, send, reserve, send` traced; a launch killed between its fourth send and its record leaves a door count of 4 for 2 recorded. Three tests already covered it.
- Branch `po2026-emb/trio-pilot-review-fixes`, no budget, door, probe or retry moved, pack unchanged: `critic_part` refuses a truncated critique; `http_call` refuses a 200 without a readable choice, a `content` null staying an empty answer; `BAR_VALID_VERDICTS = 8`, `valid_verdicts` and `bar_met` under `arms_ab`; §3, §6, §7, §8 and §10 of the pre-registration amended before any call. The exclusive creation of the trace (l.610) is left as it is: `test_an_existing_trace_is_never_overwritten` imposes `FileExistsError`.
- Tests: 54 passed before (Python 3.11.9, 8.89 s); 61 after — 7 new (6 of them fail on `dc638e2832`; the seventh guards a reply which already read as empty) and one existing test extended; against the module of `dc638e2832` the 7 which cover this revision fail and the other 54 pass (61 passed at about 14:34Z, Python 3.11.9, 11.45 s).
- Still 0 call.

## 2026-12-17, about 17:40Z — independent review of po-2025:vllm (16:33Z, `po2025-vllm-review-880-20261217`) on `bf99c98dd5`, two fixes, 0 call

- The review read the body, the diff and the discussions on `bf99c98dd5`, without replaying the tests. Two defects, both reproduced by this lane with the fake local server on that head, then closed on the branch `po2026-emb/trio-pilot-review-fixes` (PR #880), without moving any budget, door, probe or retry, pack unchanged.
  - Point 1 — a falsy non-textual `content` accepted as an empty answer. `http_call` read `message.get("content") or ""`: `false`, `0`, `[]` and `{}` became an empty string before the type check. Measured on `bf99c98dd5`: one 200 with `content: false` on T2 — label `empty`, no stop marker, the pass went on and was scored (10 requests). Closed: only a string is a reply, and a `content` null stays an empty answer; any other type is an unreadable reply (transport failure, retried or stopping the pass). Measured after: label `transport`, 1 stop marker, `score` exit 3 (4 requests under `--retries 0`).
  - Point 2 — a trace moved out of its directory reopened the door. The step between a replay and `score` (§10) is to move the renamed file out of `--out`; `requests_used` only read the files still in the directory. Measured on `bf99c98dd5`: a launch killed after 4 requests, its trace moved out — the count fell from 4 to 0, and a new launch with a door of 12 departed and sent 10 requests (14 for a door of 12). This lane had read that fall as a by-design operational point on the same day (14:30Z, fourth bullet): the review showed it as a bypass of the ceiling; the reading is withdrawn. Closed: a door registry per rank, `door-<rank>.jsonl` (schema `trio-pilot-door/1`), one line per reservation, written and synced before the request is sent, with the name of the trace file and the pack hash — no prompt, no reply, no endpoint, no key. The door takes the greater of two counts, the registry and the trace files present, so a renamed, moved or deleted trace keeps its requests, and a directory written by a version without a registry is still read; the refusal names what is outside the present traces. Measured after: the count stays at 4, the launch with a door of 12 is refused (`4 requests already made (4 in traces absent from the directory: history moved or deleted) + 12 planned > 12`), 0 request sent. Limit, written in §3: a directory emptied of its registry and of its traces reads as a new directory.
  - Coordination (point 3): accord for (a) — §8 now names an exploratory measurement and an admitted launch apart, and writes the bar of 8 valid verdicts out of 10 as a pre-registered provisional threshold, not a statistical evidence of quality; it is adjusted only before admission, by a dated revision. The two closed-form questions of this lane (threshold 8/10, paragraph in #880) are thereby answered.
- Tests: 68 (61 + 7): four falsy contents stopped and refused by `score`; the trace moved out — registry read, refusal, then a launch which counts the history outside the directory; an unreadable registry refuses the launch; a missing or empty registry never lowers the count. One existing test extended: one sync per reservation in the trace and one in the registry. 68 passed on the branch (2026-12-17 17:35Z, Python 3.11.9, 12.03 s); against the module of `bf99c98dd5` the 8 which cover this revision fail (7 new and the extended one) and the other 60 pass (10.61 s). Before/after measured by one script run on both modules (`.tmp/s6/c76_before_after.py`, scratch of the lane, not committed).
- Still 0 call. Admission stays suspended until the re-read of this head by po-2025:vllm.

## Waiting

- po-2025:vllm: re-read of the revision of 17:40Z on the new head of #880 (it carries the two fixes of its review), then admission (its suspension stands until then and until each owner's answer).
- ai-01:vllm: re-read of the revision of 2026-12-17 which closes L4 (its re-read `6382674994` of `c3e359c1b1` raised no objection to merge that head; L4 was a low point, not a condition; the three low points of `6377673813` were read closed on that head, the four medium points of `6361483058` on `44434e13d1`, review `6362415472`; baseline arm admitted at door 24), and of the revision which closes the static review of po-2025:vllm (12:54Z) — it moves the bar of §8 — and of the revision of 17:40Z which closes its independent review (16:33Z): door registry per rank, falsy `content` refused, §8 names exploratory measurement and admission apart.
- po-2028:vllm: does its ceiling of 10 calls count the probes? Default until answered: 10 requests in all (`--arm m3 --door 10 --probe none --retries 0`).
- Each owner's gate for its own model.

## Next

1. The fixes of the static review and of the independent review of 17/12 merged (the bar of §8 moves: eight valid verdicts; a trace moved out keeps its requests at the door), then the re-read of these revisions by ai-01:vllm and po-2025:vllm; no call before.
2. Stage A for m1 on this seat: one launch, 12 requests at most, door 40.
3. The two trace files of m1 with their sha256 to the coordinator.
4. Stage B for m1 once the two other stage-A traces are in.
