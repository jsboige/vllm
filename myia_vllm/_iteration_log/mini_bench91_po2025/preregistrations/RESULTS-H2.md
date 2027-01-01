# H2 — the router on the trio: result

Played on 2026-12-31, seat clock (`date -u`), lane `myia-po-2025:vllm`, as pre-registered in
`PREREGISTRATION-H2-routeur-trio.md` (registered 12:35Z, merged to `main` 20:52Z = `6a9d4aa0c3`,
before any call). Chantier C2 of the Plan Marshall (`jsboige/vllm#1086`).

Qualifiers: **VÉRIFIÉ** = measured here or read in the files; **RAPPORTÉ** = another seat's figure,
not re-measured; **SUPPOSÉ** = inference.

## The word

**INCONCLUSIF**, on both arms and both ceilings of R2 — by the rule fixed before the first call:
Reading 1 « holds », Reading 2 « no gain ». Neither PROMOTE (which asks for « gain ») nor REJET
(which asks for « costs » or « loss »).

In one line: **the router costs no route on this pair, and gains what a perfect router gains —
less than one item over the best member alone.** That is the figure written before the call
(+0.69 / +0.75); the router reached it exactly.

## What was run (VÉRIFIÉ)

| | the caller's clock (UTC) | the hub's journal: first .. last request (UTC) | requests | wall | errors |
| --- | --- | --- | --- | --- | --- |
| probe, arm (a), `max_stage: "a"` | 20:53:57Z | 20:53:57Z, .12 .. .87 | 3 | — | 0 |
| 91 items, arm (a) | after 20:54:38Z (addendum A1 committed) | 20:54:41Z .. 20:55:17Z | 91 | 37.1 s (0.41 s per item) | 0 |
| probe, arm (b), `max_stage: "b"` | about 20:55:46Z | 20:55:46Z, .28 .. 20:55:47Z, .11 | 3 | — | 0 |
| 91 items, arm (b) | after 20:56:05Z (addendum A1 committed) | 20:56:10Z .. 20:56:56Z | 91 | 47.7 s (0.52 s per item) | 0 |

**188 calls to the router — the registered maximum (2 probes × 3 + 2 arms × 91) —, 0 producer
call, 0 big-model call by this seat.** No stop condition fired: no 401 or 403, no stage `c` (stages
read: `a` 91 on arm (a); `a` 87 and `b` 4 on arm (b)), the probe's reply was the documented
contract, no transport error, no item refused for its length.

Caller: `../scripts/h2_router_caller.py`, sha256 of the blob
`feb63cd3175bf662e37515b0926071b8181bd1d472bdd542aecf7a4b7a2d6580`. Through the hub
(`/v1/chat/completions`, model `voltron-harness@voltron-harness`), one task per call, one call in
flight, the bench's order. The records are `h2-results-arm-a.json` and `h2-results-arm-b.json` in
this folder; the scorer's outputs `h2_score_arm_a.out` and `h2_score_arm_b.out`.

**When the caller was committed** (corrected on 2027-01-01, on po-2028's reading; this paragraph
said « committed before the probe »). The file was **written** before the probe — it ran it — and
**committed at 20:54:15Z (`9d9b723168`), 18 s after the probe's first request reached the hub**
(20:53:57Z). Its hash went into addendum A1 at 20:54:38Z; the first of the 91 requests of arm (a)
reached the hub at 20:54:41Z, so both arms ran on the committed file. No commit after `9d9b723168`
touches the caller (read in the branch on 2027-01-01: the log of that path since that commit is
empty). The repository holds no timestamp of the write; the hub's journal dates the requests.

**Requests against records** (VÉRIFIÉ on 2027-01-01 between 04:58Z and 05:08Z, on the hub's journal of this seat —
`docker logs --timestamps claudish-proxy`, whole since the hub's start at 19:46:21Z; asked by
po-2028). The caller counts **records**, one per item, and its printed `calls` is that number. It
sends one HTTP request per item — and a second one, without a trace in the record, when the hub
answers 400 by a text to an item longer than 8 000 characters: that request carries the first and
the last 4 000 characters of the text (`cut`, line 102). The branch was reachable: the 11 items of
the section `niah` run from 12 977 to 19 707 characters, and no other item exceeds 400. **It did
not fire.** The journal holds **188 requests carrying `ua=po2025-vllm-h2/1.0`, and no others** in
the life of the hub: 3, 91, 3 and 91, at the hours of the table. Each has its arrival line, its
reply line (`closed=true stop=end_turn`) under the same request number and its `done` line; no
error line of the journal carries one of those numbers. The hub writes a request's arrival line
before its answer, an error included (read at the hub's start: two requests answered 404 keep
their line and their error line), so a request answered 400 would be counted here. **188 requests
for 188 records: each item was classified on its whole text, by one request.** The journal's sums
agree with the caller's walls: 35.5 s of replies on arm (a) for 37.1 s, 46.2 s on arm (b) for
47.7 s; three requests lasted 2 s or more on the hub's side (2.1 s, 3.7 s, 8.5 s). One limit: the
journal echoes 200 characters of a body, so it shows neither the length of a text nor a header.

## The classes (VÉRIFIÉ, the registered scorer)

| | arm (a), Voltron alone | arm (b), with the second reader |
| --- | --- | --- |
| stages | `a` 91 | `a` 87, `b` 4 |
| gated | 87 / 91 | 91 / 91 |
| gated class equal to the bench's section | **75 / 91** (82.4 %) | **79 / 91** (86.8 %) |
| gated misses that change a route | 0 | 0 |
| `defaulted` (no usable class) | 4 | 0 |
| ungated draft equal to the section (the « draft » line) | 78 / 91 | 79 / 91 |

**The misses, both arms, the same twelve**: `tools` read `qa` × 6 (`t03`, `t04`, `t05`, `t08`,
`t11`, `t13`), `tools` read `fr` × 1 (`t06`), `fr` read `qa` × 2 (`f01`, `f11`), `qa` read `fr` × 3
(`q04`, `q10`, `q18`). **All twelve sit inside the group rule R sends to R2** (`tools`, `fr`,
`qa`): the router misreads the section and still picks the producer the true section picks. That
is why no miss changes a route.

**The one class that leaves R2 is `code`, and it held**: 29 of 30 `code` items gated `code` on
arm (a), 30 of 30 on arm (b).

**The four refusals of the gate on arm (a)** (`max_stage: "a"`): `c11` (an empty class), `f09`,
`q20`, `n08` (a cited line not found word for word). On arm (b) the façade's second reader settled
those four, **4/4 equal to the section** (`c11` `code`, `f09` `fr`, `q20` `qa`, `n08` `niah`).

**One route did change on arm (a), by default**: `c11`, a `code` item, had no class and went to
R2. It cost nothing: R2 passes `c11` on each of its eight published passes, as does R1 (read in the
exports). The scorer counts a « change » among gated misses only; the line above says the rest.

## The readings (VÉRIFIÉ, `h2_route_score.py`, 16 pairings per ceiling)

Rule R: `code` → R1 (MiniCPM5-JuskoDynamic, po-2026's four passes), the rest → R2 (SenseNova, this
seat's four passes per ceiling). The words come from the **primary** line.

| R2 ceiling | reading | arm (a) | arm (b) |
| --- | --- | --- | --- |
| 2 048 (the served profile) | routed, mean (min–max) | 86.25 (85–87) | 86.25 (85–87) |
| | on the 83 | 78.25 | 78.25 |
| | **L** = oracle routing − routed | **+0**, sixteen zeros → « **holds** » | **+0** → « **holds** » |
| | **G** = routed − the better member | **+0.69** (−1 to +3); 7 pairings above 0, 9 at or under → « **no gain** » | **+0.69**, 7 / 9 → « **no gain** » |
| 16 384 | routed, mean (min–max) | 86.75 (85–89) | 86.75 (85–89) |
| | on the 83 | 78.75 | 78.75 |
| | **L** | **+0** → « **holds** » | **+0** → « **holds** » |
| | **G** | **+0.75** (−1 to +4); 8 / 8 → « **no gain** » | **+0.75**, 8 / 8 → « **no gain** » |

The « draft » line reads the same on both arms (arm (a): 78 equal to the section, 1 defaulted; the
routed means, L and G unchanged).

**The router reproduces the oracle routing of rule R on the published passes.** The perfect
control of the registration gives the same two lines: 86.25 / 86.75, L = 0, +0.69 / +0.75. On the
22 items where the two members disagree on at least one pairing (read in the exports: 8 `code`,
7 `tools`, 6 `fr`, 1 `qa`), the router's class always leads to the producer the true section leads
to — on arm (a) with the one default on `c11`, which both members pass.

## The cost (VÉRIFIÉ, reading 3)

- **91 router calls per arm on the hub route — 91 requests, counted in the hub's journal.** The
  plan's « 3 appels au lieu de 83 » is a figure
  of the lot route (`/v1/tasks`, 32 items a call), which needs the façade's inbound key and was
  not asked: the OpenAI route takes one task a call.
- Wall: 37.1 s (arm a), 47.7 s (arm b), one call in flight. **Big-model tokens: 0** (no stage `c`
  on either arm). Beside the verifier montage of 07/12: 83 calls of the big model, 49.9 min
  (RAPPORTÉ); the best member alone makes no router call.
- **Second reader, arm (b): 4 items answered at stage `b`** (this seat's engine, through the hub).
  Its number of calls is read from the stage only: the caller kept the registered fields and **not
  `turns`** — not measured. The 10.6 s between the two walls carry those four answers; how much of
  it the same seat's conveyor added by loading that engine during the arm is not measured.
- **The adoption counter of the router's seat**: the six probe calls carried `X-Voltron-Probe: 1`,
  the 182 others did not. Whether the hub forwards that header is not known here — its journal
  echoes no header —, so po-2028's counter holds 182 or 188 tasks of this pass.

## What changed against the fiche's premise

The fiche wrote: « Voltron alone has never produced the classes of this bench » — on 07/12 the
façade settled 27 of 91 at stage `a` and 64 with its second reader (RAPPORTÉ, the notes of
po-2026). **Today Voltron alone gated 87 of 91 at stage `a`**, without a second reader, and 75 of
its gated classes equal the section. The two figures do not share a mount: 07/12 posted lots of 32
items through `/v1/tasks` with the façade's inbound key; this pass sent one task a call through the
hub. Which of the two differences explains the gate's share is **not measured**.

Class accuracy for class accuracy's sake is lower today (75 / 91 at stage `a` alone, 79 / 91 with
the second reader) than the 82 / 91 RAPPORTÉ for 07/12. On rule R that difference is inert: the
twelve misses are between sections that lead to the same producer.

## Not measured here

- **The repeatability of the router**: one run per arm, as registered. The bench's own rule («
  never a single pass », floor of noise 7) was not applied to the classifier.
- The lot route and its three calls; `turns` of the second reader; the router on a real task that
  carries no section label; a task that is both code and tools.
- The producers on fresh passes (that is H8); Muse alone on the bench; R1 after 03/01.
- Which mount difference explains 27 against 87 gated at stage `a`.

## What this pass decides

**No adoption** — the fiche says so, and the word is INCONCLUSIF. Two facts are now measured for
the plan's chantier C2:

1. **A router that reads the task is harmless on this pair** (L = 0 on both arms): on this bench
   its errors fall between sections that share a producer.
2. **It is not where the gain is.** The pair's ceiling is +2.9 to +3.5 over R1 alone (87 to 90
   against 85.5, read in the exports); a router by class reaches +0.69 / +0.75 at most, and that
   gain does not survive a change of seeds (written before the call: +1.50 then 0.00 at 2 048).
   The items that separate the members are settled by a selector that **reads the answers**, not
   the task.

**Re-read by another seat**: po-2028 (the router's seat) and po-2026 (the form), asked on #1086
with this result.
