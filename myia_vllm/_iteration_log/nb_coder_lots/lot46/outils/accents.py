"""accents.py — les mots accentués des sorties de code d'un carnet, cellule par cellule.
usage : python accents.py <carnet.ipynb>
"""
import json, re, sys

sys.stdout.reconfigure(encoding="utf-8")
nb = json.load(open(sys.argv[1], encoding="utf-8"))
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    texte = ""
    for o in c.get("outputs", []):
        if o.get("output_type") == "stream" and o.get("name") != "stderr":
            texte += "".join(o.get("text", ""))
        elif o.get("output_type") in ("execute_result", "display_data"):
            d = o.get("data", {})
            if "text/plain" in d:
                texte += "".join(d["text/plain"])
    mots = re.findall(r"[^\s]+", texte)
    accentues = [m for m in mots if any(ord(ch) > 127 for ch in m)]
    if accentues:
        print("cellule %d : %s" % (i, " | ".join(accentues)))
