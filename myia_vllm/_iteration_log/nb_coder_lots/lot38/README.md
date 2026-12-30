# Rust lot n°38 — `from_scratch` Rust std, five pages without a Rust or C# twin (30 Dec 2026)

Lot issue `jsboige/CoursIA#35822`; leaves `#35824` (Complexity-03q), `#35825` (InformationTheory-04),
`#35826` (GOL-08), `#35827` (SERRE-05), `#35828` (Echelles-09). Published 30/12 04:52-05:00Z, fed at
05:00Z with the operator kit's `feed.py plan38.json --apply` (queue 390 → 395 lines).

## Recipe, in order

| Step | Script | What it does |
| --- | --- | --- |
| 1 | `mk_lot38_cfg.py` → `lot38.json` | the lot's title and body (the pre-flight measurement), the `allow_no_csharp` clause, the five leaves |
| 2 | `mk_specs38.py` → `specs38.json` | the generator's entries: `file`, `title`, `grain`, `parent`, `source`, `target`, `lang: rust`, `objet`, `allow_no_csharp: true` |
| 3 | the pinned generator | `nb_coder_blank_spec.py --repo <clone> --specs specs38.json --out draft --ref origin/main` |
| 4 | `fixtag.py` | the grain tag on line 2: `Grain: MED/notebook-rust -- lane myia-ai-01:vllm -- prev: MED/notebook-rust #35520` (the old `portage-rust/<folder>` form reads `present: false`) |
| 5 | `patch38.py` | inserts the `## Tolerances` table and the `## Interdits` block the drafts lack |
| 6 | `check38.py` | replays `pubx.py`'s assertions (`problems: 0` before publication) |
| 7 | `publish_leaves.sh` | one `pubx.py <cfg> leaf <draft>` per leaf (under `ghapp.sh`): the leaf issue, the claim, the lot body |

Every page was read before it was fed (two readings per page: one by a sub-agent, one by the lane).

## The amendment pass (05:22-05:51Z)

`amend_lot38_37.py` (kept here) rewrites the spec of the seven leaves that were refused, each for one
measured cause: it replaces the `## Tolerances` section of the leaf body (the rows are read by the
gate, so they must name their cells), inserts the `## Interdits` bullets, and appends the common
rules. It patches the leaves by issue number, dry by default, `--apply` to write; the patched bodies
are saved next to it as `amended_<n>.md`. The five refused leaves were then re-offered with
`retry_grains.py` (the belt's queue carries `"retry": n+1`).

## What the first passage measured (05:22-05:48Z)

Two leaves approved on their first passage (#35828 Echelles-09, #35827 SERRE-05 at the time of
writing), three refused. Each cause is corrected in the spec before the leaf goes back to the queue
(`amend_lot38_37.py`, then `retry_grains.py`):

1. **A `## Tolerances` row is read only when its first column holds cell numbers.** The parser
   (`nb_coder_integrate.parse_spec_tolerance_rows`) takes `re.findall(r"\d+", cells[0])`: a row that
   says « toutes » or « — » is invisible. #35824 carried one such row, so the gate read
   `spec_tolerances: 0` and compared every cell strictly, cell 2 included — the one where the source
   prints its Python imports. A row that names the cell (`| 2 | **invariants** : … | invariants |
   invariants, pas le texte de la source |`) is the remedy. The kinds the parser knows: `invariants`
   (the word « invariant », and none of « sortie Python », « Python cellule », « jumeau Python »),
   `non comparable`, `forme seulement`, `durées : présence seule`.
2. **Bools and containers.** Python prints `True` / `False`, Rust `true` / `false`; tuples keep their
   parentheses, single quotes and trailing comma. #35825 was refused on two cells for `true`.
3. **Provenance.** A source that writes its provenance as an absolute disk path is ported with the
   relative form `Bibliographie IA/<folder>/…` (#35825, cells 0 and 22).
4. **Optional argument.** A function of the source with a default argument keeps, in Rust, a public
   function of the same name and minimal arity; the variant with the explicit parameter has another
   name (#35826, `verifier_translateur(P, dx, dy, p, marge=1)`).

## A limit of the pre-flight, measured on the next lot's candidates

`nb_coder_preflight.py` reads the page, not the modules it imports. Three pages of
`ML/OrchestrationAgents/Day5-DS-Star` marked SAFE (OA-12b, OA-12c, OA-12e) drive a real LLM through
`utils.adk_runtime` (google-adk, no mock in the notebook, sampling not seeded): not portable to a
Rust `std` twin. `GenAI/FallacyDetection/Fallacy-04` reads four sibling notebooks at run time, needs
twelve regexes and a Unicode NFKD normalisation that `std` does not have, and its stored outputs
carry notebook names that no longer exist. Read the page AND its imported modules before feeding it.

## The second passage (06:15-06:28Z)

Two leaves were refused by the critic, each for one cause read in its verdict, each corrected in the
spec before the re-offer (`amend_lot39_38.py` in `lot39/`, then `retry_grains.py 35824 35826` at
06:28:18Z, `retry: 2` on both):

- **#35824 (Complexity-03q), 06:23Z, major on cell 1** — the prose still cites `fractions.Fraction`
  (bandeau d'honnêteté) and `einsum(...)` (restriction d'un tenseur): Python identifiers that exist in
  no Rust code of the notebook, and `fractions.Fraction` is even false there (the port announces and
  uses its own `Fraction` type). The rule « Noms » applies to the prose as well: the mathematics is kept,
  the two technical expressions are rewritten for Rust.
- **#35826 (GOL-08), 06:17Z, major on cells 9 and 12** — the verdict lines are printed unconditionally
  (`verdict    : AUCUN translateur …`, `Contrast : (2,0,3) vide par PHYSIQUE ; …`); with other
  parameters the line stays false. The « Sorties » rule (« aucune sortie n'est écrite en dur : tout se
  recalcule ») asks for a line derived from the certificate and its witnesses. For the source's own
  parameters the printed text stays byte for byte the source's.

Both verdicts were served by `MiniMax-M3.1-Flash`, fourth fallback of the `sonnet` cascade (HTTP 429 on
the nominal attempt and on the first three fallbacks); the findings held on reading. #35745 (SERRE-26,
lot 36) was approved in the same interval.

**A note on the `non comparable` row of #35826.** Its first column names cells 5, 9 and 12 and its
`Tolerance` column says « non comparable », which the gate reads as a *mask* row: a mask is consulted
only once the strict comparison of the cell has failed, and it names a COLUMN, located from the end of
its line. The durations of those cells are handled by the harness itself (anchors in presence only), so
the row was never consulted and the leaf passed the gate — but a mask that does not apply is named
beside the divergence, and a column label that no line carries cannot be found. The lot-39 specs avoid
the trap: `durées : presence seule` is the duration contract, `invariants` the environment cell, and
`lignes N … déclaré` the numeric lines (the vocabulary is read in `lot39/README.md`).

## Second passage of lot 38 (06:55Z-06:56Z)

Two leaves were refused again, one cause each, read in the verdict (`verify-<n>.json`, the `answer` field)
and checked in the source (`origin/main`) before being written into the spec. The two bodies were patched at
07:17Z (`amend4.py`, under the lane's GitHub App identity) and the two grains were re-offered at 07:18:13Z
(`requeue4.py`, `retry: 2` for #35825, `retry: 3` for #35826).

- **#35825 (InformationTheory-04), 06:55Z, major on cell 0** — the prose of the objective was altered: the
  twin wrote « un code BCH (15,7) sur GF(16) » where the source announces « construire un code BCH (15,7) sur
  GF(2) » and, for the other code, « un code Reed-Solomon (15,11) sur GF(16) ». The source is not
  inconsistent, it is not to be corrected. The spec now gives the two lines of the source and says that no
  word of the prose is corrected, even when the computation of the page uses the other field.
- **#35826 (GOL-08), 06:56Z, major on cell 5** — a comment of the twin reads « comme itertools.combinations »:
  a Python API named in a comment, which the « Parité » rule forbids (« ni commentaire “comme en Python” »).
  The spec now says that no module and no function of Python is named, in the code as in the comments, and
  gives the wording to use (« ordre lexicographique des combinaisons »), with the enumeration order the
  source's.

Both verdicts were served by `MiniMax-M3.1-Flash`, fourth fallback of the `sonnet` cascade, as the ones of
06:17Z-06:23Z.

## Second passage of the two leaves (30/12 07:17Z → 08:09Z)

Both leaves were re-offered after their specs were patched (`amend4.py`, 07:17Z). The critic served them at
07:28Z and 07:44Z (`glm-5.3-critic`).

- **#35825 (InformationTheory-04) — approved** at 07:28Z. The twin's prose now states « BCH (15,7) sur GF(2) »
  as the source does, and the other code's field is left as the source's (« Reed-Solomon (15,11) sur GF(16) »).
  The correction of the spec was enough; nothing else had to be changed.
- **#35826 (GOL-08) — refused again**, 07:44Z, **minor on cell 15**: the cell ends with an isolated line
  holding only `;`, a form the delivery conventions forbid. Everything else is verified by the critic — the 26
  cells with their types and their order, the outputs of cells 1, 3, 5, 7, 15, 19, 21 and 23 identical to the
  source's, the enumeration order of the combinations, the second combinatorial route for 381 and 68405, the
  conditional verdict lines, the three exercise stubs. The spec was patched at 08:09:36Z (`amend6.py`): the
  final unit-value block must end with `};` **on the same line**, or its result must be explicitly assigned.
  The grain was re-offered at 08:09:42Z (`retry: 4`).

**Rule measured twice**: a cause that the spec already forbade in general terms has to be forbidden **at the
cell and on the exact shape** — the line that is only `;` was not forbidden anywhere in the previous spec.
