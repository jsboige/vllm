# Rust lot n°43 — `GameTheory-15g` and `GameTheory-16e` (31 Dec 2026)

**Published and fed on 31/12 at 04:46-04:51Z.** Issue **#36133** (`[Origami Rust] Lot « Rust · vllm
n°43 » …`, jsboige/CoursIA) carries one `[SPEC-DRAFT]` comment per notebook — **8244519229**
(`15g`) and **8244520489** (`16e`) — and one `[CLAIMED]` comment (**8244529857**, two paths). The
issue body names both `Cible :` paths and the two comment ids. Both comments were verified
byte-for-byte against their files after posting (23 768 and 28 705 chars). The two grains are in
`D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` (same line shape as lots 41-42: `claim`, `max_stage 5`,
`hold_pr`, `repair_rounds 3`, `timeout 5400`, `claim_late`, `meta_from`
`GameTheory-15-CooperativeGames-Rust.ipynb`). Gate at 04:50Z: **green** (5 running, 0 waiting, host
memory VERT, 28.0 GB available, commit 66.37 %).

The lot follows the coordinator's decision on TASK #32246 (`myia-ai-01:CoursIA`, 31/12 02:47:39Z):
**`15g` by option (a)**, **`16e` on §1-§9 only** (§10 leaves the portage). Both pages already have a
**C# twin** and **no Rust twin** on `origin/main`. Both read the disk (no figure, no network): the
15g reads the lake `assignment_lean` in cells 15 and 18 (and names the checkout's folder in cell 3),
the 16e reads nothing.

## Two generators, both already in the crate

| Source call | Cells | Crate member (read in `Config/rust/myia_nb/src/`) |
| --- | --- | --- |
| `random.Random(graine).choices(GROUPES, FREQUENCES, k=2)` (CPython's MT19937) | 15g cells 9, 10 | `myia_nb::pyrandom::PyRandom` — `new(seed)`, `random()`, `choices`, `choices_weighted` (`pyrandom.rs` l.36, 57, 183, 197) |
| `np.random.default_rng(2026)` then `rng.integers(0, 20, size=(4, 4))` | 15g cell 14 | `myia_nb::nprandom::default_rng(graine)` — `integers(bas, haut)` (`nprandom.rs` l.72, 264) |
| `random.Random(seed).choice` (4 true profiles, then 2 actions) | 16e cells 12 and the exercises | `PyRandom::choice` |

**Measured on 31/12** (`src/pyrandom.rs` blob `efa2d14cf933`, `src/nprandom.rs` blob
`01f4e91aa53a`, commit `b42286d5b6a2`; `origin/main` = `47c226cdd04c`):
- `choices_weighted` reproduces CPython's `choices` on cumulative weights: the six pairs of seed 193
  come out `A→B, B→A, AB→B, B→O, B→A, A→O` (10 edges, 2 cycles), and the 200 pools (seeds 0..199)
  give the five means `0.62, 2.30, 1.10, 1.10, 0.62`;
- `integers` draws the 500 matrices of seed 2026 in the same order: `ecart moyen 4.83`, `ecart max
  30`, `186 / 500`;
- `PyRandom::choice` replays `random.Random(seed).choice` on the 1 000 pairs of the 16e (4
  populations × 5 seeds × 50 pairs), fixing the seed-0 means `3.40 / 4.46 / 1.38 / 2.16`.

## The amorce and the coordinator's control — EXECUTED on the seat ai-01, 31/12

| | 15g (12 code cells) | 16e (16 code cells: 12 in §1-§9 + 4 §10 stubs) |
| --- | --- | --- |
| Cells compared, Rust vs committed outputs | **8 / 8 identical** (5 6 9 10 13 14 15 18) | **11 / 11 identical** (4 6 9 12 15 18 21 24 31 33 35) |
| Input changed in Python **and** in Rust | `GRAINE` 193 → 194 (cells 9, 10) | `u_row["o4"]["a"]` 3 → 1 (cell 6's payoff table) |
| Rust at the original input | 8/8 identical to committed | 11/11 identical to committed |
| Rust at the changed input | 8/8 identical to Python changed | 11/11 identical to Python changed |
| Cells that move | 9 and 10 (pairs, 5 edges / 0 cycles; the instance lines) | 15, 18, 21, 24 |
| Cells that do not move | 5, 6, 13, 14, 15, 18 | 4, 6, 9, 12, 31, 33, 35 |
| Agreement of the movement | 8 / 8 | 11 / 11 |

**`15g`, seed 194** — the six pairs become `A → O` (P0), `A → B` (P1), `A → O` (P2), `A → B` (P3),
`A → O` (P4), `AB → A` (P5, nobody): 0 compatible pairs, 5 edges, 0 cycles. **The five 200-pool
means do NOT move** (they are drawn with their own seeds 0..199): a port that moved them would have
tied the pools to the instance's seed. On the Python side cell 3 moves too (82 chars against 90):
it is declared `invariants`.

**`16e`, table changed** — `always_a` at seed 0 goes from mean `1.38` to `0.46` (stdev `1.51` →
`0.50`, gap `4.08` → `5.00`); the null means from `{0: 3.4, 1: 4.24, 7: 3.5, 42: 4.24, 99: 4.08}` to
`{0: 3.04, 1: 4, 7: 3.22, 42: 3.96, 99: 3.92}` and the global null from `3.8920` to `3.6280`; the
mean diffs from `+0.49 / -2.21 / -1.67` to `+0.75 / -3.07 / -1.41`; the §6 mean diff from `+2.700`
to `+3.820` (min `2.000` → `3.280`); the §7 `avg_diff_nul` from `+0.488 / -2.212 / -1.672` to
`+0.752 / -3.068 / -1.408`. **Form trap measured there**: a mean of integers whose division is exact
prints without a comma (`1: 4`). `SEEDS` and `N_PAIRS` cannot serve as the control: the §0 asserts
refuse them (`assert N_PAIRS == 50`) and stop the page.

## `GameTheory-15g-Capstone-Coalitions-Python.ipynb` — 25 cells, 12 of code (3, 5, 6, 9, 10, 13, 14, 15, 18, 21, 22, 23)

| Cell | What it does | What the twin must reproduce | Depends on |
| --- | --- | --- | --- |
| 3 | imports; `find_repo_root()` walks up to `MyIA.AI.Notebooks/GameTheory/assignment_lean` | **the Rust twin announces its own environment** (crate `myia_nb`, lake found) — `invariants` row | **the directory the kernel ran in** |
| 5, 6 | `VotingGame`, Banzhaf, a transposed `pandas` frame | the 7-line table of cell 6 (`to_string()` of a transposed frame: right-aligned numbers, `False`/`True`) | nothing random; the **layout** is given character by character in the spec |
| 9 | `random.Random(193)`, six pairs, a `networkx.DiGraph`, cycles and chains | the 6 `P%d : %-2s -> %-2s   %s` lines, `Paires compatibles dans le pool : 0`, `Aretes : 10 \| cycles : 2` | MT19937, the crate |
| 10 | greedy cycles-then-chain against an exhaustive optimum, on the instance and on 200 pools (seeds 0..199) | 5 scenario lines and 5 means: 0.62, 2.30, 1.10, 1.10, 0.62, each with `pools ou l'optimum fait mieux : 0` | MT19937, the crate |
| 13 | Kuhn-Munkres in exact integer arithmetic, a greedy assignment, the 3×3 matrix `C3` | `Glouton` and `Munkres` at 5, `Ecart glouton - optimum : 0` | nothing random |
| 14 | 500 seeded 4×4 matrices | `ecart moyen glouton - optimum : 4.83`, `ecart max : 30 \| matrices ou le glouton est optimal : 186 / 500` | PCG64, the crate |
| 15 | dual certificate, then **reads** `Assignment/KuhnMunkres.lean` | `Potentiels duaux u : [3, 2, 2] \| v : [0, -2, 0]` … and `API exposee par KuhnMunkres.lean : ['EqEdge', 'kuhn_munkres_correct', 'dualFeasible_tighten']` | **the lake's sources on the checkout** |
| 18 | inventory of the lake's `*.lean` files (the `_en` twins set apart), comment-stripped `sorry` count | the 5-row table (`Counting`, `Definitions`, `Duality`, `KuhnMunkres`, `Optimality`) and `Totaux FR : 9 theoremes, 7 definitions, 0 sorry \| jumeaux _en : 5` | **the lake's sources**; the `to_string(index=False)` layout |
| 21, 22, 23 | three exercise stubs | `Exercice 1 a completer : jeu_de_rupture()` and the two others | nothing |

Tolerances table of the 15g spec: one `invariants` row (cell 3) and one documentation row; the
eight other compared cells and the three exercises are strict, byte for byte. No pair fiche existed
for this page (measured); the delivery PR creates it (`rust_twin_registry.py write --rust …`) and
the parity attestation after the commit. README row 154 gains ` · [Rust](…)` after the C# link.

## `GameTheory-16e-Populations-Othman-Sandholm-Python.ipynb` — 46 cells, **16** of code

Corrected on 31/12: the earlier reading of this file said 18 code cells; the enumeration gives
**16** — in the portage **1, 4, 6, 9, 12, 15, 18, 21, 24, 31, 33, 35** (12) and out of it **37, 39,
41, 43** (4).

- **Out of the portage (§10, the coordinator's decision)**: cells 36 to 44. The four code cells stay
  in the twin **as screens printed at their indices** (one line each: « §10.<n> — non porte dans ce
  jumeau … »), declared by one `invariants` row in the Tolerances table (`| 37, 39, 41, 43 | … |
  invariants | … |`); their text is never compared. No network, no key, no clock, no thread pool.
- **The engine is in the notebook** (cell 6, copied from the pilot without an import); the port
  rewrites it and **replays the control cases with their values**: 4 SW asserts (7; 4 and 2; 6 and
  5; 5 and 4) and 8 dominance asserts.
- Frozen protocol: seeds `{0, 1, 7, 42, 99}`, `N_PAIRS = 50`, four true profiles with uniform
  probabilities, four scripted populations (`uniform_random`, `always_a_prime`, `always_a`,
  `byzantine`), verdict threshold ±0.1 around the null. The asserts and their messages are kept.
- Draws: per pair **one** `choice` on the four true profiles, then — `uniform_random` only — one
  `choice` on the two actions for the row, one for the column.
- **Prose rewritten** (the only prose the port changes; list in the spec): cell 0 (the v2 scope
  paragraph, the acceptance lines), 26 (the v2 bullet and paragraph), 27 (the four §10 table rows
  and the v2 mentions in the criteria), 28 (the whole « Écarts v2 (§10) » subsection), 29 (the v2
  sentence), 36/38/40/42/44 (each replaced by its title and one line saying the section is not
  ported), 45 (the v2 block, the « Réserves maintenues » paragraph, questions 3 and 4). Cells 25
  stays unchanged. The `See #19883. See #15397. See #15399.` lines stay.
- **Incoming link**: the source's « **Jumeau C#** → … » line (cell 45) receives a « **Jumeau
  Rust** → … » line; README row 331 gains ` · [jumeau Rust](…)`. The pair fiche
  `gametheory-16e-populations-othman-sandholm-c.yaml` exists (`native-both`) and is extended by the
  delivery.

## First verdicts and the operator repair of the 16e (31/12, 05:28Z on)

**`15g` — `verify-error` at 05:28Z; not a defect of the port.** The harness's critic call came back
as a 429 (`RateLimitError`, « Usage limit reached »): the model budget of the five-hour window was
spent. The scheduler re-offered the grain by itself: attempt 2 **running since 05:47:38Z**.

**`16e` — `verify-reject` at 05:39Z, then `needs-operator`, reason `contested-major-maintained`
(round 2).**

- Three `major` findings, all true, one cause in the code. The builder had **weakened the §0 freeze**
  — cell 4 no longer held the source's six assertions but size and bound checks (`SEEDS.len() >= 4`,
  distinctness of the seeds, `N_PAIRS >= 20`: eight assertions instead of six) — and changed the
  **arity** of the source's functions in cell 1 (`theta_uniform(rng, profils)`, the four
  `pop_*(rng, profils)`, `run_population(pop_name, seed, profils)`; cell 12 was the only other call
  site). Both were explicit clauses of the spec (« Les assertions de la source sont conservées — y
  compris leurs messages » ; « sous le même nom et la même arité minimale »).
- Cells 27 and 28 then **stated a truth the delivered code no longer had** (« assertion du §0 :
  `assert_eq!(N_PAIRS, 50)` »). The builder contested eight prose cells (26, 28, 36, 38, 40, 42, 44,
  45: the §10 and v2 removals). The critic **upheld the eight** — the removals were prescribed — and
  **maintained the `major` on cell 28**.

**Repair by operator, no coder turn paid (`revise_rounds: 0`).** The ruling repairs the **code**,
not the prose: with cell 4 restored, the sentences of cells 27 and 28 are true again.

| Cell | Payload |
| --- | --- |
| 1 | the source's arities restored: `theta_uniform(rng)`, the four `pop_*(rng)`, `pop_fn(pop_name, rng)`, `run_population(pop_name, seed)` — `PROFILS_VRAIS` is a constant of the cell |
| 4 | the source's six assertions, same order and messages (`Seeds gelees.`, `N gele.`, `4 profils vrais.`, …) |
| 12 | `run_population(pop, *s)` |

**Verified twice on the seat**, kernel `rust`, cwd `…/GameTheory`: the three repaired cells alone
first (same outputs as the built notebook), then the **whole repaired notebook — 16 / 16 code cells
identical** to the built notebook's outputs, no error: no later cell depended on a binding of the
old cells.

Recipe, each step validated before the next:

1. the ready `queue_line` is in the trace's `needs_operator` block (`revise_from`, `operator_cells`,
   `revise_rounds: 0`, `max_stage: 5`); add `"hold_pr": true`;
2. validate with the production loaders on a copy: `load_queue` (416 grains, no duplicate key) and
   `load_operator_cells` (valid, cells 1, 4, 12);
3. replace the grain's old line **in place** (line 414 of 416) — the scheduler only reads
   `queue.jsonl` and refuses a whole queue on a duplicate `grain_key`;
4. the harness applies the payload whole or not at all and re-executes the notebook in a fresh
   kernel.

## Not measured yet

- The two grains' end: `15g` on its second attempt, `16e` on the repaired line (relaunch by the
  scheduler awaited at 06:05Z);
- the parity of the delivered twins and the registry entries the delivery PR writes.
