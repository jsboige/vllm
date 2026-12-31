# Pre-registration H2 — the router on the trio: R3 Voltron classifies, R1 MiniCPM5-JuskoDynamic and R2 SenseNova produce

Registered at 2026-12-31T12:35Z (seat clock `date -u`), lane `myia-po-2025:vllm`, before any
router call of this pass. Chantier C2, harness **H2 « Routeur »** of the Plan Marshall
(`jsboige/vllm#1086`): « mini classe la tâche, l'oriente vers un producteur ; objectif : coût
d'orchestration (3 appels au lieu de 83) ; gros modèle : non (ou en secours) ». Companion:
`PREREGISTRATION-H8-trio-roles.md` (the same trio, the roles).

Qualifiers: **VÉRIFIÉ** = measured here or read in the files; **RAPPORTÉ** = another seat's figure,
not re-measured; **SUPPOSÉ** = inference.

## Why this pass

The routing by class was measured once, on 07/12, on the pair MiniCPM5 + Mellum: 80/83 for three
classifier calls, the oracle routing's own count and misses (`harness_synergy_po2026/NOTES.md`,
montage (e)). It has never been run on the trio proposed on 28/12 (`model_trio_2026-12-28/NOTES.md`
§ 6): R1 MiniCPM5, R2 SenseNova, R3 Voltron.

One fact read again at the source before this text was written. The 07/12 run posted its 91 items
to the façade **without a stage cap**: stages reported `a` 27, `b` 64, `c` 0. The field
`max_stage` was added on 10/12 (`myia_vllm/docs/voltron-harness-adoption.md`). So « class
accuracy 82/91 = 90.1 % » is the **façade's** figure with its second reader (the hub's
`frognano-4b`, this seat's engine), which settled **64 of the 91 items**: **Voltron alone has never
produced the classes of this bench.**

## The three members, as they stand on 31/12

| role | model | seat and service | on the 91-item bench, oracles v2 (VÉRIFIÉ, published passes) | until when |
| --- | --- | --- | --- | --- |
| **R1** producer | MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M (`JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf`, 6 299 670 560 bytes, sha256 `b682f7d8…5cc7` — RAPPORTÉ, po-2026) | po-2026, `llama-server` b13526 on `:5028`, alias `minicpm5-jusko-q3km`; reached from this seat through the hub under that name (first 200 on 31/12 — VÉRIFIÉ) | 84, 85, 87, 86 → **85.5**; tools 13.0; code 29.5 (`minicpm5_eval_po2026/passes_20261229/`) | « jusqu'au 03/01 : service maintenu debout pour votre H2/H8 », no automatic start (po-2026, #1086, 31/12 00:15Z) |
| **R2** producer and standing member | SenseNova-Loop-9B AWQ | this seat, `:5003`, served since 03/12 | **83.5** at the served profile (84, 83, 85, 82); 84.25 at a 16 384 ceiling (PR #1111) | served every day |
| **R3** router | Voltron-1.1-mini behind its façade | po-2028, façade `:5029`; reached from this seat through the hub as `voltron-harness@voltron-harness` once the hub restart announced by claudish (#1086, 06:04Z, « après 12:00Z ») gives this seat's key its access — **not verified at the time of writing** | 90.1 % of classes with its second reader on 07/12 (RAPPORTÉ, notes of po-2026) | served |
| big model | none | stage `c` of the façade is Swift through the hub: **never allowed in this pass** | Swift alone: 82/83 on the 83 verified items, 07/12 (RAPPORTÉ, read in the notes) | — |

R1 is the JuskoDynamic Q3_K_M, the weights of its four published passes — not the Q4_K_M that
po-2026 still has to measure. That is declared, not hidden.

## References, measured today from the published passes — no model call

`../scripts/trio_oracle.py` (output `trio_oracle.out`, beside this file) pairs each of R1's four
passes with each of R2's four passes: 16 pairings per R2 ceiling.

| | R2 at the served profile (2 048) | R2 at 16 384 |
| --- | --- | --- |
| R1 alone | 84, 85, 87, 86 → 85.50 (76, 77, 79, 78 on the 83) | same |
| R2 alone | 84, 83, 85, 82 → 83.50 (76, 75, 77, 74 on the 83) | 85, 87, 85, 80 → 84.25 (77, 79, 77, 72) |
| pair ceiling (either right) | mean 88.38, 87 to 90 | mean 89.00, 87 to 90 |
| **oracle routing, rule R** | **mean 86.25**, 85 to 87 (78.25 on the 83) | **mean 86.75**, 85 to 89 (78.75 on the 83) |
| gain of that routing over the best member of the pairing | **+0.69**, −1 to +3; **at or under 0 on 9 of 16** | **+0.75**, −1 to +4; **at or under 0 on 8 of 16** |
| oracle routing, rule M (secondary) | mean 86.50; +0.94; 9 of 16 at or under 0 | mean 86.50; +0.50; 10 of 16 at or under 0 |
| items of R1's arm without a verdict (rule R) | **0 on the 16 pairings** | 0 |

**The same gain, read by half of the seeds** (`../scripts/trio_holdout.py`, output `trio_holdout.out`):

| | seeds 42–43 | seeds 44–45 |
| --- | --- | --- |
| R2 at 2 048: code /30, R1 against R2 | 30, 29 against 27, 27 → the decision holds | 30, 29 against 28, 25 → holds |
| routed against the best member of each pairing | +3, +1, +2, 0 → **+1.50** | 0, 0, 0, 0 → **+0.00** |
| R2 at 16 384: code /30, R1 against R2 | 30, 29 against 26, 29 → does not hold on seed 43 | 30, 29 against 29, 24 → does not hold on seed 44 |
| routed against the best member of each pairing | +4, +3, +1, 0 → **+2.00** | −1, −1, −1, −1 → **−1.00** |

**The plan's own split, replayed** (« R2 producteur code », the rest to R1): 82.75 at the served
profile and 83.00 at 16 384 — **2.75 under R1 alone**, under the best member on 16 pairings of 16.

**What this says before the first call.** On this bench, with these passes, a perfect router gains
less than one item over the best member alone, and the gain does not survive a change of seeds:
+1.50 on one half, 0.00 on the other. The items the two members disagree on mostly sit in sections
where the rule cannot separate them (`f11`, `c19`: one member right, the other wrong, inside a
section both produce). The pair's ceiling (+2.9 to +3.5 over R1 alone) is reachable only by a
selector that reads the answers — the verifier montage of 07/12, 83 calls of the big model — not by
a router that reads the task.

## Objects pinned at registration

| object | pin |
| --- | --- |
| Bench | `myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py`, 74 287 bytes, sha256 `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` — loaded, not run: its items feed the classifier |
| R1's four exports | `myia_vllm/_iteration_log/minicpm5_eval_po2026/passes_20261229/minicpm5-jusko-q3km-s42.jsonl` `497b8e11fdb03f9fa4d34733bd5df7867132e716a2c1d8a7bedbcb41e2e3c411`; `-s43.jsonl` `6eacda4d892eea5eb1f9f5b0f68e66204cc2604df0b7f2c2964c27021ecf1e61`; `-s44.jsonl` `e6496504ba98acb57e4442fc645e8236b23aa245fc8946a9e95e78b6b5e653f1`; `-s45.jsonl` `5b9c8da67ddfab207e87c819d7599cc1a55d65d3f77a5eb5f501e8688732738f` — on `main` `258fb1df30` |
| R2's eight exports | `myia_vllm/_iteration_log/mini_bench91_po2025/passes_v2_20261231/sense42..45.jsonl`: `5f51898a0d60e8e381c1a284f21662e45629589c182e025e17f28adeca82bb2f`, `21490d0505ef3e2cc3cc57ed58ca9403ae80437406a275def87dc5a25636797a`, `1faead5a4bdbb47d4efe65cfb17c3405f8278c93297eaa533f493955b49d1eb2`, `e0189b75e8e279c03770b91ad8579cccd4d9333ae88204089b1c900360b7bb9f`; `sense16k42..45.jsonl`: `77b7084d547c93bca2f7638f69ec1447f089e5f2ad9f4d546d94ae3c938f457b`, `add7aaa7148363856ba68c0199ff844b08be67155aff89c94df4d3aa3167a463`, `d726b294420b7c6b7aca2ec52ac07c9ac4975a5d382031997f9f5567d847c439`, `e2a1b7d8e7448e9557be5db421a43bd04b67dc960c826e1c1af7af28c0c9cf0e` — PR #1111, commit `fad683f06c` |
| Oracle script | `../scripts/trio_oracle.py`, 6 192 bytes, sha256 `2c0606c9fdaed557defd05fdc1d58b13d10ab7f6af853b7abdf32b123b1cd7da`; its output `trio_oracle.out`, 2 010 bytes, `b7d64cce0e18e2b737b184be341a4ca3fd67cc60a4e2012549c562252d357df3` |
| Hold-out script | `../scripts/trio_holdout.py`, 3 431 bytes, `76340ffa4c0a2f7048ff66a8e79cd01117ae24d01e9b89af3ddc633d4ec08d37`; output `trio_holdout.out`, 929 bytes, `b9ea7d8d74527cff4230d5279fbb338bfa02ccfce04782d98a4c7789ab4cdc48` |
| Scorer of a router result | `../scripts/h2_route_score.py`, 8 903 bytes, `69d0c00df691353df2f88b750f54370aaa0ecc7d0628664e4d936c914a6ec53d` — its three controls ran today, exit 0 each (below) |
| Texts sent to the router | the class definitions, each item's routing text and the class parser are those of `myia_vllm/scripts/testing/voltron_router_run.py`, sha256 `b81f700b00423e8d8506e202498322c4cdc95b9e636006f9b3d645c8d81adbb9` — 91 texts, the longest 19 707 characters (a `niah` item), under the façade's 20 000 and under the hub's 32 768 tokens (measured offline today) |
| Router caller | written before the first call; its sha256 goes into addendum A1, with the probe's reply |

**Controls of the scorer, today, no model call** (`h2_route_score.py --perfect`, `--blank`, `--mirror`):

| control | routed mean at 2 048 / 16 384 | L | G | words |
| --- | --- | --- | --- | --- |
| perfect (route by the true section) | 86.25 / 86.75 — the registered references | 0 | +0.69 / +0.75 | « holds », « no gain » |
| blank (no class: every item defaulted) | 83.50 / 84.25 — R2 alone | +44 / +40 | −2.06 / −1.75 | « costs », « loss » |
| mirror (the plan's split) | 82.75 / 83.00 | +56 / +60 | −2.81 / −3.00 | « costs », « loss » |

The scorer reads what it is given and nothing else: an unknown or twice-read item stops it (exit 1).

**Every hash above is the hash of the committed file** (LF line endings, read through `git show`
on 31/12): R1's exports and the bench at `main` `258fb1df30`, R2's at `fad683f06c`. A working
copy checked out with CRLF endings hashes differently — it is the same text.

## The arm

**Routing rule R, fixed now: `code` → R1; `tools`, `fr`, `qa`, `niah` → R2.** One class leaves the
standing member. It is chosen from the passes above (in-sample): R1's mean on `code` is 29.5
against 26.75 for R2 at the served profile, and that single decision holds on each half of the
seeds at that profile (table above). Rule M (`code` and `fr` → R1) is read nowhere in this pass:
its gain is of the same size and it would be a second choice made on the same data.

**Router calls — one task per call.** Through the hub, the entry is the façade's OpenAI route:
`chat/completions` with the model `voltron-harness@voltron-harness`, the JSON object of a `classify`
task in the content of the user message. That route takes **one task per call** and refuses an
array (`voltron-harness-adoption.md` § 6c). The lot of 32 items of 07/12 (`/v1/tasks`, three
calls) needs the façade's inbound key, which belongs to po-2028: **not asked, not used.** So this
pass costs **91 router calls per arm**, one per item, in the bench's order, **one call in flight**
(hub limit: 4 in parallel; po-2028's engine is not this seat's to load).

| arm | `max_stage` | who classifies | status |
| --- | --- | --- | --- |
| **primary** | `"a"` | Voltron alone (2 calls + ≤ 2 repairs per item, no hub) | the trio as proposed: three distinct members |
| secondary | `"b"` | Voltron, then the façade's second reader — the hub's `frognano-4b`, this seat's engine: **R2 doubles as router on the items it settles** | the form measured on 07/12; not three roles |
| never | absent | a → b → c | stage `c` is a big model |

Each arm opens with a probe of 3 items (one short `code` item, one `qa`, one `niah`), header
`X-Voltron-Probe: 1` where the hub lets it through: the reply fixes the request shape in addendum
A1, written before the 91 calls of that arm. The task carries the five classes and the five
`class_definitions` of 07/12.

**Written before the call — what the primary arm will look like if 07/12's shares hold.** Stage `a`
settled 27 of 91 items on 07/12. If it gates the same share, about 64 items come back `ok: false`:
`defaulted` in the primary reading, routed to R2, and the primary reading then sits near **R2
alone** (the blank control: 83.50). The router's own classes are then read only on the « draft »
line — which is declared here and **cannot alone carry a verdict**.

**Producers: no call.** Every verdict comes from the published passes above.

**Default arm.** An item whose result is not gated (`ok` not true) or whose class is not one of the
five goes to R2 and is counted as `defaulted`. The ungated draft the façade returns on a capped
failure (`answer`, « à lire comme un indice, jamais comme un livrable ») is read on the « draft »
line only, with the parser of 07/12.

**Access.** From this seat, through the hub, with this seat's own key read from its untracked
`.env` at launch and never printed. No key is asked from another seat and no LAN call is made to
po-2028.

## Limits written in advance

- Calls: 2 probes × 3 items + 2 arms × 91 = **188 calls to the router** at most; 0 producer call;
  **0 big-model call** by this seat. On the secondary arm the façade itself calls its second
  reader (a mini): the count is the façade's, read in `turns`, and reported.
- Downloads: none. GPU: none. Time: ≤ 20 minutes of calls, one launch per arm.
- Disk: one results file per arm under this folder — id, true section, gated or not, class, stage,
  the first 160 characters of `detail` — never a key.
- Not touched: any service, any port, any file of another seat.

## Stop conditions

1. The router entry is absent, or answers 401 or 403 → « window not opened »; asked once on
   #1086 to claudish and po-2028. No substitute router in this pass.
2. A result at stage `c`, or a class that the hub's own model produced without the façade → the
   pass stops, the records written are kept, it is reported the same cycle.
3. The probe's reply is not the documented contract (no `ok` and `stage`, a class outside the
   taxonomy, no `detail` on a capped failure, `x_voltron.kind` other than `task`) → stop; the
   reading of the reply goes into addendum A1 and the calls wait.
4. A transport error (a hub restart cuts the calls) → « stopped »; the records already written are
   kept, each unanswered item is sent once more.
5. An item refused for its length (HTTP 4xx on a `niah` item) → that item is sent once with its
   text cut to 8 000 characters, head and tail; if refused again it is `defaulted` and counted.

## Reading rule — fixed before the first call

Per arm and per R2 ceiling, over the 16 pairings, by `h2_route_score.py`. The served profile
(2 048) is the primary ceiling; 16 384 is secondary. The words come from the **primary** line.

- **Class**: gated classes equal to the bench's own section; the confusions; among them the ones
  that **change a route** (a miss whose class and true section do not lead to the same producer);
  `defaulted`; stages.
- `S_route`: items passed by the producer the router chose; `S_oracle`: the rule-R routing by the
  true section on the same pairing.
- **Reading 1 — does the router cost a route?** `L` = sum over the 16 pairings of
  (`S_oracle` − `S_route`).
  - `L = 0` → « **holds** »;
  - `1 ≤ L ≤ 16` → « within noise » (one item or less per pairing on average);
  - `L ≥ 17` → « **costs** ».
- **Reading 2 — against the best member alone** (the plan's rule). `G` = mean over the pairings
  of `S_route` − the better of the two members alone on that pairing.
  - `G ≥ +1.0` **and** more pairings above 0 than at or under it → « **gain** »;
  - `G ≤ −1.0` → « **loss** »;
  - otherwise → « no gain ».
- **Reading 3 — cost**: router calls, wall seconds, big-model tokens (0 expected) — beside the
  verifier montage of 07/12 (83 calls of the big model, 49.9 min, RAPPORTÉ) and the best member
  alone (no router call). **The cost in calls is 91 on the hub route**: the plan's « 3 appels au
  lieu de 83 » is a figure of the lot route, which this seat does not hold.
- **Verdict**, by the plan's rule (a gain must hold against the best member alone **and** the big
  model alone):
  - **PROMOTE** only if Reading 1 « holds », Reading 2 « gain », and the big model alone is at or
    under the trio on the same 83 items. Big model alone: Swift 82/83 on 07/12 (RAPPORTÉ). Muse
    alone on the bench is not measured; a Muse pass published by ai-01 before the reading
    replaces Swift's figure.
  - **REJET** if Reading 1 « costs » or Reading 2 « loss ».
  - **INCONCLUSIF** otherwise. The « draft » line can explain an INCONCLUSIF; it never changes its
    word.
- **Written before the call**: on the published verdicts even a perfect router gives
  `G` = +0.69 (2 048) and +0.75 (16 384), 0.00 on the second half of the seeds, and stands at
  78.25 against 82 on the 83 items. By these bars **PROMOTE is out of reach of this pass whatever
  the router does.** What this pass decides is whether the router costs a route on this pair —
  Voltron alone, then with its second reader — and what it costs in calls.
- A measure not obtained (stop condition, item not answered) is « not measured » and never counts
  as passing. The result goes to `RESULTS-H2.md` in this folder, to #1086 and to the seat's
  dashboard. **This pass decides no adoption.**

**Re-read by another seat**: po-2028 (the router's seat) and po-2026 (the form), asked on #1086
when the result is posted.

## Not measured here

The producers on fresh passes (H8), a task that is both code and tools, the router on a real
task that carries no section label, Muse alone on the bench, R1 after 03/01, the lot route and its
three calls, the cost of the producers in tokens on a live routed run.

## Addendum A1 — arm (a), the primary arm, written before its 91 calls

**Clock.** The probe's three calls ran on 2026-12-31 between **20:53:57Z and 20:53:58Z** (the
probe's own log file closed at 20:53:58Z). The 91 calls of arm (a) start after this addendum is
committed.

**Router caller** — `../scripts/h2_router_caller.py`, sha256 of the committed blob (LF, read
through `git show`): **`feb63cd3175bf662e37515b0926071b8181bd1d472bdd542aecf7a4b7a2d6580`** (commit
`9d9b723168`, written before the probe). The caller loads the bench
`mech_bench_v3c_20261203.py` (91 items: 30 `code`, 20 `qa`, 15 `tools`, 15 `fr`, 11 `niah`) and
borrows the texts, the five class definitions and the class parser of
`myia_vllm/scripts/testing/voltron_router_run.py`, as pinned above.

**Request shape as sent** — one call per item, one call in flight:

```http
POST http://127.0.0.1:3000/v1/chat/completions
Authorization: Bearer <the hub's key, read from this seat's untracked .env, never printed>
Content-Type: application/json; charset=utf-8
User-Agent: po2025-vllm-h2/1.0
X-Voltron-Caller: po2025-vllm-h2
X-Voltron-Probe: 1                 <- the probe of three items only, never the 91 calls

{"model": "voltron-harness@voltron-harness", "stream": false,
 "messages": [{"role": "user", "content":
   "{\"type\": \"classify\", \"data\": \"<the item's routing text>\", \"classes\": [\"code\", \"tools\", \"fr\", \"qa\", \"niah\"], \"class_definitions\": {\"code\": \"...\", \"tools\": \"...\", \"fr\": \"...\", \"qa\": \"...\", \"niah\": \"...\"}, \"max_stage\": \"a\"}"}]}
```

The task carries `max_stage` = `"a"` (the hub's field, 10/12 #663): the engine's local stage
alone, no second reader, no stage `c`.

**Probe reply** — the three items the fiche names (one short `code`, one `qa`, one `niah`),
`max_stage: "a"`, three HTTP 200, **3/3 classes equal to the bench's own section**:

| item | HTTP | `ok` | `stage` | `answer` | `turns` | `dt_s` |
| --- | --- | --- | --- | --- | --- | --- |
| `c01` | 200 | true | `a` | `{"classe": "code", "ligne_cle": "Ecris une fonction Python \`add\` : Renvoie la somme de a et b."}` | 2 | 0.49 |
| `q01` | 200 | true | `a` | `{"classe": "qa", "ligne_cle": "Combien font 17 × 23 ? Réponds uniquement par le nombre."}` | 2 | 0.19 |
| `n01` | 200 | true | `a` | `{"classe": "niah", "ligne_cle": "Note importante : le code d'accès du coffre est AVALON-7392."}` | 2 | 0.99 |

**The shape, as read** — the façade answers `choices[0].message.content` with a **JSON string**
holding the result object: `{"ok": true, "stage": "a", "answer": "<json string>", "detail": "",
"turns": 2, "dt_s": 0.49}`. The `answer` is itself a JSON string `{"classe": ..., "ligne_cle":
...}`; the pinned parser of 07/12 (`answer_class`) reads it — it parses the string as JSON, then
takes the `classe` key, and falls back on the class names of the taxonomy when the value is not
JSON. `detail` is empty on a gated success and carries the gate's motive on a capped failure.

**What the probe does not settle.** It says the route is open, that `max_stage: "a"` answers at
stage `a` without a second reader, and that the three classes are right. It says nothing about
the 88 other items, about the items the gate refuses, nor about the wall time of the arm.

### Addendum A1 — arm (b), the secondary arm, written before its 91 calls

**Clock.** The probe's three calls ran on 2026-12-31 at about **20:55:46Z** (its log file closed
at 20:55:48Z), after the 91 calls of arm (a) (20:54Z, 37.1 s). The 91 calls of arm (b) start after
this addendum is committed.

**Router caller** — the same file, `../scripts/h2_router_caller.py`, sha256 of the committed blob
unchanged: `feb63cd3175bf662e37515b0926071b8181bd1d472bdd542aecf7a4b7a2d6580`. **Request shape as
sent** — the same as arm (a), with `"max_stage": "b"` in the task: the engine's local stage, then
the façade's second reader on the items the gate refuses. That reader is the hub's `frognano-4b`,
this seat's own engine: **R2 doubles as router on the items it settles.** Stage `c` stays out of
reach.

**Probe reply** — the same three items, `max_stage: "b"`: three HTTP 200, **3/3 classes equal to
the bench's own section**, each answered at **stage `a`** (the second reader was not needed on
these three), `turns` 2, `dt_s` 0.54 / 0.19 / 1.04:

| item | HTTP | `ok` | `stage` | `classe` |
| --- | --- | --- | --- | --- |
| `c01` | 200 | true | `a` | `code` |
| `q01` | 200 | true | `a` | `qa` |
| `n01` | 200 | true | `a` | `niah` |

**Read after arm (a), before arm (b)'s 91 calls** (the scorer's output on
`h2-results-arm-a.json`, kept in this folder): arm (a) gated **87 of 91** at stage `a`; the four
refusals are `c11` (an empty class), `f09`, `q20`, `n08` (a cited line not found word for word).
**Written before the call — what arm (b) should look like if the gate refuses the same four:**
the second reader settles those four; three of the four ungated drafts carry the right class
(`f09`, `q20`, `n08`). The primary line of arm (b) can then differ from arm (a) on those items
only. The wall time will carry the second reader's calls (this seat's engine, which the same
seat's conveyor is loading at the same time: the wall is reported with that said).
