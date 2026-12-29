# Learner harness — F3 « prediction of execution », seat po-2026

Issue `jsboige/vllm` #1030 (harness « en situation apprenant »): the mini model is the sensor, not
the judge — where the small model fails and a big one succeeds, the notebook does not carry itself.

- `PREREGISTRATION-F3-PASS2.md` — the rule of pass 2 for learner n° 2 (Alpie Seed 9B) and the F7
  control, written before the calls.
- `scripts/f3_pass2.py` — oracle (two fresh kernels), prompts, `play`, `report`; only `play` calls
  a model.
- `F3-PASS2/oracle.json` — the two fresh runs, cell by cell, and the cells kept.
- `F3-PASS2/prompts.sha256` — the five prompts, pinned by sha256.

Pass 1 (po-2028, Voltron-1.1-mini, the same notebook blob): #1030 comments `8176686065`
(pre-registration) and `8184757302` (measured).
