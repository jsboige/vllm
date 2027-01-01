"""lot49_preflight.py — recensement FRAIS des cibles Rust au HEAD courant.

Un seul `git ls-tree` pour l'arbre, puis, pour les candidats retenus, lecture du
carnet source a origin/main (cellules de code, alea, figures, imports).

Sortie : une liste de candidats admissibles (jumeau C# present, jumeau Rust absent),
classes par nombre de cellules de code, avec les mesures de risque.

Usage : lot49_preflight.py [cands_all.json]
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
CANDS = Path(sys.argv[1] if len(sys.argv) > 1 else "D:/vllm/.tmp/cyc0730/lot47v/cands_all.json")

# cibles deja portees par les lots 46 et 47 (this lane) -> exclu
DEJA = {
    "SERRE-01-corps-finis-borne-hasse-Rust.ipynb",
    "Echelles-01-Echelle-Longueurs-Planck-Univers-Observable-Rust.ipynb",
    "NLP-03-HMM-Viterbi-Rust.ipynb",
    "RAG-04-Tokenisation-From-Scratch-Rust.ipynb",
    "RAG-04b-Tokenisateurs-Compares-Rust.ipynb",
    "Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb",
    "PyMC-07b-Expert-Systems-Rust.ipynb",
    "Compression-06d-Rust.ipynb",
    "Echelles-10-Flot-Renormalisation-Rust.ipynb",
    "Resharp-01-Introduction-Rust.ipynb",
    "NLP-10-Classement-Texte-NaiveBayes-FromScratch-Rust.ipynb",
    "GROTH-09-Sites-Topologies-Rust.ipynb",
    "GROTH-10-SheavesOnSpaces-Rust.ipynb",
    "GROTH-12-CohomologieDesFaisceaux-Rust.ipynb",
    "LANGLANDS-03-chaine-de-modularite-vers-fermat-Rust.ipynb",
}


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True)


r = git("rev-parse", "origin/main")
head = r.stdout.decode().strip()
tree = git("ls-tree", "-r", "--name-only", "origin/main").stdout.decode("utf-8", "replace")
paths = set(tree.splitlines())
print("origin/main =", head[:12], "|", len(paths), "chemins a l'arbre")

entries = json.loads(CANDS.read_text(encoding="utf-8"))
cands = entries["entries"] if isinstance(entries, dict) else entries
print("candidats du releve :", len(cands))

ALEA = re.compile(r"np\.random\.|random\.|rng\.|torch\.rand|default_rng\(|RandomState\(|manual_seed\(|random_state\s*=")
res = []
for e in cands:
    tgt = e["target"]
    src = e["source"]
    if Path(tgt).name in DEJA:
        continue
    cs = src.replace("-Python.ipynb", "-CSharp.ipynb")
    if src not in paths or tgt in paths:
        continue
    if cs not in paths:
        continue                      # Rust mode exige le jumeau C# deja sur le ref
    res.append(e)
print("apres filtres (C# present, Rust absent, deja vus exclus) :", len(res))

# mesures sur le carnet source
out = []
for e in res:
    r = git("show", f"origin/main:{e['source']}")
    if r.returncode != 0:
        continue
    try:
        nb = json.loads(r.stdout.decode("utf-8"))
    except Exception:  # noqa: BLE001
        continue
    cells = nb.get("cells", [])
    code = [(i, c) for i, c in enumerate(cells) if c.get("cell_type") == "code"]
    alea = [i for i, c in code if ALEA.search("".join(c.get("source") or []))]
    figs = [i for i, c in code
            if any((o.get("data") or {}).get("image/*") for o in (c.get("outputs") or []))
            or "plt." in "".join(c.get("source") or [])]
    exe = [i for i, c in code if not any(o.get("execution_count") for o in (c.get("outputs") or []))
           and c.get("outputs") is not None]
    roots = sorted({m.group(1) for i, c in code
                    for m in [re.match(r"\s*(?:import|from)\s+([A-Za-z_][\w.]*)", "".join(c.get("source") or []))] if m})
    out.append({
        "grain": e["grain"], "source": e["source"], "target": e["target"],
        "cells": len(cells), "code": len(code), "alea": alea, "figs": figs,
        "not_exec": len(exe), "roots": roots, "bytes": e.get("bytes"),
        "no_equivalent": e.get("no_equivalent"), "network": e.get("network_cells"),
    })

out.sort(key=lambda d: (len(d["alea"]) > 0, len(d["figs"]), d["code"]))
print("\n%-52s %4s %4s %5s %5s  %s" % ("grain", "cell", "code", "alea", "figs", "imports"))
for d in out[:40]:
    print("%-52s %4d %4d %5s %5s  %s" % (
        d["grain"][:52], d["cells"], d["code"],
        ",".join(map(str, d["alea"])) or "-",
        ",".join(map(str, d["figs"])) or "-",
        ",".join(d["roots"])[:70]))
Path("D:/vllm/.tmp/cyc0730/lot49v/lot49_cands.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("\necrit :", len(out), "candidats -> lot49_cands.json")
