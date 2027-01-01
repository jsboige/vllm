"""nbcell.py — imprime la source d'une cellule d'un carnet (les N premières lignes).

usage : python nbcell.py <fichier.ipynb> <indice> [nombre de lignes]
"""
import json, sys

sys.stdout.reconfigure(encoding="utf-8")
nb = json.load(open(sys.argv[1], encoding="utf-8"))
i, n = int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
src = "".join(nb["cells"][i].get("source", []))
for k, line in enumerate(src.split("\n")[:n], 1):
    print("%3d | %s" % (k, line[:420]))
