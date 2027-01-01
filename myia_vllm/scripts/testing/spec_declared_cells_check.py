#!/usr/bin/env python3
"""spec_declared_cells_check.py -- before a lot spec is POSTED : what the pinned harness's
conformance gate will make of its `## Tolerances` rows, measured, not assumed.

Measured 01/01/2027 (lots 47-50, 20 divergences on declared cells, every one a refused twin): the
vocabulary decides the behaviour, and two words that read alike do opposite things
(`nb_coder_integrate.py` of the pinned harness) :

* `non comparée` is a COLUMN MASK (`_mask_non_comparable`, l.3823-3880): same number of lines on
  both sides, a header in the Python text, a NUMBER on each side in that column. A Rust cell that
  prints nothing stays strictly compared and the gate says « la cellule Rust n'imprime rien » ;
  the gate's repair makes the port print the Python text ; the critic refuses the print.
* `invariants` (the `Comparé à` column says « invariants, pas le commité », l.3693-3719) declares
  the Rust side absent by contract, whatever it prints (l.5035-5036) : no divergence.

Three checks per spec, each one a refusal with its reason :

1. TEXT -- a row of the mask or strict family whose words declare a Rust side that prints nothing
   or its own text (`declares_own_side`) : the row cannot do what it says ;
2. GATE -- a SYNTHETIC twin (the source notebook at `origin/main`, read by `git show`, with every
   declared cell emptied -- or printing one line of its own when the row says so) goes through the
   real `conformance_divergences` : one divergence on a declared cell is a refusal ;
3. STALE -- `stale_declared_rows` on the source notebook (the harness's own pre-build refusal).

Usage (the harness imports need the venv that runs it) :

    D:/cycle-sc21/venv-py/Scripts/python.exe -I -B myia_vllm/scripts/testing/spec_declared_cells_check.py \
        <spec.md> [<spec.md> ...] [--repo D:/CoursIA] [--harness <dir>] [--keep <dir>]

Exit 0 : every spec passes ; 1 : a refusal ; 2 : a spec cannot be read. Read-only on the repo and
on the harness : the synthetic twin is written under `--keep` (default : the session's temp dir).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

DEFAULT_REPO = "D:/CoursIA"
# The harness IN SERVICE on this host at 01/01/2027 (read on the running scheduler's command line) :
# a re-pin changes it -- pass --harness, or set NBCODER_HARNESS_DIR.
DEFAULT_HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
OWN_LINE = "ligne propre du jumeau Rust : contrat a invariants, sortie non comparee au committe"

# Words of a row that declare a Rust side with NO output or with its OWN output. None of them can
# be held by a column mask.
_OWN_SIDE = re.compile(
    r"n\s*imprime\s+rien|sortie\s+vide|ne\s+lit\s+pas|propre\s+ligne|imprime\s+ce\s+que\s+donnent"
    r"|imprime\s+la\s+ligne|imprime\s+la\s+seule|sans\s+sortie")
# The words that turn a whole cell into « invariants, pas le commité » (`_SPEC_PY_OUTPUT_RE` beside
# it : a row that also says « sortie python » is `mixed`, judged only when the strict text differs).
_INVARIANTS = re.compile(r"invariant")
_PY_OUTPUT = re.compile(r"sorties?\s+python|python\s+cellule|jumeau\s+python", re.I)


def flat(text: str) -> str:
    """Accent-folded lowercase, as the harness flattens a row (`_flat`)."""
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def declares_own_side(row: dict) -> str | None:
    """The matched words when a row declares a Rust side that prints nothing or its own text."""
    m = _OWN_SIDE.search(flat(" ".join(str(row.get(k) or "") for k in ("quantity", "tolerance", "compare"))))
    return m.group(0) if m else None


def row_family(row: dict) -> str:
    """The family a spec author MEANS by a row, from its words alone (no harness import) :
    `invariants` / `mixed` / `mask-or-strict`."""
    blob = flat(" ".join(str(row.get(k) or "") for k in ("compare", "tolerance", "quantity")))
    if _INVARIANTS.search(blob):
        return "mixed" if _PY_OUTPUT.search(blob) else "invariants"
    return "mask-or-strict"


# The repository's own prose-counts guard (`scripts/notebook_tools/prose_claims_findings.py`,
# `COUNT_RE`) : a number glued to a name of repository artifact in a MARKDOWN cell. Measured 01/01,
# GROTH-10 (four critic rounds, then `gates-failed:prose-counts`, 50 min of engine) : the citing
# note obeyed the spec, which quoted the source's own « 198 fichiers .lean », « 5337 lignes ».
ARTIFACT_COUNTER_RE = re.compile(
    r"(?<![\w.#])~?\*{0,2}\d{1,6}\*{0,2}\s+(?:lignes?|lines?|cellules?|cells?|notebooks?|modules?|fichiers?|files?)"
    r"(?![\w-])", re.IGNORECASE)


def artifact_counters(text: str, is_domain=None) -> list[str]:
    """Every counter of `text` the prose-counts guard refuses in a markdown cell. `is_domain`
    (the guard's own `is_domain_model_quantity(line, match)`) excuses a domain quantity
    (« 81 cellules de la grille ») ; without it every match is kept -- over-reporting, never silence."""
    out: list[str] = []
    for line in (text or "").splitlines():
        for m in ARTIFACT_COUNTER_RE.finditer(line):
            if is_domain is not None and is_domain(line, m):
                continue
            out.append(m.group(0).strip())
    return out


def outputs_text(cell: dict) -> str:
    """The text a cell of a notebook prints (streams, then the plain text of its results)."""

    def one(t) -> str:
        return "".join(t) if isinstance(t, list) else ("" if t is None else str(t))

    out = []
    for o in cell.get("outputs") or []:
        if o.get("output_type") == "stream":
            out.append(one(o.get("text")))
        else:
            out.append(one((o.get("data") or {}).get("text/plain")))
    return "\n".join(out)


def load_harness(harness: Path):
    """The integrate module, imported read-only ; the driver is NOT imported (its import runs the
    whole harness) : the one pattern needed of it is read from its source."""
    sys.path.insert(0, str(harness))
    mod_spec = importlib.util.spec_from_file_location("nb_coder_integrate", harness / "nb_coder_integrate.py")
    mod = importlib.util.module_from_spec(mod_spec)
    sys.modules["nb_coder_integrate"] = mod
    mod_spec.loader.exec_module(mod)
    src = (harness / "nb_coder_driver.py").read_text(encoding="utf-8")
    m = re.search(r"SPEC_DRAFT_TARGET_RE\s*=\s*re\.compile\(\s*(r?\"[^\"]*\")", src, re.S)
    if not m:
        raise RuntimeError("SPEC_DRAFT_TARGET_RE introuvable dans nb_coder_driver.py")
    lit = m.group(1)
    return mod, re.compile(lit[2:-1] if lit.startswith("r") else lit[1:-1], re.M)


def check_spec(spec_path: Path, nbci, target_re, repo: str, keep: Path) -> tuple[list[str], list[str]]:
    """`(refusals, notes)` for one spec. Nothing is written outside `keep`."""
    refusals: list[str] = []
    notes: list[str] = []
    body = spec_path.read_text(encoding="utf-8")
    targets = target_re.findall(body)
    if len(targets) != 1:
        refusals.append(f"la ligne « Cible : `…ipynb` » est reconnue {len(targets)} fois (une attendue)")
    rows = nbci.parse_spec_tolerance_rows(body)
    if not rows:
        notes.append("aucune ligne de tolerance : toutes les cellules sont comparees strictement")
        return refusals, notes
    m = re.search(r"^- Source Python : `([^`]+)`", body, re.M)
    if not m:
        refusals.append("la ligne « Source Python : `…` » manque : le jumeau synthetique ne peut pas etre ecrit")
        return refusals, notes
    kinds = {i: nbci.spec_row_kind({"rows": r}) for i, r in sorted(rows.items())}
    for cell, rl in sorted(rows.items()):
        for row in rl:
            words = declares_own_side(row)
            if words and nbci.spec_row_kind(row) not in ("invariants", "mixed"):
                refusals.append(
                    f"cellule {cell} : la ligne dit « {words} » mais sa famille est "
                    f"« {nbci.spec_row_kind(row)} » -- « non comparée » est un masque de colonne "
                    "(autant de lignes des deux cotes, un nombre de chaque cote) ; une cellule sans "
                    "cote Rust ou a sortie propre s'ecrit « invariants, pas le commité » dans la "
                    "colonne « Comparé à »")
            if words and row_family(row) != "invariants":
                refusals.append(f"cellule {cell} : « {words} » sans le mot « invariant » : la porte reste stricte")
    raw = subprocess.run(["git", "-C", repo, "show", f"origin/main:{m.group(1)}"], capture_output=True).stdout
    if not raw.strip().startswith(b"{"):
        refusals.append(f"le carnet source n'est pas lisible a « origin/main » : {m.group(1)}")
        return refusals, notes
    py_path = keep / f"{spec_path.stem}_py.ipynb"
    rs_path = keep / f"{spec_path.stem}_rs.ipynb"
    py_path.write_bytes(raw)
    nb = json.loads(raw.decode("utf-8"))
    # A declared cell's data is cited in a NOTE : a counter of the source's output, copied word for
    # word into that note, is what the prose-counts guard refuses (not a refusal here : the spec
    # may already tell another wording).
    guard = Path(repo) / "scripts" / "notebook_tools" / "prose_claims_findings.py"
    is_domain = None
    if guard.is_file():
        g_spec = importlib.util.spec_from_file_location("prose_claims_findings", guard)
        g_mod = importlib.util.module_from_spec(g_spec)
        try:
            g_spec.loader.exec_module(g_mod)
            is_domain = g_mod.is_domain_model_quantity
        except Exception:  # noqa: BLE001 -- the guard is a reading aid, never a cause of silence
            is_domain = None
    for cell, kind in sorted(kinds.items()):
        if kind not in ("invariants", "mixed"):
            continue
        counters = artifact_counters(outputs_text(nb["cells"][cell]), is_domain)
        if counters:
            notes.append(f"cellule {cell} : la sortie de la source contient {', '.join('« ' + c + ' »' for c in counters[:4])}"
                         " -- cités tels quels dans une note markdown, la porte prose-counts les refuse "
                         "(chiffre suivi de lignes, fichiers, cellules, notebooks, modules) : la spec doit demander un autre nom")
    empty, own = [], []
    for cell, kind in kinds.items():
        if kind not in ("invariants", "mixed"):
            continue
        silent = all("sortie vide" in (r.get("compare") or "") for r in rows[cell])
        (empty if silent else own).append(cell)
        code = nb["cells"][cell]
        code["outputs"] = [] if silent else [{
            "name": "stdout", "output_type": "stream", "text": [OWN_LINE + "\n"]}]
        code["execution_count"] = None if silent else 1
    rs_path.write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    divs = nbci.conformance_divergences(py_path, rs_path, spec_body=spec_path.read_text(encoding="utf-8"),
                                        spec_ref=spec_path.name)
    on_declared = [d for d in divs if d.get("cell") in kinds]
    for d in on_declared:
        refusals.append(f"cellule {d.get('cell')} : la porte refuse le jumeau synthetique -- "
                        f"{(d.get('text') or '').split(chr(10))[0][:240]}")
    stale = nbci.stale_declared_rows(body, py_path)
    for s in stale:
        refusals.append(f"ligne perimee (stale_declared_rows) : {s}")
    notes.append("cellules declarees " + json.dumps(kinds, ensure_ascii=False)
                 + f" | vides {empty} | sortie propre {own}"
                 + f" | divergences de la porte sur ces cellules : {len(on_declared)}"
                 + f" | autres (synthetique) : {len(divs) - len(on_declared)}")
    return refusals, notes


class _Keep:
    """`--keep <dir>` : the directory is kept (a no-op context manager)."""

    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        return str(self.path)

    def __exit__(self, *exc):
        return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("specs", nargs="+", type=Path)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--harness", type=Path, default=None,
                    help="the pinned harness dir (default : NBCODER_HARNESS_DIR, else the one in service on 01/01/2027)")
    ap.add_argument("--keep", type=Path, default=None, help="where the synthetic twin is written")
    a = ap.parse_args(argv)
    harness = a.harness or Path(os.environ.get("NBCODER_HARNESS_DIR") or DEFAULT_HARNESS)
    if not (harness / "nb_coder_integrate.py").exists():
        print("harnais introuvable :", harness, "| passe --harness <dir> (le module est "
              "servers/sk-agent/harness/nb_coder du depot epingle)")
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    nbci, target_re = load_harness(harness)
    print("harnais :", harness, "| depots :", a.repo)
    refused = unreadable = 0
    ctx = tempfile.TemporaryDirectory(prefix="spec_declared_") if a.keep is None else _Keep(a.keep)
    with ctx as keep:
        keep = Path(keep)
        keep.mkdir(parents=True, exist_ok=True)
        for spec_path in a.specs:
            print("=" * 96)
            print(spec_path.name, "|", spec_path.parent.parent.name)
            try:
                refusals, notes = check_spec(spec_path, nbci, target_re, a.repo, keep)
            except Exception as exc:  # noqa: BLE001 -- a spec that cannot be read is named, never skipped
                unreadable += 1
                print("  !! illisible :", type(exc).__name__, str(exc)[:300])
                continue
            for n in notes:
                print("   ", n)
            refused += bool(refusals)
            print("  REFUS" if refusals else "  OK")
            for r in refusals:
                print("    -", r)
    print("\nVERDICT :", "aucun refus" if not (refused or unreadable)
          else f"{refused} spec(s) refusee(s), {unreadable} illisible(s)")
    return 0 if not (refused or unreadable) else (2 if not refused and unreadable else 1)


if __name__ == "__main__":
    sys.exit(main())
