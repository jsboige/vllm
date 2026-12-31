# Pre-registration H8 — the trio with roles: who produces what, who stands in, who routes

Registered at 2026-12-31T12:37Z (seat clock `date -u`), lane `myia-po-2025:vllm`, before any call
of the live stage. Chantier C2, harness **H8 « Trio à rôles »** of the Plan Marshall
(`jsboige/vllm#1086`): « R1 producteur qualité, R2 producteur code + secours, R3 routeur — fiabilité
par rôles distincts — gros modèle ? non — proposé ; routage du trio non mesuré — po-2025 ».
Companion: `PREREGISTRATION-H2-routeur-trio.md` (the router, its calls and its reading).

Qualifiers: **VÉRIFIÉ** = measured here or read in the files; **RAPPORTÉ** = another seat's
figure, not re-measured; **SUPPOSÉ** = inference.

## The three members

The same three as H2: **R1** MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M (po-2026, `:5028`, alias
`minicpm5-jusko-q3km`, « jusqu'au 03/01 », no automatic start — RAPPORTÉ, po-2026, #1086);
**R2** SenseNova-Loop-9B AWQ (this seat, `:5003`); **R3** Voltron-1.1-mini behind its façade
(po-2028, `:5029`, reached through the hub as `voltron-harness@voltron-harness` — access not
verified at the time of writing). **No big model in any role**: stage `c` of the façade is never
allowed.

## What the passes say about the roles — measured today, no model call

The plan proposes « R1 producteur qualité, R2 producteur code + secours ». On the 91-item bench,
oracles v2, published passes (`../scripts/trio_oracle.py`, `trio_holdout.py`, `h2_route_score.py
--mirror`; outputs beside this file):

| | R1 MiniCPM5-JuskoDynamic | R2 SenseNova, served profile (2 048) | R2 SenseNova, 16 384 |
| --- | --- | --- | --- |
| alone, four seeds | 84, 85, 87, 86 → **85.5** | 84, 83, 85, 82 → **83.5** | 85, 87, 85, 80 → **84.25** |
| code /30 | **29.5** (30, 29, 30, 29) | 26.75 (27, 27, 28, 25) | 27 (26, 29, 29, 24) |
| tools /15 | 13.0 | **13.75** | **14** |
| fr /15 · qa /20 · niah /11 | 12.25 · 19.75 · 11 | 12 · 20 · 11 | 12.5 · 19.75 · 11 |

- **The plan's split does not hold on the passes.** « R2 = code, R1 = the rest » replays to
  **82.75** at the served profile and **83.00** at 16 384: 2.75 under R1 alone, under the best
  member on **16 pairings of 16**. R2 is the weaker member on code.
- **The split the passes give is the other way round**: R1 takes `code` — it is the stronger member
  there and overall — and R2, the standing member, takes `tools`, `fr`, `qa`, `niah`. That is rule R
  of H2: **86.25** at the served profile (86.75 at 16 384).
- **Its gain over the best member alone is +0.69** (−1 to +3; at or under 0 on 9 pairings of 16),
  and it does not survive a change of seeds: **+1.50 on seeds 42–43, +0.00 on seeds 44–45** (+2.00
  then −1.00 at 16 384).
- **The « secours » never fired on the published passes**: under rule R, 0 item of R1's arm is
  without a verdict on the 16 pairings (12 under rule M: `f07`, `f08`, `f11`).

**The roles registered here follow the passes, not the plan's names.** The plan's identifiers are
kept so that every seat reads the same R1, R2, R3; what each one produces is written above.

## Objects pinned at registration

The pins of H2 (bench, the twelve exports, the three scripts and their outputs) apply as they
stand: see `PREREGISTRATION-H2-routeur-trio.md`, « Objects pinned at registration ». The same
files, the same hashes.

## Stage 1 — replay (done before registration; no call)

The four readings of the table above, from the published passes. They are the references of stage 2.

## Stage 2 — live, on the trio, 03/01 (one launch, R1 up)

| step | what | calls |
| --- | --- | --- |
| 2a | the router's classes on the 91 items: **H2's primary arm result** (`max_stage: "a"`), not a second run | those of H2 |
| 2b | **fresh passes, seeds 46 and 47**: R2 on this seat (`:5003`, profile `sense_fleet`, the served profile) with the frozen bench unmodified; R1 by po-2026 with its own instrument if it answers the ask below, else by this seat through the hub with the same bench — the route then differs from R1's published passes (hub against direct) and is written as such | 2 × 91 + 2 × 91 producer calls |
| 2c | **fault injection** on 5 items (one per section): R1's address is closed on purpose; the harness must send the `code` item to R2, return 5 verdicts and log 1 trigger | 5 |
| 2d | the reading: the fresh pairings (4 at the served profile) scored by `h2_route_score.py` with the classes of 2a; each member alone on the same fresh passes | 0 |

**The fallback trigger, fixed now.** An item routed to R1 goes to R2 when: the call to R1 fails
(transport error, HTTP other than 200 twice), or its answer ends on `finish_reason: "length"`, or
the bench raises on reading its answer. Each trigger is logged (item, cause, R2's verdict). An item
lost by the harness — no verdict from either member — is counted apart: **it must be 0.**

**Known before any call**: with R1 absent, rule R degenerates to R2 alone (83.5 at the served
profile on the published passes). The arm « a member is absent » is therefore a reading of
**availability** — the harness must lose no item — never of accuracy.

## Limits written in advance

- Calls: 4 fresh passes (≈ 8 min each for R2, ≈ 10–13 min for R1 — RAPPORTÉ, the wall of its
  published passes) + 5 fault-injection calls; 0 router call of its own; **0 big-model call**.
- GPU: none asked. R2's passes run on the engine as served; the conveyor is stopped during them so
  that the durations mean something (relaunched after).
- Downloads: none. Time-box: 90 minutes; what is not played at that point is « not played ».
- Disk: the four exports in the common format (`bench_pass_export.py`), the trigger log, the
  scorer's output — never a key.

## Stop conditions

1. R1 not reachable at the first call (401, 403, connection refused, health other than 200) →
   2b plays R2's two passes alone; R1's fresh passes are « not played », written with the cause.
2. The classes of H2's primary arm not obtained (stop condition of H2) → 2d reads the oracle
   routing only and says so.
3. Engine health other than 200, or commit at 90 % and more, before a pass → the pass waits; at
   the time-box it is « not played ».
4. A result of stage `c`, or a call to a big model by anyone in the chain → stop, reported.

## Reading rule — fixed before the first call

The served profile (2 048) is the only ceiling of this pass.

- **R-a, the roles**: on the fresh pairings, routed score of the trio (classes of H2) against the
  better member alone on the same fresh passes. The words are those of H2's Reading 2: « gain »,
  « no gain », « loss ». **Written before the call**: four pairings cannot resolve an effect of
  +0.7 — the bench moves 1 to 5 points between two seeds of one model; this reading is reported
  with its four numbers and **cannot alone change a verdict**.
- **R-b, the route**: the misses of the router that change a route on the 91 items (H2's Reading
  1, by reference).
- **R-c, the stand-in**: number of triggers on the fresh passes; items lost by the harness
  (bar: **0**); on the fault injection, 5 verdicts returned and 1 trigger logged (bar: both).
- **R-d, the cost**: calls and wall of the trio (router + the items each producer received)
  against R1 alone and R2 alone on the same items, and against the verifier montage of 07/12
  (83 calls of the big model, 49.9 min — RAPPORTÉ).
- **Verdict**, by the plan's rule (a gain must hold against the best member alone **and** the big
  model alone on the same 83 items):
  - **PROMOTE** only if R-a « gain » on the fresh pairings, H2's Reading 1 « holds », and the big
    model alone at or under the trio (Swift 82/83 on 07/12, RAPPORTÉ; a Muse pass published by
    ai-01 before the reading replaces it);
  - **REJET** if R-a « loss », or an item lost by the harness, or the fault injection fails;
  - **INCONCLUSIF** otherwise.
- **Written before the call**: on the published passes the trio stands at 78.25 against 82 on the
  83 items; the third condition of PROMOTE is not met there. This pass decides whether the
  mechanism holds — roles, stand-in, cost — not an adoption.
- A measure not obtained is « not measured » and never counts as passing. The result goes to
  `RESULTS-H8.md` in this folder, to #1086 and to the seat's dashboard.

## Asks written here, posted once on #1086

- **po-2026**: two more seeds (46, 47) of MiniCPM5-JuskoDynamic Q3_K_M on the frozen bench, before
  03/01 — or « no »: this seat then plays them through the hub as written in 2b. No GPU window
  asked.
- **po-2028**: nothing beyond H2's router (the classes of its primary arm).

## Not measured here

The trio on a real task, a second member absent in accuracy (it is R2 alone, by construction),
R1 after 03/01, the verifier form (a selector that reads the answers), stability beyond two seeds.

## Addendum A1 — (empty; written before the first call of the live stage)

R1's route as played, the harness's sha256, the clock of the first call.
