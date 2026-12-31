# Rust lot n°43 — `GameTheory-15g` and `GameTheory-16e`: what the reading measured before the lot is written (31 Dec 2026)

**Not a lot yet.** No issue is opened, no spec is posted: this file holds the measurements taken on
31/12 (03:58Z-04:02Z) so that the specs are written from facts, not from memory. The lot follows the
coordinator's decision on TASK #32246 (`myia-ai-01:CoursIA`, 31/12 02:47:39Z): **`15g` by option (a)**,
**`16e` on §1-§9 only** (§10 leaves the portage). Both pages already have a **C# twin** and **no Rust
twin** on `origin/main`. A third Rust page, `PT-01-intro_post_training` (lot #36099), is approved and
held (`branch-held` since 02:37:28Z): the series of three is the goal.

## Two generators, both already in the crate

| Source call | Cells | Crate member (read in `Config/rust/myia_nb/src/`) |
| --- | --- | --- |
| `random.Random(graine).choices(GROUPES, FREQUENCES, k=2)` (CPython's MT19937) | 15g cells 9, 10 | `myia_nb::pyrandom::PyRandom` — `new(seed)`, `random()`, `choices`, `choices_weighted` (`pyrandom.rs` l.36, 57, 183, 197) |
| `np.random.default_rng(2026)` then `rng.integers(0, 20, size=(4, 4))` | 15g cell 14 | `myia_nb::nprandom::default_rng(graine)` — `integers(bas, haut)` (`nprandom.rs` l.72, 264) |
| `random` of the standard library | 16e §3, §10, exercises | `PyRandom` again |

**Not measured**: that `choices_weighted` reproduces CPython's `choices` on cumulative weights for this
page (the six pairs of seed 193 must come out: P0 A→B, P1 B→A, P2 AB→B, P3 B→O, P4 B→A, P5 A→O), and
that `integers` draws the 500 matrices of seed 2026 in the same order. The specifier's amorce measures
both before the spec is posted.

## `GameTheory-15g-Capstone-Coalitions-Python.ipynb` — 25 cells, 12 of code (3, 5, 6, 9, 10, 13, 14, 15, 18, 21, 22, 23)

| Cell | What it does | What the twin must reproduce | Depends on |
| --- | --- | --- | --- |
| 3 | imports; `find_repo_root()` walks up to `MyIA.AI.Notebooks/GameTheory/assignment_lean` | `imports OK — numpy 2.5.4 \| pandas 3.1.1 \| networkx 3.6.1` and **`racine resolue : wt_picker_fresh`** | **the directory the kernel ran in**: the name is not a constant of the page → a tolerance row or a prescribed line |
| 5, 6 | `VotingGame`, Banzhaf, a transposed `pandas` frame | the 7-line table of cell 6 (`to_string()` of a transposed frame: right-aligned numbers, `False`/`True`) | nothing random; the **layout** must be given character by character |
| 9 | `random.Random(193)`, six pairs, a `networkx.DiGraph`, cycles and chains | the 6 `P%d : %-2s -> %-2s   %s` lines, `Paires compatibles dans le pool : 0`, `Aretes : 10 \| cycles : 2` | MT19937, the crate |
| 10 | greedy cycles-then-chain against an exhaustive optimum, on the instance and on 200 pools (seeds 0..199) | 5 scenario lines and 5 means: 0.62, 2.30, 1.10, 1.10, 0.62, each with `pools ou l'optimum fait mieux : 0` | MT19937, the crate |
| 13 | Kuhn-Munkres in exact integer arithmetic, a greedy assignment, the 3×3 matrix `C3` | `Glouton` and `Munkres` at 5, `Ecart glouton - optimum : 0` | nothing random |
| 14 | 500 seeded 4×4 matrices | `ecart moyen glouton - optimum : 4.83`, `ecart max : 30 \| matrices ou le glouton est optimal : 186 / 500` | PCG64, the crate — **the three values the coordinator named** |
| 15 | dual certificate, then **reads** `Assignment/KuhnMunkres.lean` | `Potentiels duaux u : [3, 2, 2] \| v : [0, -2, 0]` … and `API exposee par KuhnMunkres.lean : ['EqEdge', 'kuhn_munkres_correct', 'dualFeasible_tighten']` | **the lake's sources on the checkout**: the list is read from a file |
| 18 | inventory of the lake's `*.lean` files (the `_en` twins set apart), comment-stripped `sorry` count | the 5-row table (`Counting`, `Definitions`, `Duality`, `KuhnMunkres`, `Optimality`) and `Totaux FR : 9 theoremes, 7 definitions, 0 sorry \| jumeaux _en : 5` | **the lake's sources on the checkout**; the `to_string(index=False)` layout |
| 21, 22, 23 | three exercise stubs | `Exercice 1 a completer : jeu_de_rupture()` and the two others | nothing |

Reading of the page against the lot rules: it **reads the disk** in cells 3, 15 and 18 (three lines
depend on the checkout: the root's name, the API of `KuhnMunkres.lean`, the inventory), so it needs
tolerance rows that name **cells 3, 15 and 18 by number**, and it prints two `pandas` layouts (cells 6
and 18) whose rule is read in the installed source (pandas 3.1.1 here, 3.0.6 on lot 39: re-read, do not
carry over).

## `GameTheory-16e-Populations-Othman-Sandholm-Python.ipynb` — 46 cells, 18 of code

- **In the portage**: cells 0 to 35 (préambule, §0 to §7, the conclusion of protocol v1, §8 grades,
  §9 deviations, three exercises) — code cells **1, 4, 6, 9, 12, 15, 18, 21, 24, 31, 33, 35**.
- **Out of the portage (§10, the coordinator's decision)**: cells 36 to 44 — code cells 37, 39, 41, 43;
  cell 39 carries the LLM plumbing (flagged by the scan: `http`, `file`, `sleep`, `net`).
- **The engine is in the notebook**, not in an imported module: cell 1 imports the standard library
  only (`os`, `sys`, `json`, `math`, `random`, `itertools`, `collections`, `statistics`); cell 6 is
  « le mécanisme Othman-Sandholm Proposition 6 — adaptateur minimal depuis 16d ». So « the engine is
  rewritten » means: the mechanism and its oracle, rewritten in Rust, **with the control cases of the
  original module replayed with their values** and a note at the top saying so and why (no equivalent
  crate).
- Frozen protocol: seeds `{0, 1, 7, 42, 99}`, `N_PAIRS = 50`, four true profiles with uniform
  probabilities, four scripted populations (`uniform_random`, `always_a_prime`, `always_a`,
  `byzantine`), verdict threshold ±0.1 around the null.
- Cell 45 (« À retenir ») **does speak of §10's results** (measured: the 480 HTTP attempts, the
  `glm-5.2` answers, the v2 verdicts): with §10 out of the portage it cannot be carried as it is —
  cut or shortened is a decision of the spec.
- Random draws, by the scan of the source: code cells **12** (§3, `random.Random(seed)` — one local
  generator per seed; it prints `§3 execution : 20 couples (pop, seed), 50 paires chacun.`), **31**
  and **33** (the first two exercises), and 41 (§10, out of the portage).
- **Not measured**: the page's outputs cell by cell (the dump is 92 000 characters, not yet read in
  full); what the exercise stubs print; the control cases of the original module and their values.

## What the two specs will carry (decided, not yet written)

1. **The coordinator's control, anchored to its cells**: change one input of the Python notebook and
   of the port, and check that both outputs move alike (two ports were refused for its absence,
   #36101 and #36102).
2. Every committed output line, verbatim, in its own fenced block.
3. The environment-dependent lines named by cell, with their tolerance rows.
4. For `15g`: the two crate members above, declared once in the first code cell.
5. For `16e`: the header note on the rewritten engine, the replayed control cases, and §10 left out.
