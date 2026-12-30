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
