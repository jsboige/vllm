# C# lot n°40 — three pages with a Rust twin and no C# twin (31 Dec 2026)

Lot issue `jsboige/CoursIA#36118` (opened 03:29:21Z by the lane). Three `[SPEC-DRAFT]` comments, one
per notebook: `Humor-01` (8243105311), `VERIF-05` (8243107795), `AIEngine-03b` (8243110000), posted
03:32:19-03:32:32Z and re-read byte-identical to the local files. One `[CLAIMED]` (8243136957, 03:33:50Z).
The issue body was PATCHed with the three comment ids; the lot stays open (a PR does not close a lot).

This lot follows lot n°39 (`jsboige/CoursIA#36087`, series `CoursIA#36104`). The format is the one
of lot #36041 (`gotcha-lot-spec-issue-format-20261230`): one issue per lot, one `[SPEC-DRAFT]` per
notebook, one `[CLAIMED]`, and the lane's own PR writes `Refs #<lot>`.

## The three pages (measured on `origin/main`, tree `0d502c30deae`, read-only clone `D:/Production/nbcoder/coursia-tapis`)

| Page | Blob | Cells | Code cells | Imports | Rust twin | C# twin |
| --- | --- | ---: | ---: | --- | --- | --- |
| Humor-01 | `67710c18c6a4` | 20 | 7 | `collections` | yes | none |
| VERIF-05 | `45516a308ea2` | 23 | 8 | `fractions`, `itertools` | yes | none |
| AIEngine-03b | `ab7722f0f046` | 36 | 9 | `collections`, `math` | yes | none |

None of the three draws a figure, draws a random number, reads a file or calls the network (measured
cell by cell): no tolerance row is needed. The claim search, re-read at 03:26:47Z, finds the three
`-CSharp` names free (no open issue or PR cites them). VERIF-05's page was introduced by commit
`2be737f01b85` and has not changed since.

## How the three were taken

- **Starting set**: the pages that carry a `-Rust.ipynb` twin and no `-CSharp.ipynb` under the same
  base name — 66 pages at the census of 02:26Z.
- **Taken**: three of them, read cell by cell, whose source is deterministic and carries no figure.
- **Not taken here**: the rest of the set. Nothing ranks it yet; the next C# lot reads it again.

## The incoming link follows each page's own `[jumeau Rust]` form (measured, not assumed)

Read on `main` and on the delivered series (`CoursIA#36104`, lot n°39):

- **Lot n°39's delivery**: the Python page appends a link `[jumeau C#](…-CSharp.ipynb)` after a pipe,
  at the **end** of the nav line; the C# twin's bar is `… | [Jumeau Python](…-Python.ipynb) | [jumeau Rust](…-Rust.ipynb)`;
  the **Rust twin is not touched**.
- **VERIF-05**: the Python bar ends with a pipe, then `[jumeau Rust](…)`; its Rust twin's cell 1 holds the nav
  line and a separate line `**Python — source du portage** : […]`.
- **Humor-01**: cell 0 is `**Navigation** : [jumeau Rust](…)`; the README carries a table row (line 17).
- **AIEngine-03b**: cell 0 is `**Jumeau Rust** : [jumeau Rust](…)`, so the C# link takes the same form
  after it (`**Jumeau C#** : [jumeau C#](…)`); its Rust twin's cell 0 is `**Jumeau Python** : …`.

The Verification folder on `main` holds 23 files: 8 Python, 1 Rust (VERIF-05's own), 3 Lean, 11 others,
**0 CSharp**.

## What the lane's proofreading corrected before the offer

The three specs were drafted by three Haiku sub-agents, then re-read by the lane against the source
(`verify_spec40b.py`, `patch_spec40.py`, `patch_spec40b.py`, `patch_spec40c.py`). Every correction is
anchored to the cell it applies to: a rule written in general terms is not applied by the coder.

1. **Every committed output line must appear in the spec's blocks.** The check reads each code cell of
   the source and looks for its lines in the spec's fenced blocks: after the corrections, « cells with a
   line missing in the spec blocks : 0 » on the three pages. Before them VERIF-05's three exercise
   lines were described in prose instead of being carried verbatim.
2. **A stub that returns nothing prints `null`, never `0`.** Three stub comments of VERIF-05 (cells 18,
   20, 22) were rewritten: no `None` in a C# comment, no Python dict literal either.
3. **A source name that is a valid C# identifier is kept, with its minimal arity.** AIEngine-03b keeps
   `Moteur.condition_satisfaite(Condition, Chemin)`, `Moteur.enumerer_chemins(List<Champ>) →
   List<Chemin>` and `Moteur.cout_llm(Chemin, List<Champ>)`.
4. **The nav cells are cells 0**, in each page's own form (above). A false claim of the AIEngine-03b
   draft (« the nav cell encloses the body of every cell ») was removed.
5. **The Rust twin is not in the C# twin's perimeter.** The AIEngine-03b draft listed the Rust twin's
   bar; the item was renumbered and the spec now says « le jumeau Rust n'est pas dans le périmètre ».
6. **The footer names the measured base**: blob, commit of introduction and tree hash. Two false
   statements of the VERIF-05 draft were corrected — « the folder holds only `-Python` and `-Lean`
   files » and « the Rust twin carries no link back » — and its admissibility paragraph was deleted.
7. **Every spec carries `Parent : #36118`** and keeps the grain tag
   `Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362`
   (`#35362` checked: a **merged PR**, not an issue — `variation_prev_guard.py` reads only that line).

## What the specs ask the twin to do

- **Humor-01**: the per-form count (`collections.Counter`) becomes a manual count in the base class
  library that keeps the order of appearance; the printed forms are the source's (`True`/`False`,
  `{'pun': 2, 'sociale': 3, 'topical': 2}`, `(True, 'pun')`, `Exercice a completer` without accent).
- **VERIF-05**: the source computes in exact arithmetic (`fractions.Fraction`) → a new `Fraction` type
  (`BigInteger` + GCD) and two form functions (`Str()`, `Repr()`); the sweep of 390 625 combinations is
  enumerated by the twin and the count « 390,625 » is formatted, never copied.
- **AIEngine-03b**: Python's `repr` forms (`('true',)`, `('in', 'genre', ('prose', 'essai'))`, a
  dictionary) are rebuilt by a `Py` formatter and by the `ToString()` of `record Condition`.

The specifier's amorce was **executed** under `.net-csharp` on this seat before the offer (31/12): SDK
.NET 10.0.116, dotnet-interactive 1.0.712001, runtime .NET 10.0.16, culture forced to invariant.

## Recipe, in order

| Step | Artefact | What it does |
| --- | --- | --- |
| 1 | `lot40c_body.md` | the lot issue's body: the measured facts, the three spec ids, the repeated rules |
| 2 | `spec_humor01.md`, `spec_verif05.md`, `spec_aiengine03b.md` | the three `[SPEC-DRAFT]` bodies, verbatim as posted |
| 3 | `claim40.md` | the `[CLAIMED]` comment: the lane, the lot, the three target paths |
| 4 | `feed40.py` | the three lines written to `D:/vllm/.tmp/nbcoder/feeder/pending.jsonl` (dedup key `#<issue>:<notebook>`) |

Before the offer: `nb_coder_leaf_check.py --issue 36118 --repo jsboige/CoursIA --checkout
D:/Production/nbcoder/coursia-tapis --lane myia-ai-01:vllm` returned **`feedable: true`**, and the Muse
capacity gate was **green** (5 running, 0 waiting, host VERT at 33 GB). The three lines were written at
**03:35:00Z**: `issue: 36118`, `notebook`, `source_nb`, `meta_from` (the C# twin of Automata-04),
`claim`, `claim_late`, `max_stage: 5`, `hold_pr`, `repair_rounds: 3`, `timeout: 5400`.

## Not measured

- Whether the three grains pass the critic and the gates: the verdicts are not read at the time of
  this file.
- Whether a C# twin of a page whose Rust twin is on `main` needs a registry entry: measured on the
  30/12 series — a C# series needs no registry entry beyond the pair fiche and the attestation the
  delivery writes (`gotcha-csharp-series-publication-20261230`); these three pairs are not measured.
