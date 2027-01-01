"""verify_specs48.py — verifie les cinq specs du lot 48 avec les fonctions du harnais epingle.

- `parse_spec_tolerance_rows` : le tableau est lu comme le harnais le lit ;
- `spec_row_kind` : chaque ligne doit tomber dans la famille voulue (non_comparable) ;
- `stale_declared_rows` : aucune ligne declaree ne peut etre satisfaite (lecture du seul Python) ;
- le motif du pilote (SPEC_DRAFT_TARGET_RE) doit reconnaitre la ligne « Cible : `…` ».

Usage : verify_specs48.py
"""
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
RACINE = Path("D:/vllm/.tmp/cyc0730/lot47v")
REPO = "D:/Production/nbcoder/coursia-tapis"


def load(name):
    spec = importlib.util.spec_from_file_location(name, HARNESS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


integ = load("nb_coder_integrate")
drv_src = (HARNESS / "nb_coder_driver.py").read_text(encoding="utf-8")
m = re.search(r"SPEC_DRAFT_TARGET_RE\s*=\s*re\.compile\(\s*(r?\"[^\"]*\")", drv_src, re.S)
pat = m.group(1) if m else None
if pat and pat.startswith("r"):
    pat = pat[2:-1]
elif pat:
    pat = pat[1:-1]
print("motif du pilote :", pat)
rx = re.compile(pat, re.M) if pat else None

specs = json.loads((RACINE / "specs48.json").read_text(encoding="utf-8"))
ok = True
for e in specs:
    body = (RACINE / "specout48" / (e["file"] + ".md")).read_text(encoding="utf-8")
    rows = integ.parse_spec_tolerance_rows(body)
    print("=" * 90)
    print(e["file"], "|", len(body), "car.")
    cible = rx.findall(body) if rx else []
    print("  ligne(s) « Cible : » reconnues :", cible[:2])
    if e["target"] not in cible:
        ok = False
        print("  !! la cible attendue n'est pas reconnue par le motif du pilote")
    if not rows:
        print("  !! aucune ligne de tolerance lue")
        ok = False
    for cell, rl in sorted(rows.items()):
        for r in rl:
            kind = integ.spec_row_kind(r)
            print("  cellule %-3d kind=%-14s quantite=%s" % (cell, kind, r["quantity"][:70]))
            if kind != "non_comparable":
                ok = False
                print("  !! kind inattendu")
    # stale : lecture du seul carnet Python
    raw = subprocess.run(["git", "-C", REPO, "show", f"origin/main:{e['source']}"], capture_output=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        pnb = Path(tmp) / "py.ipynb"
        pnb.write_bytes(raw)
        stale = integ.stale_declared_rows(body, pnb)
    print("  lignes perimees (stale_declared_rows) :", stale or "aucune")
    if stale:
        ok = False
print("\nVERDICT :", "les cinq specs sont lisibles par le harnais" if ok else "PROBLEME")
