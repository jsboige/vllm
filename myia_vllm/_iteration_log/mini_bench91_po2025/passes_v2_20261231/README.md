# Po-2025's passes of the 91-item bench on oracles v2 (recounted 31/12): SenseNova 83.5 at the served profile, 84.25 at a 16 384 ceiling

Twenty-four passes played on this seat on 03/12 and 05/12/2026, recounted on 31/12 with the
oracles v2 of the frozen bench (`myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py`):
this seat's figures for chantier C1 of the Plan Marshall (`jsboige/vllm#1086`) on the four models
it played — SenseNova-Loop-9B AWQ (served on `:5003` since 03/12), FrogNano-4B (its
predecessor), MiMo-V2.6-Distill-Qwen-9B and Bielik-11B-v3.2-Instruct-AWQ —, all on vLLM, on one
card (RTX 3080 Ti Laptop, 16 384 MiB). **The recount decides no adoption**: SenseNova was adopted
on 03/12, MiMo and Bielik were rejected.

## Why a recount

The 21 passes of 03/12 were recorded with oracles v1, which misjudge two `qa` items:
`q07` (v1 accepts « 2 » and rejects « 1 »; the answer is 1) and `q17` (v1 rejects a correct
fraction written in LaTeX: `\dfrac{1}{6}`, `\frac{6}{36}`, `{1 \over 6}`). The two
passes of 05/12 were recorded with the patched bench (the original is kept beside it as
`mech_bench_v3b_20261203.py.orig` in the seat's scratch). The rows of this seat in
`myia_vllm/docs/mini-models-leaderboard.md` (section 3, marked RAPPORTÉ) still carry the v1
verdicts: SenseNova « 82, 81, 83, 80 → 81.5, union 88 », MiMo « 77, 76, 76 », Bielik « 72 ».

How the recount was made and checked:

1. `rescore_qa.py` (the seat's scratch) replays the oracles v1 on the recorded answers of the
   21 passes and compares its verdicts with the recorded ones: « v1 drift from recording:
   NONE » on the 21 (`rescore_qa.out`, in this folder). The instrument reproduces the
   recording before its flips are read.
2. `apply_v2.py` (the seat's scratch) rewrites each of the 21 passes with its `qa`
   verdicts recomputed by the oracles v2: 25 verdicts change, 22 from fail to
   pass and 3 from pass to fail, on `q07` and `q17` only.
3. The 21 re-scored files are identical, item by item, to the copies re-scored on 03/12
   and kept since in the seat's scratch.
4. `bench_pass_export.py` (`myia_vllm/scripts/testing/`) writes the 24 exports of this folder
   (verdicts only, no model text). `../scripts/c1_table.py` recomputes the table below from them
   and stops on a file whose summary line disagrees with its item records. An arm is keyed by
   the served name, the profile and the token ceiling of the export header. An export whose
   three fields are not those of one of the eight arms below (another seat's folder, given with
   `--dir`) gets a row labelled from its own header, never from a model the table knows.
   **Defect found and fixed on 31/12:** until then the key was the profile and the ceiling
   alone, so on po-2026's MiniCPM5 passes (`minicpm5_eval_po2026/passes_20261229/`, same
   profile `sense_fleet`, same ceiling 8 192) the script printed the label « SenseNova-Loop-9B
   AWQ, reasoning on, ceiling 8 192 (05/12) » over MiniCPM5's figures. The table below is
   unchanged below its header line (the two runs diffed).
5. The `qa` verdicts of the 24 exports were replayed with the **versioned** oracles v2
   (`mech_bench_v3c_20261203.py`) on the recorded answers: 480 verdicts compared, **0 mismatch**.
   The two passes of 05/12 are therefore on v2 as well.

## The table

| Arm (served name, profile, token ceiling) | passes (seeds) | score per seed | mean /91 | tools /15 | code /30 | fr /15 | qa /20 | niah /11 | union | never passed | tokens per passed item | wall | no verdict | exports |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | --- |
| SenseNova-Loop-9B AWQ, reasoning on, ceiling 2 048 (the profile served since 03/12) | 4 (42, 43, 44, 45) | 84, 83, 85, 82 | 83.5 | 13.75 | 26.75 | 12 | 20 | 11 | 90 | `f08` | 258 | 7.3 to 8.2 min | 6 (6 cut) | `sense42`, `sense43`, `sense44`, `sense45` |
| SenseNova-Loop-9B AWQ, reasoning on, ceiling 16 384 | 4 (42, 43, 44, 45) | 85, 87, 85, 80 | 84.25 | 14 | 27 | 12.5 | 19.75 | 11 | 91 | none | 320 | 8.0 to 11.2 min | 0 (0 cut) | `sense16k42`, `sense16k43`, `sense16k44`, `sense16k45` |
| SenseNova-Loop-9B AWQ, reasoning on, ceiling 8 192 (05/12) | 2 (42, 43) | 84, 83 | 83.5 | 14 | 26.5 | 12 | 20 | 11 | 87 | `c19`, `f08`, `f14`, `t05` | 285 | 8.3 to 9.8 min | 0 (0 cut) | `sense8k42`, `sense8k43` |
| SenseNova-Loop-9B AWQ, reasoning off, ceiling 16 384 | 2 (42, 43) | 72, 74 | 73 | 13.5 | 24.5 | 7.5 | 17.5 | 10 | 78 | `c09`, `c12`, `c19`, `f06`, `f07`, `f08`, `f09`, `f11`, `f14`, `n10`, `q07`, `q16`, `t14` | 77 | 5.2 to 5.5 min | 0 (0 cut) | `senseoff42`, `senseoff43` |
| FrogNano-4B, no reasoning, ceiling 16 384 (the model served before SenseNova) | 6 (42, 43, 44, 45, 46, 47) | 81, 75, 78, 74, 74, 74 | 76 | 13.33 | 24 | 11.33 | 17.33 | 10 | 84 | `c17`, `f11`, `f14`, `n10`, `q02`, `q07`, `t09` | 83 | 1.1 to 2.3 min | 0 (0 cut) | `frog42`, `frog43`, `frog44`, `frog45`, `frog46`, `frog47` |
| MiMo-V2.6-Distill-Qwen-9B, reasoning on, ceiling 16 384 | 4 (42, 43, 44, 45) | 82, 79, 76, 77 | 78.5 | 12.5 | 23.25 | 13 | 18.75 | 11 | 88 | `c14`, `c19`, `c23` | 123 | 3.0 to 3.5 min | 0 (0 cut) | `mimo42`, `mimo43`, `mimo44`, `mimo45` |
| MiMo-V2.6-Distill-Qwen-9B, reasoning off, ceiling 16 384 | 1 (42) | 70 | 70 | 9 | 20 | 12 | 18 | 11 | 70 | `c05`, `c12`, `c14`, `c17`, `c18`, `c19`, `c21`, `c23`, `c25`, `c30`, `f07`, `f11`, `f14`, `q07`, `q16`, `t01`, `t03`, `t09`, `t11`, `t14`, `t15` | 301 | 7.9 min | 1 (1 cut) | `mimont` |
| Bielik-11B-v3.2-Instruct-AWQ, reasoning off, ceiling 16 384 | 1 (42) | 71 | 71 | 9 | 24 | 10 | 18 | 10 | 71 | `c05`, `c19`, `c22`, `c23`, `c25`, `c26`, `f07`, `f09`, `f11`, `f14`, `f15`, `n10`, `q07`, `q16`, `t06`, `t09`, `t10`, `t11`, `t12`, `t13` | 71 | 6.5 min | 1 (0 cut, 1 failed) | `bielik42` |

## Readings with `bench_headroom.py` (no threshold)

`python -I myia_vllm/scripts/testing/bench_headroom.py --mode self|pair LABEL=PASS.jsonl ...`,
run on the exports of this folder; the outputs are in this folder.

- **SenseNova at 2 048, four passes** (`headroom_self_sense_2048.out`):

```
PASS sense42                84/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['f11']
PASS sense43                83/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 13/15  truncated=['c08', 'f10', 't01']
PASS sense44                85/91  code 28/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['c19', 'f07']
PASS sense45                82/91  code 25/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
SELF-CONSISTENCY over 4 passes: an item passes with at least k of them
  k=1: 90/91
  k=2: 88/91
  k=3: 84/91
  k=4: 72/91
  always pass 72, never pass 1: ['f08']
  flaky (18): ['c02:3', 'c08:3', 'c09:3', 'c12:3', 'c14:2', 'c19:1', 'c21:3', 'c23:1', 'f06:3', 'f07:2', 'f09:2', 'f10:3', 'f11:3', 'f14:3', 't01:3', 't05:2', 't13:3', 't14:3']
```

- **SenseNova at 16 384, four passes** (`headroom_self_sense_16384.out`):

```
PASS sense16k42             85/91  code 26/30 fr 14/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
PASS sense16k43             87/91  code 29/30 fr 13/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
PASS sense16k44             85/91  code 29/30 fr 12/15 niah 11/11 qa 19/20 tools 14/15  truncated=[]
PASS sense16k45             80/91  code 24/30 fr 11/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
SELF-CONSISTENCY over 4 passes: an item passes with at least k of them
  k=1: 91/91
  k=2: 89/91
  k=3: 87/91
  k=4: 70/91
  always pass 70, never pass 0: []
  flaky (21): ['c02:3', 'c05:3', 'c09:3', 'c12:3', 'c14:2', 'c17:3', 'c19:1', 'c21:3', 'c23:3', 'f01:3', 'f03:3', 'f06:3', 'f07:3', 'f08:1', 'f09:3', 'f13:3', 'f14:3', 'q07:3', 't05:2', 't13:3', 't14:3']
```

- **Three families, nine passes**: the four SenseNova passes at 2 048, the four MiMo passes and
  the Bielik pass (`headroom_self_three_families.out`). **Four families, fifteen passes**: the
  same and the six FrogNano passes (`headroom_self_four_families.out`).

```
PASS sense42                84/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['f11']
PASS sense43                83/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 13/15  truncated=['c08', 'f10', 't01']
PASS sense44                85/91  code 28/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['c19', 'f07']
PASS sense45                82/91  code 25/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
PASS mimo42                 82/91  code 26/30 fr 12/15 niah 11/11 qa 18/20 tools 15/15  truncated=[]
PASS mimo43                 79/91  code 22/30 fr 13/15 niah 11/11 qa 20/20 tools 13/15  truncated=[]
PASS mimo44                 76/91  code 23/30 fr 12/15 niah 11/11 qa 18/20 tools 12/15  truncated=[]
PASS mimo45                 77/91  code 22/30 fr 15/15 niah 11/11 qa 19/20 tools 10/15  truncated=[]
PASS bielik42               71/91  code 24/30 fr 10/15 niah 10/11 qa 18/20 tools 9/15  truncated=[]
SELF-CONSISTENCY over 9 passes: an item passes with at least k of them
  k=1: 91/91
  k=2: 89/91
  k=3: 89/91
  k=4: 88/91
  k=5: 86/91
  k=6: 81/91
  k=7: 77/91
  k=8: 69/91
  k=9: 49/91
  always pass 49, never pass 0: []
```

```
PASS sense42                84/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['f11']
PASS sense43                83/91  code 27/30 fr 12/15 niah 11/11 qa 20/20 tools 13/15  truncated=['c08', 'f10', 't01']
PASS sense44                85/91  code 28/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=['c19', 'f07']
PASS sense45                82/91  code 25/30 fr 12/15 niah 11/11 qa 20/20 tools 14/15  truncated=[]
PASS mimo42                 82/91  code 26/30 fr 12/15 niah 11/11 qa 18/20 tools 15/15  truncated=[]
PASS mimo43                 79/91  code 22/30 fr 13/15 niah 11/11 qa 20/20 tools 13/15  truncated=[]
PASS mimo44                 76/91  code 23/30 fr 12/15 niah 11/11 qa 18/20 tools 12/15  truncated=[]
PASS mimo45                 77/91  code 22/30 fr 15/15 niah 11/11 qa 19/20 tools 10/15  truncated=[]
PASS bielik42               71/91  code 24/30 fr 10/15 niah 10/11 qa 18/20 tools 9/15  truncated=[]
PASS frog42                 81/91  code 27/30 fr 12/15 niah 10/11 qa 18/20 tools 14/15  truncated=[]
PASS frog43                 75/91  code 23/30 fr 12/15 niah 10/11 qa 17/20 tools 13/15  truncated=[]
PASS frog44                 78/91  code 25/30 fr 12/15 niah 10/11 qa 18/20 tools 13/15  truncated=[]
PASS frog45                 74/91  code 22/30 fr 12/15 niah 10/11 qa 17/20 tools 13/15  truncated=[]
PASS frog46                 74/91  code 24/30 fr 9/15 niah 10/11 qa 17/20 tools 14/15  truncated=[]
PASS frog47                 74/91  code 23/30 fr 11/15 niah 10/11 qa 17/20 tools 13/15  truncated=[]
SELF-CONSISTENCY over 15 passes: an item passes with at least k of them
  k=1: 91/91
  k=2: 91/91
  k=3: 91/91
  k=4: 90/91
  k=5: 89/91
  k=6: 86/91
  k=7: 85/91
  k=8: 82/91
  k=9: 78/91
  k=10: 75/91
  k=11: 75/91
  k=12: 72/91
  k=13: 64/91
  k=14: 60/91
  k=15: 46/91
  always pass 46, never pass 0: []
```

- **Pairs, `sense42` first** (`headroom_pair_sense42.out`):

```
PAIR sense42 + frog42: union 90/91  intersection 75
PAIR sense42 + frog43: union 87/91  intersection 72
PAIR sense42 + frog44: union 89/91  intersection 73
PAIR sense42 + frog45: union 89/91  intersection 69
PAIR sense42 + frog46: union 89/91  intersection 69
PAIR sense42 + frog47: union 87/91  intersection 71
PAIR sense42 + mimo42: union 89/91  intersection 77
PAIR sense42 + bielik42: union 87/91  intersection 68
```

## What the table does not say by itself

- **Six items were cut at the 2 048 ceiling** (6 of the 364 answers) and count as not passed:
  `f11` (seed 42); `c08`, `t01`, `f10` (43); `c19`, `f07` (44). At 16 384 (SenseNova, reasoning
  on) and at 8 192 no item was cut; MiMo without reasoning had one (`c19`), and Bielik had one
  answer without a verdict that is not a cut (`t06`, an error in the tool-call path). The row
  « ceiling 2 048 » is the profile served since 03/12; its mean (83.5) carries these six cuts.
- **A pass is not a measurement of the model**: of the 91 items, 72 pass in the four SenseNova
  passes at 2 048 and 18 pass in some passes only; the four seeds spread over 3 points (82 to
  85), 7 points at 16 384 (80 to 87).
- **`f08` (French section)** is the item SenseNova misses most: SenseNova (reasoning on) 1/10 ; SenseNova (reasoning off) 0/2 ; FrogNano-4B 5/6 ; MiMo (reasoning on) 3/4 ; MiMo (reasoning off) 1/1 ; Bielik 1/1. Whether the
  item or the model is at fault was not examined on 31/12.
- **`t05` (tools)**: SenseNova (reasoning on) 4/10 ; SenseNova (reasoning off) 2/2 ; FrogNano-4B 6/6 ; MiMo (reasoning on) 2/4 ; MiMo (reasoning off) 1/1 ; Bielik 1/1. The leaderboard notes SenseNova passing it in 2 of its 4
  passes; here it is 4 of 10 with reasoning on (2 of 4 at 2 048, 2 of 4 at 16 384, none at
  8 192) and 2 of 2 with reasoning off.
- **One pass is one pass**: MiMo without reasoning and Bielik have one seed each; their rows
  are readings, not means. The missing seeds are dated on `jsboige/vllm#1086`.
- **The name `frognano-4b`** was the FrogNano-4B weights on 03/12; it is an alias of SenseNova
  on `:5003` since.
- **The 14 exports of 30/12** kept in the seat's scratch (`.tmp/bench/export_20261230/`) carry
  the v1 verdicts. This folder supersedes them: a v1 pass and a v2 pass are not to be compared.
- **Not in the exports**: the vLLM build and the quantisation of each pass (the model names
  above come from the bench notes of 03/12), anything but the 91 items — the pack of service
  (`service_qual.py`), a harness of several models, a learner's notebook.
- **`c19` and `c23`** are the items no model of this folder gets right often: `c19` —
  SenseNova (reasoning on) 2/10 ; SenseNova (reasoning off) 0/2 ; FrogNano-4B 2/6 ; MiMo (reasoning on) 0/4 ; MiMo (reasoning off) 0/1 ; Bielik 0/1; `c23` — SenseNova (reasoning on) 5/10 ; SenseNova (reasoning off) 2/2 ; FrogNano-4B 3/6 ; MiMo (reasoning on) 0/4 ; MiMo (reasoning off) 0/1 ; Bielik 0/1.

## Files

- 24 exports, one per pass: a header line (profile, served name, sampling, chat-template
  arguments, seed, ceilings, the pass file it comes from), 91 item records (`id`, `section`,
  `ok`, `finish`, `completion_tokens`, `prompt_tokens`, `seconds`, `reasoning_chars`), a summary
  line.
- `rescore_qa.out`: the output of step 1.
- Five outputs of `bench_headroom.py`.
- `../scripts/c1_table.py`: the table, recomputed.

| export | pass file (the seat's scratch, not versioned) | served name | profile | seed | `max_tokens` / long context | sampling | chat-template arguments | end of the pass (UTC, file time) |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- |
| `bielik42.jsonl` | `v2-p1-bielik.jsonl` | bielik-test | `bielik` | 42 | 16384 / 16384 | temperature 0.3 | reasoning_effort none | 03/12/2026 05:49:07Z |
| `frog42.jsonl` | `v2-ref16-frog-s42.jsonl` | frognano-4b | `frog` | 42 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 05:04:18Z |
| `frog43.jsonl` | `v2-ref16-frog-s43.jsonl` | frognano-4b | `frog` | 43 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 05:05:26Z |
| `frog44.jsonl` | `v2-ref16-frog-s44.jsonl` | frognano-4b | `frog` | 44 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 05:06:33Z |
| `frog45.jsonl` | `v2-ref16-frog-s45.jsonl` | frognano-4b | `frog` | 45 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 05:07:47Z |
| `frog46.jsonl` | `v2-ref16-frog-s46.jsonl` | frognano-4b | `frog` | 46 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 06:04:20Z |
| `frog47.jsonl` | `v2-ref16-frog-s47.jsonl` | frognano-4b | `frog` | 47 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 06:05:33Z |
| `mimo42.jsonl` | `v2-p1-mimo.jsonl` | mimo-test | `mimo` | 42 | 16384 / 16384 | temperature 0.6, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 05:56:02Z |
| `mimo43.jsonl` | `v2-p-mimo-s43.jsonl` | mimo-test | `mimo` | 43 | 16384 / 16384 | temperature 0.6, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 06:12:24Z |
| `mimo44.jsonl` | `v2-p-mimo-s44.jsonl` | mimo-test | `mimo` | 44 | 16384 / 16384 | temperature 0.6, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 06:15:42Z |
| `mimo45.jsonl` | `v2-p-mimo-s45.jsonl` | mimo-test | `mimo` | 45 | 16384 / 16384 | temperature 0.6, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 06:19:16Z |
| `mimont.jsonl` | `v2-p1-mimo-nothink.jsonl` | mimo-test | `mimo_nothink` | 42 | 16384 / 16384 | temperature 0.7, top_p 0.8, top_k 20 | enable_thinking False | 03/12/2026 01:34:15Z |
| `sense16k42.jsonl` | `v2-p1-sense-t10.jsonl` | sensenova-test | `sense` | 42 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 01:13:04Z |
| `sense16k43.jsonl` | `v2-p-sense-s43.jsonl` | sensenova-test | `sense` | 43 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 05:20:29Z |
| `sense16k44.jsonl` | `v2-p-sense-s44.jsonl` | sensenova-test | `sense` | 44 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 05:31:34Z |
| `sense16k45.jsonl` | `v2-p-sense-s45.jsonl` | sensenova-test | `sense` | 45 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 05:39:48Z |
| `sense42.jsonl` | `v2-p-sense-fleet-s42.jsonl` | sensenova-9b | `sense_fleet` | 42 | 2048 / 2048 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 07:01:39Z |
| `sense43.jsonl` | `v2-p-sense-fleet-s43.jsonl` | sensenova-9b | `sense_fleet` | 43 | 2048 / 2048 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 07:09:53Z |
| `sense44.jsonl` | `v2-p-sense-fleet-s44.jsonl` | sensenova-9b | `sense_fleet` | 44 | 2048 / 2048 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 07:19:34Z |
| `sense45.jsonl` | `v2-p-sense-fleet-s45.jsonl` | sensenova-9b | `sense_fleet` | 45 | 2048 / 2048 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 03/12/2026 07:26:54Z |
| `sense8k42.jsonl` | `sense91-on8192-s42.jsonl` | sensenova-9b | `sense_fleet` | 42 | 8192 / 4096 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 05/12/2026 04:49:21Z |
| `sense8k43.jsonl` | `sense91-on8192-s43.jsonl` | sensenova-9b | `sense_fleet` | 43 | 8192 / 4096 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking True | 05/12/2026 04:59:08Z |
| `senseoff42.jsonl` | `v2-p-sense-prod-s42.jsonl` | sensenova-9b | `sense_prod` | 42 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking False | 03/12/2026 06:50:57Z |
| `senseoff43.jsonl` | `v2-p-sense-prod-s43.jsonl` | sensenova-9b | `sense_prod` | 43 | 16384 / 16384 | temperature 1.0, top_p 0.95, top_k 20 | enable_thinking False | 03/12/2026 06:44:19Z |
