# C# lot 45 — three twins (ANALYSE-16, Echelles-08, VERIF-10)

**Lot issue**: `jsboige/CoursIA#36404`, opened 2027-01-01 05:34:27Z — one issue per lot, one `[SPEC-DRAFT]` comment per notebook, one `[CLAIMED]` (the format in use since lot #36041). **Lane**: `myia-ai-01:vllm`. It answers the user's ask of 01/01 01:16Z: « Relance une campagne nb_coder stp ».

All times below are UTC, 01/01/2027.

## Why this lot is a new issue

The lot #36390 (opened 02:24:39Z by this lane) carries, since 04:23:42Z, a `[DELIVERED]` comment of another lane (`myia-ai-01:CoursIA-2`, `LANGLANDS-05`, PR #36397). The harness reads a lot that carries this marker as **delivered**: `nb_coder_leaf_check.py --issue 36390` returns `feedable: false`, `reject_reason: "delivered"` — the three remaining targets of that lot are never fed. The rule is in `nb_coder_leaf_check.py`: `delivered_of(marks) = any(kind == DELIVERED …)`, on **any** comment of the issue, whoever wrote it.

So the three targets were taken over into a new issue, with the same specs, re-verified on the real kernel that day.

**Numbering.** The counter is shared by the lane between the C# and Rust waves: `n°44` was already the Rust lot (`#36153`), so this one is **n°45**. The issue title and body carry 45.

**A false reading of the claim scan.** The scan (`nb_coder_claim_scan.py`, PR jsboige/jsboige-mcp-servers#2585) searches the exact target file name in the bodies **and comments** of the open issues and PRs, and attributes the holder from the markers found in the same issue. The foreign `[DELIVERED]` on *my* lot therefore made all three of my targets read `taken` — a false positive against my own issue. A fresh issue with no foreign marker reads `unclaimed` (measured 05:41Z).

## Published

| Notebook | Spec comment | Source output lines, word for word | Same numbers, .NET layout | Kernel replay |
|---|---:|---:|---:|---:|
| ANALYSE-16 | 8274086513 | 29 / 37 (5 layout only, 3 to read) | 2 | 8 cells, 0 error |
| Echelles-08 | 8274087541 | 30 / 30 | 0 | 8 cells, 0 error, 2 figures |
| VERIF-10 | 8274088518 | 34 / 34 | 0 | not replayed in the kernel |

- `[CLAIMED]` comment 8274089893.
- Pinned harness (`harness-b348f6f3`), `nb_coder_leaf_check.py --issue 36404`: `feedable: true`, `last_marker: ["CLAIMED", "myia-ai-01:vllm"]`, `delivered_marker: false`, body 5 559 car. (the leaf check ran before the body's first line was corrected to n°45; the correction does not touch a marker).
- Feeder: three lines written to `pending.jsonl`; the feeder shows « 3 waiting in the feeder ».
- The body carries the three comment ids.

## The harness gates, run locally

`gates_run.py` runs the harness's own gates (`run_gates`, `create_mode`) against a spec body, read-only, with the harness interpreter (`D:/cycle-sc21/venv-py/Scripts/python.exe -I -B`, it has `mcp`; the system Python 3.14 has not). The canon is `language_info.version` 13.0, taken from the merged Echelles-06 C# twin; the repo is `D:/CoursIA`.

- **Echelles-08: 18 gates, 18 `ok=True`** (`gates08_run3.out`) — the `figure-lost` gate is charged here because the spec body contains the word « svg », and it passes.
- **ANALYSE-16: 17 gates, 17 `ok=True`** (`gates16_run2.out`) — no figure, one gate less. `csharp-hygiene` is advisory: it points at the ten cells that speak of « cellule N » (a cell number becomes false as soon as a cell is inserted); it does not block.

## What the lane's proofreading measured

The instrument is `proof45.py`: it reruns each amorce, compares its output word for word with the committed outputs of the source, checks the eight header lines, the sections, one table row per code cell, the presence of every source output line in the spec, and the three fingerprints in the **last 1500 characters** of the spec (blob, commit of introduction, tree — in that order). The reports are `proof45_*.out`.

- **Echelles-08, rebuilt from the ground.** The amorce runs clean (rc=0, stderr 0), its 30 lines are identical to the source's, position by position. Two figures are drawn by the notebook itself (SVG written by hand, 900 × 450, `nb_coder_figures.svg_findings`: 0 findings on both).
- **Eleven falsified copies** of the amorce (one falsified route each: bisection branch, encadrement, exponent `Teff`, closed form, grid, truncated inverse, `k_eV`, Newton sign, inverse product, `EkT` route, `sigma_par_h`): each one stops on the check it was built to stop. `mutations08.json` holds the eleven mutations, recovered by diffing.
- **Two input variations** (`Tnom`, `T0`), executed in both languages: the same lines move in both, and both stop at the same place.
- **A fragility claim withdrawn.** The draft said the last digit of `1/s` was fragile; measured, the exact value is `8.77e-16` and **eight different orderings of the same closed form all print `8.9e-16`** (`fragil2_08.csx`). No tolerance is needed, and the draft's sentence was replaced by that measurement.
- **Seven comments reworded** (`retouche08.py`): a C# comment must not name a Python API, and must not name a cell number. Each rewording was checked against the source's prose.
- **A kernel fact, measured on the seat**: a `using` directive after code is refused under `dotnet-script` (CS1529), so the amorces gather them at the top; in the `.net-csharp` kernel, a `using` declared in the first code cell stays valid for the later cells. The specs state this so the codeur does not fight the compiler.
- **A figure convention, measured**: the restitution type (`record PlotSvg`), its two `Formatter` calls and the preferred mime types are declared in the cell that **displays** the figure, never in an executed cell without output; the figure cells emit `display_data` `image/svg+xml` only, never `execute_result`.
- **The proof's fingerprint convention**: the three fingerprints must be in the **last 1500 characters** of the spec, in the order blob / commit / tree. Two specs failed the proof on this only (the HEAD and Rust-blob hashes sat there); they were moved to the object bullet and the proof passed.
- **The non-ASCII whitelist**: the three specs contain no character outside the lane's whitelist (the minus sign U+2212, `hbar` and `sigma` were replaced by their ASCII spellings in the Echelles-08 spec; ANALYSE-16 keeps `ż`, `𝓝`, `−`, `Σ`, `ö` as names and quoted source text).

## Not measured

- No critic verdict on this lot yet.
- **The disk gate, measured twice.** At 05:47Z the belt read `gate red reason=disk`, `disk_free_perc` 0.1 % (`D:` at 98 % used, 24 GB free by `df` at that moment): the gate (`swift_capacity_gate.py`, volume `D:/`, red below 10 % free, yellow below 15 %) blocked every departure, and the three lines waited in the feeder. At 05:56Z the same probe returned **green**, `disk_free_perc` **20.4 %** (`D:` 932 GB, 742 GB used, **191 GB free**, 80 %), host memory VERT 27.6 GB, commit 68.21 %. The red reading was transient — the space came back without a purge of ours; what freed it is **not measured**. The three grains left at 05:54:16Z (ANALYSE-16) and 05:56:21Z (Echelles-08), VERIF-10 queued.
- VERIF-10 has not been replayed in a fresh `.net-csharp` kernel (its amorce runs clean under `dotnet-script`, and its 34 lines match the source word for word).

## Files

- `lot45_body.md` (the issue body as it stands), `claim45.md`, `spec_*.md` (as posted), `*_amorce.csx` and `*_amorce.out`.
- Tools: `proof45.py` (the proofreading), `publish45_20270101.py` (`targets`, `census`, `scan`, `post-specs`, `post-claim`, `patch-claim`, `patch-body`, `verify`; nothing posts without `--apply`, no spec posts without a green proofreading), `feed45.py`, `renumber_lot45.py` (the renumbering n°44 → n°45, idempotent), `mk_spec08.py` / `mk_spec16.py` (the spec builders), `mk_echelles08.py` (the amorce and the figures), `mk_nb08.py` (the notebook draft and its replay), `falsifie08.py` (the eleven falsifications and the variations), `gates_run.py`, `ascii_check08.py`, `retouche08.py`.
- Logs and measurements: `proof45_*.out`, `gates08_run3.out` / `.json`, `gates16_run2.out` / `.json`, `broken_echelles08.out`, `vary_echelles08.out`, `py_vary08.out`, `mutations08.json`, `vary08.json`, `leaf36404.out`, `targets45.json`, `posted45.json`, `figures08/`.

**Not versioned**: the executed notebooks and the kernel replay logs of this lot hold the local addresses of the seat (`exec_nb08.out`, `exec_nb16.out`, `*.exec.ipynb`).
