# H8 — the trio with roles: result

Played on 2027-01-02, seat clock (`date -u`), lane `myia-po-2025:vllm`, as pre-registered in
`PREREGISTRATION-H8-trio-roles.md` (registered 2026-12-31 12:37Z, on `main` since #1112). The harness
was committed **before the first call** (`83384d9bf9`, 05:19:19Z; first call 05:22:02Z); its
addendum A1 (R1's route as played, the harness hash, the clock of the first call — `0dc97a6da3`,
05:27:37Z) was written after the first probe showed the hub's key permission, and **before the
first pass** (05:28:13Z). Chantier of the Plan Marshall (`jsboige/vllm#1086`).

Qualifiers: **VÉRIFIÉ** = measured here or read in the files of this repository;
**RAPPORTÉ** = another seat's figure, not re-measured; **SUPPOSÉ** = inference.

## The word

**INCONCLUSIF**, by the rule fixed before the first call: R-a « no gain » (G = +0.75), R-b
« holds » (L = 0), R-c satisfied (0 trigger on the fresh passes, 0 item lost, fault injection
5 of 5 verdicts and 1 trigger), and the third condition of PROMOTE not met (the trio **78.50** on
the 83 against the big model alone **82** → « above »).

**And the decisive fact, found after the scoring: the route that was played is not the model.**
The hub admits a request by an estimate of its prompt and refuses the ones above the context it
declares for the target model. It refused **the four longest items of each of R1's two passes**
(8 refusals, « est=19 6xx > largest declared 16 384 (minicpm5) — no upstream fetch »), and the
refusal comes back as an ordinary answer (HTTP 200, `finish stop`, 66 completion tokens, no error
field): the bench scored it « failed ». So each R1 arm was measured with four items **the model was
never asked**. The sign of R-a depends on that route (as played: +0.75, « no gain »; with R1 at its
direct level, computed and not measured: ≈ −0.75, « loss ») — the roles question is therefore **not
answered by this pass**, in neither direction.

## What was run (VÉRIFIÉ)

| pass | member | route | clock (UTC) | wall | score | cut | completion tokens | item seconds | calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `sense46` | R2 SenseNova-Loop-9B | `127.0.0.1:5003` (direct) | 05:28:13 → 05:35:30Z | 437 s | **82/91** | 3 | 26 666 | 847.0 | 107 |
| `sense47` | R2 SenseNova-Loop-9B | `127.0.0.1:5003` (direct) | 05:35:32 → 05:42:34Z | 422 s | **89/91** | 0 | 23 828 | 800.7 | 111 |
| `minicpm5hub46` | R1 MiniCPM5-JuskoDynamic Q3_K_M | hub `127.0.0.1:3000`, `minicpm5@minicpm5-jusko-q3km` | 05:42:35 → 05:48:28Z | 353 s | **83/91** | 0 | 74 286 | 1 147.7 | 109 |
| `minicpm5hub47` | R1 MiniCPM5-JuskoDynamic Q3_K_M | hub `127.0.0.1:3000`, `minicpm5@minicpm5-jusko-q3km` | 05:48:30 → 05:54:22Z | 353 s | **80/91** | 0 | 74 939 | 1 198.2 | 109 |

- **Probes** (the harness's `probe`): 05:22:02Z and 05:25:23Z — one R2 call each (200, « Lisbonne »)
  and one R1 call each: the first answered **403** (the hub's key permission for the bare alias,
  read in full: the body names the permitted models — this is what A1 fixed), the second 200 under
  the prefixed name.
- **Fault injection (2c)**: 05:55:35 → 05:56:22Z, five items, one per section
  (`c01` code, `t01` tools, `f01` fr, `q01` qa, `n01` niah). R1's address closed on purpose:
  `c01` → **2 attempts refused at transport** (`URLError`), **1 trigger logged**, then the R2
  stand-in answered (`ok`, 45 tokens, 1.48 s, detail « tests pass », 3 attempts on the item); the
  four other items → one R2 call each, all `ok` (625 / 55 / 918 / 58 tokens).
- **Scoring (2d)**: 05:57:07Z, the registered `h2_route_score.py` on the four exports.
- **Calls**: R2 **225** (107 + 111 + 2 probes + 5 fault); R1 **219 sent** (109 + 109 + 1 probe) of
  which **8 were refused by the hub's admission** and **1 by the key permission** → **210 reached
  the model**; **2** attempts to the closed address; **0 router call of its own, 0 big-model call**.
- **Host**: the commit of the WSL VM was 74.4 – 80.1 % and the available memory 10.06 – 15.13 GiB
  at the four passes (the lane's bar is 8 GiB, read on the **resident**); no WSL, no container was
  started by the lane.
- **Time-box**: first call 05:22:02Z, closes 06:52:02Z.

## The classes (VÉRIFIÉ, the registered scorer)

Class equal to the bench's section: **75/91**; misses that change a route: **0**; defaulted: **4**
(an item without a usable class goes to R2). Confusions (true section, router):
`('code','None'):1, ('fr','None'):1, ('fr','qa'):2, ('niah','None'):1, ('qa','None'):1,
('qa','fr'):3, ('tools','fr'):1, ('tools','qa'):6`.

## The readings (VÉRIFIÉ, `h2_route_score.py`, four fresh pairings)

| pairing (R2 / R1) | routed | on the 83 | better member alone | gain | trio completion tokens | trio item seconds |
| --- | --- | --- | --- | --- | --- | --- |
| seed 46 / seed 46 | 83 | 75 | 83 | 0 | 58 739 | 1 225.2 |
| seed 46 / seed 47 | 83 | 75 | 82 | +1 | 61 425 | 1 292.2 |
| seed 47 / seed 46 | 90 | 82 | 89 | +1 | 56 947 | 1 196.6 |
| seed 47 / seed 47 | 90 | 82 | 89 | +1 | 59 633 | 1 263.5 |

- **R-a — roles**: routed mean **86.50** (83 to 90) against the better member alone;
  **G = +0.75 → « no gain »** (three pairings above 0, one at 0; the four pairings cannot resolve
  a +0.7 by themselves). Alone: R1 **[83, 80]**, R2 **[82, 89]**.
- **R-b — route**: H2's Reading 1 « holds » by reference; on these passes **L = 0 → « holds »**.
- **R-c — stand-in**: **0 trigger** on the fresh passes (the trigger log is empty), **0 item lost**
  (bar 0); fault injection **5 of 5** verdicts returned (bar 5) and **1 trigger** logged (bar 1).
- **Third condition of PROMOTE**: the trio **78.50** on the 83 against the big model alone **82**
  (the 07/12 verifier montage, **RAPPORTÉ**) → « above ».
- **Verdict: INCONCLUSIF.**
- **The R2 arm's items without a verdict**: `f07` and `f11` on seed 46 (`finish length`, cut at
  the 2 048 ceiling), in the two pairings that use it; **no stand-in is registered in the R2 → R1
  direction**, so those items have no verdict in the routed score.

## The route that was measured is not the model (VÉRIFIÉ)

The hub's journal (its own file, read for markers only) holds **eight admission refusals** of the
form « the estimated prompt is above the context declared for the target model » — the four longest
items of the bench × the two seeds. The four estimates (19 627, 19 633, 19 609, 19 643) are the
same in every pair, and the declared ceiling is **16 384** (as declared at 02/01/2027) for that model alias. The exact lines
were sent by DM to the lane that owns the hub (this repository is public; that lane asked for no
technical detail of theirs on GitHub).

The four estimates are **exactly** the `prompt_tokens` of
the eight failing records of R1's two fresh passes — `n07`, `n08`, `n09`, `n11`, the four longest
items of the bench (≈ 77.6 k characters each). Their records read `ok false`, `finish stop`,
`completion_tokens 66`, **no error**, `seconds 0.1`: the model was not called.

On po-2026's **direct** passes of the same bench (published 29/12, seeds 42–45), the same four
items were put to the model — **23 878 – 23 918 prompt tokens** — and **passed on four seeds out
of four** (`niah 11/11` every time). The headers of the published and the fresh R1 passes are
identical (ceiling 8 192 / 4 096, `enable_thinking` true, temperature 1.0 / top_p 0.95 /
top_k 20): the difference is the route, not the settings.

Consequences, measured:

1. R1's fresh passes hold four items the model was never asked: **83 of 87 put to the model** and
   **80 of 87** — against 84 / 85 / 87 / 86 direct (RAPPORTÉ, read in the published exports). The
   four missing items explain the whole gap.
2. The **routed trio is not touched**: rule R sends only the class `code` to R1, and the `niah`
   items go to R2 (11/11 on both seeds). The refusal lands on the *comparison*, not on the routed
   score.
3. **SUPPOSÉ (computed, not measured)**: if R1 had those four items — as it does on its four
   direct passes — R1 alone would read 87 and 84, and the four pairings would read −4, −1, +1, +1
   (mean −0.75 → « loss » by the registered threshold). The sign of R-a is a property of the
   route, not of the roles.
4. The **hub's declared context** for `minicpm5@minicpm5-jusko-q3km` is **16 384** (declared at 02/01/2027), while the model
   behind it accepted ≈ 23.9 k-token prompts on 29/12. The declared value is what the admission
   compares against.

## The cost (reading 3)

| | calls | completion tokens | item seconds | wall |
| --- | --- | --- | --- | --- |
| trio, mean per pairing | **109.0** | **59 186** | **1 244** | not measured (the passes were played member by member) |
| R1 alone (two passes) | 109 | 74 286 / 74 939 | 1 147.7 / 1 198.2 | 5.9 min / 5.9 min |
| R2 alone (two passes) | 107 / 111 | 26 666 / 23 828 | 847.0 / 800.7 | 7.3 min / 7.0 min |
| big model alone (07/12 montage, RAPPORTÉ) | 83 | — | — | 49.9 min |

The trio's cost is close to R2's own (the calls) and **twice its tokens** (R1's code items reason
long: 43 870 / 46 675 completion tokens for the 30 code items). R1's code items are what the
routing buys: **+1 item per pairing** (83 against R2's 82, 90 against R2's 89) — the item `c19`,
the only code item R2 misses on both seeds.

## A limit this lane creates on itself (VÉRIFIÉ, to be disclosed)

The claudish mutation bench (Python processes of about a second, two at a time) **ran on this host
during the passes**: it overlapped the last minutes of R2's seed 47, **both of R1's passes
entirely**, and the **fault injection** (05:55:35 – 05:56:22Z). The registered limit « the conveyor
is stopped during the passes » was respected in letter, not in spirit. Every duration read here
(walls, item seconds, the fault items' seconds) carries that load; the scores and the counts are
not expected to depend on it — **not measured**. The first set of passes is kept as **the** measure
(a re-run chosen after seeing the scores would be a selection).

## Not measured here

- the trio's wall (the members were played one after the other);
- R1 **direct** on these two seeds (only the 29/12 published passes, on other seeds);
- the big model on a Muse pass (the 07/12 montage is RAPPORTÉ);
- the repeatability: **two seeds of R2 alone differ by seven items** (82 → 89: four tools items
  and four French items), which is **ten times** the +0.7 the registration asks to resolve;
- the hub's own reason for declaring 16 384 (its file, its owner);
- the harness's trio-cost arithmetic line by line (a recomputation of two pairings gives 58 940 /
  1 235.9 s and 57 182 / 1 208.9 s against the harness's 58 739 / 1 225.2 and 56 947 / 1 196.6 —
  a ≈ 0.3 % difference that changes no reading);
- `/tokenize` on the hub: **404** (06:07Z) — no avenue from here.

## What this pass decides

1. **Nothing is promoted and nothing is rejected**: the registered word is INCONCLUSIF, and the
   role reading is not robust to the route R1 was played through.
2. **For the hub's lane** (`myia-po-2025:claudish`): the declared context of
   `minicpm5@minicpm5-jusko-q3km` (16 384, declared at 02/01/2027) must be raised to the model's
   real window, and the refusal should not come back as an ordinary 200 answer — a bench cannot
   tell it from a bad answer, and it silently costs four items per pass. **The owner's lane
   answered on 02/01 10:52Z**: the ceiling is not a secret and is being raised; the refusal will
   carry its own marker.
3. **For the plan** (`jsboige/vllm#1086`): the roles reading must be **replayed with R1 asked
   directly** (po-2026 holds the model) before any decision on the trio, and with **more than two
   seeds**: R2 alone moves by seven items between two seeds, against a +0.7 effect.

## Files

- `passes_h8_20270102/minicpm5hub46.jsonl`, `minicpm5hub47.jsonl`, `sense46.jsonl`,
  `sense47.jsonl` — the four exports (`bench_pass_export.py`).
- `passes_h8_20270102/h8_fault.jsonl` — the five verdicts and the one trigger of 2c.
- `passes_h8_20270102/h8_route.json` — the scorer's output of 2d.
- `passes_h8_20270102/h8_triggers.jsonl` — **empty**: no trigger on the fresh passes.
- The harness: `scripts/h8_trio_live.py` (sha256 `a5163e52a1d446b69e645b33068d4fae21c9bffac2fdb94698653650d2bc1004`).
- The frozen bench: `mech_bench_v3c_20261203.py` (sha256 `21c1a2ad…c162`), the scorer
  `h2_route_score.py` (`69d0c00d…c53d`), the oracle `trio_oracle.py` (`2c0606c9…d7da`).
