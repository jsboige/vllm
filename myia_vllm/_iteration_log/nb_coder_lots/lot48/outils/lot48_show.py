"""Affiche les cellules d'un carnet Python a origin/main (clone read-only).

Usage : lot48_show.py <chemin-relatif.ipynb>
"""
import json
import subprocess
import sys

TAPIS = "D:/Production/nbcoder/coursia-tapis"
sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
head = subprocess.run(["git", "-C", TAPIS, "rev-parse", "origin/main"],
                      capture_output=True, encoding="utf-8").stdout.strip()
raw = subprocess.run(["git", "-C", TAPIS, "show", f"{head}:{path}"],
                     capture_output=True, encoding="utf-8").stdout
nb = json.loads(raw)
for i, c in enumerate(nb.get("cells", [])):
    src = "".join(c.get("source", []))
    kind = c.get("cell_type")
    outs = c.get("outputs", []) or []
    kinds = [o.get("output_type") for o in outs]
    print(f"--- cellule {i} [{kind}] outputs={kinds}")
    print(src[:1200])
    for o in outs:
        t = "".join(o.get("text", [])) if "text" in o else ""
        if t:
            print("   >>>", t[:500].replace("\n", "\n   >>> "))
