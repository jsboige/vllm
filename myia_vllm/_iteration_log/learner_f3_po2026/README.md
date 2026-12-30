# Learner harness — F3 « prediction of execution », seat po-2026

Issue `jsboige/vllm` #1030 (harness « en situation apprenant »): the mini model is the sensor, not
the judge — where the small model fails and a big one succeeds, the notebook does not carry itself.

- `PREREGISTRATION-F3-PASS2.md` — the rule of pass 2 for learner n° 2 (Alpie Seed 9B) and the F7
  control, written before the calls.
- `scripts/f3_pass2.py` — oracle (two fresh kernels), prompts, `play`, `report`; only `play` calls
  a model.
- `F3-PASS2/oracle.json` — the two fresh runs, cell by cell, and the cells kept.
- `F3-PASS2/prompts.sha256` — the five prompts, pinned by sha256.
- `RESULTS-F3-PASS2-ARMS-A-B.md` — arms A and B as measured on 29/12 (4 exact of 8 answered
  calls, cell 30 refused by the 8 192-token slot), what the pass says about the instrument, and
  amendment A1 (cell 30 asked again on a one-slot instance).
- `F3-PASS2/alpie-pass2-armA.jsonl`, `alpie-pass2-armB.jsonl`, `alpie-pass2-report.json` — the 20
  records and their summary.
- `F3-PASS2/alpie-pass2-a1-armA.jsonl`, `alpie-pass2-a1-armB.jsonl`, `alpie-pass2-a1-report.json` —
  amendment A1, cell 30 asked again on a one-slot loopback instance: 4 records.
- `F3-PASS2/muse-pass2-armC.jsonl`, `muse-pass2-armC-report.json` — the F7 control on the fleet's
  engine: 8 records.

Routes (30/12): arms A and B call a loopback instance. Arm C reads its two routes, `F3_HUB_URL` and
`F3_MUSE_TOKENIZE_URL`, from the environment or from a file of the seat: an address of the private
network is in no file here, and `selftest` refuses one. A record keeps the name of the route.

Pass 1 (po-2028, Voltron-1.1-mini, the same notebook blob): #1030 comments `8176686065`
(pre-registration) and `8184757302` (measured).
