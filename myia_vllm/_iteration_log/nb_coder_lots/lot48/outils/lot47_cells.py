"""lot47_cells.py <notebook-relatif> <cellule> [<cellule> ...] — cellules Python et leurs sorties
(lue dans le clone read-only, origin/main).
"""
import json
import subprocess
import sys

TAPIS = "D:/Production/nbcoder/coursia-tapis"
sys.stdout.reconfigure(encoding="utf-8")
path = sys.argv[1]
wanted = [int(x) for x in sys.argv[2:]]
head = subprocess.run(["git", "-C", TAPIS, "rev-parse", "origin/main"],
                      capture_output=True, encoding="utf-8").stdout.strip()
raw = subprocess.run(["git", "-C", TAPIS, "show", f"{head}:{path}"],
                     capture_output=True, encoding="utf-8").stdout
nb = json.loads(raw)
cells = nb.get("cells", [])
print(f"# {path} | {len(cells)} cellules")
for i in wanted:
    c = cells[i]
    src = "".join(c.get("source", []))
    print("=" * 80)
    print(f"cellule {i} [{c.get('cell_type')}]")
    print(src[:2500])
    for o in (c.get("outputs") or []):
        if "text" in o:
            print("   >>> " + "".join(o["text"])[:1500].replace("\n", "\n   >>> "))
        else:
            print("   >>> [" + str(o.get("output_type")) + "]")
