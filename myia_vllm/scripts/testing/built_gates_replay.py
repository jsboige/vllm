#!/usr/bin/env python3
"""built_gates_replay.py -- read a refused grain before offering it again : the two harness gates that
stop a twin before the critic, replayed read-only on the notebook the grain BUILT, under one spec or
under two (the one the grain ran with, then the republished one).

* `rust-conformance` : `conformance_reading` of the pinned harness (`nb_coder_driver.py` l.9978-10027
  calls the same function) -- every divergence names its cell and the first line of its text ;
* `prose-counts` : the repository's own `check_prose_quantitative_claims.py --all --root <fresh tree>
  --strict` (`nb_coder_driver.py` l.8952-9005) -- a number followed by `lignes`, `fichiers`,
  `cellules`, `notebooks`, `modules` in a markdown cell ;
* `prose-anchor` : the claims organ `check_markdown_claims_output.py --json` on the built notebook
  and on the source (`prose_anchor_gate`, l.9188-9233) -- a number of a markdown cell that the
  outputs before it do not show and that the source twin has not already (same cell and value, or
  same sentence) ; read once, it depends on no spec. Its section-anchor refinement is not
  reproduced : a claim naming a section that its own code cells print is reported here.

Measured 01/01/2027 (GROTH-10, four revisions refused, then `gates-failed:prose-counts,
rust-conformance`) : the verdict names the gates and nothing else ; the driver log keeps no finding.
Both were read again here in two seconds : « 198 fichiers », « 5337 lignes » in the citing note.

Usage (the harness import needs the venv that runs it) :

    D:/cycle-sc21/venv-py/Scripts/python.exe -I -B myia_vllm/scripts/testing/built_gates_replay.py \\
        --built <run dir>/nb_<issue>_built.ipynb --spec <old spec.md> [<new spec.md> ...]

Exit 0 : the LAST spec leaves no divergence, no prose counter and no unanchored number ; 1 : something
remains ; 2 : a file cannot be read. Read-only on the repository, on the harness and on the run
directory : the tree the prose guard judges is a temporary one.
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
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "D:/CoursIA"
ROW_RE = re.compile(r"^\s+(\S.*?)\s{2}\((\d+)\)\s{2}(.*)$")


def load_checker():
    """`spec_declared_cells_check` (same folder) : its `load_harness` imports the integrate module."""
    spec = importlib.util.spec_from_file_location("spec_declared_cells_check", HERE / "spec_declared_cells_check.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["spec_declared_cells_check"] = mod
    spec.loader.exec_module(mod)
    return mod


def prose_counts(built: Path, rel: str, scratch: str) -> list[tuple[int | None, str, str]]:
    """`(cell, counter, line)` for every counter of the built notebook's markdown."""
    tool = Path(REPO) / "scripts" / "notebook_tools" / "check_prose_quantitative_claims.py"
    with tempfile.TemporaryDirectory(prefix="repo-guards-", dir=scratch) as root:
        dest = Path(root) / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(built.read_bytes())
        pr = subprocess.run([sys.executable, str(tool), "--all", "--root", root, "--strict"], cwd=REPO,
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                            env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
    snippets: list[str] = []
    for ln in (pr.stdout or "").splitlines():
        if ln.startswith("[ALLOWLIST"):
            break
        m = ROW_RE.match(ln)
        if m:
            snippets += [x.strip() for x in m.group(3).split(", ") if x.strip()]
    if pr.returncode not in (0, 1):
        raise RuntimeError(f"prose-counts : rc {pr.returncode} : {(pr.stderr or pr.stdout or '')[-300:]}")
    return [(None, sn, "") for sn in snippets]


def prose_anchor(built: Path, source: Path, repo: str) -> list[dict]:
    """The claims organ's findings on the built notebook that the SOURCE twin does not already have
    (`prose_anchor_gate`, l.9188-9233, without its section-anchor refinement : a claim that names a
    section its own code cells print is reported here although the gate holds it)."""
    tool = Path(repo) / "scripts" / "check_markdown_claims_output.py"

    def run(nb: Path) -> list[dict]:
        pr = subprocess.run([sys.executable, str(tool), "--json", str(nb)], cwd=repo, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", timeout=180,
                            env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        if pr.returncode not in (0, 1):
            raise RuntimeError(f"claims organ : rc {pr.returncode} : {(pr.stderr or pr.stdout or '')[-300:]}")
        data = json.loads(pr.stdout)
        rows = data if isinstance(data, list) else [data]
        return [f for r in rows if isinstance(r, dict) for f in (r.get("findings") or []) if isinstance(f, dict)]

    src = run(source)
    known_cell = {(f.get("markdown_cell"), f.get("normalized")) for f in src}
    known_text = {(f.get("normalized"), (f.get("context") or "").strip()) for f in src}
    return [f for f in run(built)
            if (f.get("markdown_cell"), f.get("normalized")) not in known_cell
            and (f.get("normalized"), (f.get("context") or "").strip()) not in known_text]


def md_lines(built: Path) -> list[tuple[int, str]]:
    nb = json.loads(built.read_text(encoding="utf-8"))
    out = []
    for i, c in enumerate(nb.get("cells") or []):
        if c.get("cell_type") != "markdown":
            continue
        src = c.get("source") or []
        text = "".join(src) if isinstance(src, list) else str(src)
        out += [(i, ln.strip()) for ln in text.splitlines()]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--built", type=Path, required=True)
    ap.add_argument("--spec", type=Path, nargs="+", required=True, help="in order : the oldest first")
    ap.add_argument("--rel", default=None, help="the target's path in the repository (default : the spec's « Cible : » line)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if not a.built.is_file():
        print("carnet construit introuvable :", a.built)
        return 2
    checker = load_checker()
    nbci, target_re = checker.load_harness(Path(os.environ.get("NBCODER_HARNESS_DIR") or checker.DEFAULT_HARNESS))
    md = md_lines(a.built)
    unreadable = 0
    with tempfile.TemporaryDirectory(prefix="built_gates_") as scratch:
        rows: list[tuple[str, list, list]] = []
        anchors: list[dict] | None = None
        for spec_path in a.spec:
            try:
                body = spec_path.read_text(encoding="utf-8")
                m = re.search(r"^- Source Python : `([^`]+)`", body, re.M)
                targets = target_re.findall(body)
                if not m or len(targets) != 1:
                    raise ValueError("lignes « Source Python : » ou « Cible : » illisibles")
                raw = subprocess.run(["git", "-C", REPO, "show", f"origin/main:{m.group(1)}"], capture_output=True).stdout
                if not raw.strip().startswith(b"{"):
                    raise ValueError(f"source illisible à origin/main : {m.group(1)}")
                py = Path(scratch) / "source.ipynb"
                py.write_bytes(raw)
                reading = nbci.conformance_reading(py, a.built, spec_body=body, spec_ref=spec_path.name)
                counts = prose_counts(a.built, a.rel or targets[0], scratch)
                rows.append((spec_path.name, reading["divergences"], counts))
                if anchors is None:      # the organ reads no spec : measured once
                    anchors = prose_anchor(a.built, py, REPO)
            except Exception as exc:  # noqa: BLE001 -- named, never skipped
                unreadable += 1
                print(f"!! {spec_path.name} : {type(exc).__name__} : {str(exc)[:300]}")
        for name, divs, counts in rows:
            print("=" * 96)
            print(f"spec {name} | rust-conformance : {len(divs)} divergence(s)")
            for d in divs[:40]:
                first = (d.get("text") or "").split("\n")[0][:260]
                print(f"   cellule {d.get('cell')} ({d.get('id')}) : {first}")
            print(f"   prose-counts : {len(counts)} compteur(s)")
            for _, sn, _ in counts[:20]:
                where = [i for i, ln in md if sn in ln]
                line = next((ln for i, ln in md if sn in ln), "")[:200]
                print(f"   compteur « {sn} » cellule(s) {where} : {line}")
    if anchors:
        print("=" * 96)
        print(f"prose-anchor (sans dependance de la spec) : {len(anchors)} chiffre(s) de prose que la source n'a pas deja")
        for f in anchors[:30]:
            cell = f.get("markdown_cell")
            sentence = [ln for i, ln in md if i == cell and str(f.get("raw")).strip() in ln]
            print(f"   cellule {cell} : « {str(f.get('raw')).strip()[:60]} » | {next(iter(sentence), '')[:200]}")
    if not rows:
        return 2
    last = rows[-1]
    left = len(last[1]) + len(last[2]) + (len(anchors) if anchors else 0)
    print("\nVERDICT :", f"avec {last[0]} il reste {left} constat(s)" if left or unreadable
          else f"avec {last[0]} : aucune divergence, aucun compteur, aucun chiffre sans sortie")
    return 1 if left else (2 if unreadable else 0)


if __name__ == "__main__":
    sys.exit(main())
