"""nbtext.py — texte des sorties d'un carnet, cellule par cellule (stdout + text/plain + erreurs).

usage : python nbtext.py <carnet.ipynb> [index ...]   (sans index : toutes les cellules de code)
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")

nb = json.load(open(sys.argv[1], encoding="utf-8"))
want = [int(x) for x in sys.argv[2:]]


def text(outputs):
    out = []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            if o.get("name") != "stderr":
                out.append("".join(o.get("text", "")))
        elif t in ("display_data", "execute_result"):
            d = o.get("data", {})
            if "text/plain" in d:
                s = "".join(d["text/plain"])
                out.append(s if s.endswith("\n") else s + "\n")
        elif t == "error":
            out.append("<ERREUR %s: %s>\n" % (o.get("ename"), o.get("evalue")))
    return "".join(out)


for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    if want and i not in want:
        continue
    print("=== cellule %d ===" % i)
    print(text(c.get("outputs", [])), end="")
