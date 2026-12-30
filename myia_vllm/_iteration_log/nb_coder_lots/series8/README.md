# Series 8 — the Rust twins of ICT-10, ICT-15b and ICT-15l grouped into one PR (30 Dec 2026)

PR `jsboige/CoursIA#35821` (branch `ai01-vllm/series-rust-8`, head `42286953ecbb`), opened 30/12
04:59Z: three ICT pages whose branches had held after their first passage. One PR per series of
3 to 5 notebooks is the lane's rule.

## Recipe

| Step | Script | What it does |
| --- | --- | --- |
| 1 | `grpheld30.py` | the kit's `grpheld.py` with the harness path of the deployed tree: copies the three branch heads into `refs/vllm/pr<k>`, a sparse worktree (`scripts` + the folder's cone), merges each head (`--no-ff`), re-seals the attestations (`check_twin_parity.py --update --pair … --audit-kind manual --reason …`) |
| 2 | `verdict.py`, `attempts.py`, `thread.py`, `vsum.py` | why each branch had held: the verdict, the attempts, the review thread |
| 3 | `page_read.py`, `facts8.py`, `uses8.py`, `idioms.py`, `held3.py` | the three pages read cell by cell before the grouping (facts, uses of each symbol, Python idioms left in a Rust page) |
| 4 | `fix15b.py` | the three remarks of the critic on ICT-15b, comment and markdown only: seven exact line replacements in the raw JSON; asserts the differing cells are `[0, 10, 17, 18]` and that the code is identical once `//` comments are removed |
| 5 | `seal8.py` | commits the fix, replaces the pair attestation of ICT-15b (the parity tool names the file), runs the four page checks on each of the three pages |
| 6 | `guards8.py` | the repo guards with the worktree as cwd: density, hierarchy, nav, render, form, cited, uncommitted, collapse, md-content-loss, orphans, integ |

## What was measured

- Page checks: 12 / 12 green. Registry test: 60 green, 1 red on `ML/` + `Probas/` notebooks, none of
  this PR.
- Two guards red only because the worktree is sparse: `nav` for `docs/ict/dissociations-matrix.md`,
  which exists on `main`; `integ` for a registry test whose failing names carry no `IIT/` path.
- The ICT-15b fix changes no code: proven by comparing the code cells, ids and outputs before and
  after, comments removed.
- Not done: the pages were not re-run, the figures were not rendered (the PR body says so).
