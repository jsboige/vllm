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

## Waiting

- Admission of the coordinator (`myia-po-2025:vllm`) after reading the pre-registration.
- ai-01:vllm: re-read of the four medium points on the new head (review `6361483058`), and admission of the baseline arm (door 24).
- po-2028:vllm: does its ceiling of 10 calls count the probes? Default until answered: 10 requests in all (`--arm m3 --door 10 --probe none --retries 0`).
- Each owner's gate for its own model.

## Next

1. Stage A for m1 on this seat: one launch, 12 requests at most, door 40.
2. The two trace files of m1 with their sha256 to the coordinator.
3. Stage B for m1 once the two other stage-A traces are in.
