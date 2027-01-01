"""verify_specs47b.py — verifie les quatre specs revisees du lot 47 avec les fonctions du harnais epingle.

Memes controles que verify_specs48.py : motif du pilote, genre de chaque ligne de tolerance,
lignes perimees.
"""
import importlib.util
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
REPO = "D:/Production/nbcoder/coursia-tapis"
SPECS = {
    "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable":
        "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-01-Echelle-Longueurs-Planck-Univers-Observable",
    "SERRE-01-corps-finis-borne-hasse":
        "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-01-corps-finis-borne-hasse",
    "RAG-04-Tokenisation-From-Scratch":
        "MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04-Tokenisation-From-Scratch",
    "RAG-04b-Tokenisateurs-Compares":
        "MyIA.AI.Notebooks/GenAI/RAG-et-Memoire-Semantique/RAG-04b-Tokenisateurs-Compares",
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, HARNESS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


integ = load("nb_coder_integrate")
drv_src = (HARNESS / "nb_coder_driver.py").read_text(encoding="utf-8")
m = re.search(r"SPEC_DRAFT_TARGET_RE\s*=\s*re\.compile\(\s*(r?\"[^\"]*\")", drv_src, re.S)
pat = m.group(1)
if pat.startswith("r"):
    pat = pat[2:-1]
else:
    pat = pat[1:-1]
rx = re.compile(pat, re.M)
print("motif du pilote :", pat)

ok = True
for key, base in SPECS.items():
    body = (RACINE / "specs47b" / (key + ".md")).read_text(encoding="utf-8")
    print("=" * 90)
    print(key, "|", len(body), "car.")
    cible = rx.findall(body)
    print("  « Cible : » reconnues :", cible[:2])
    if not any(c.endswith(base + "-Rust.ipynb") for c in cible):
        ok = False
        print("  !! cible non reconnue")
    rows = integ.parse_spec_tolerance_rows(body)
    if not rows:
        ok = False
        print("  !! aucune ligne de tolerance lue")
    for cell, rl in sorted(rows.items()):
        for r in rl:
            kind = integ.spec_row_kind(r)
            print("  cellule %-3d kind=%-16s %s" % (cell, kind, r["quantity"][:60]))
            if kind != "non_comparable":
                ok = False
                print("  !! kind inattendu")
    raw = subprocess.run(["git", "-C", REPO, "show", f"origin/main:{base}-Python.ipynb"],
                         capture_output=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        pnb = Path(tmp) / "py.ipynb"
        pnb.write_bytes(raw)
        stale = integ.stale_declared_rows(body, pnb)
    print("  lignes perimees :", stale or "aucune")
    if stale:
        ok = False
print("\nVERDICT :", "les quatre specs revisees sont lisibles par le harnais" if ok else "PROBLEME")
