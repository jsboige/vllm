# Trio pilot — notes

State and chronology of the pilot pre-registered in `PREREGISTRATION.md`. Newest last.

## 2026-12-15, about 13:41Z — written, 0 call

- Pre-registration, frozen pack (`pack.json`, sha256 `4f168f4afc682d32d3f978f77013d13c07516be519428fc71709bd9a7427b549`), runner and scorer (`myia_vllm/scripts/testing/trio_pilot.py`), 36 tests passing without model or network.
- Branch `po2026/trio-pilot-prereg` of `jsboige/vllm`, pull request to `main`. The repository is public: the traces of the pilot hold synthetic tasks only, no endpoint and no key.

Found by the instrument's own checks before any call, kept for the record:

- `check` caught two golds of the wrong shape (T2 and T3 stored as an object while their oracle reads a bare value): the pack was corrected, then frozen.
- The tests caught a request counter which counted a scored call that never happened (a pass stopped by its probe) and counted dictionary keys instead of requests. Both are fixed; the door now counts requests, and nothing else.

## Waiting

- Admission of the coordinator (`myia-po-2025:vllm`) after reading the pre-registration.
- po-2028:vllm: does its ceiling of 10 calls count the probes? Default until answered: 10 requests in all (`--probe none --retries 0`).
- Each owner's gate for its own model.

## Next

1. Stage A for m1 on this seat: one launch, 12 requests at most, door 40.
2. The two trace files of m1 with their sha256 to the coordinator.
3. Stage B for m1 once the two other stage-A traces are in.
