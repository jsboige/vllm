"""lot47_ext.py <notebook> — cellules code qui dependent d'une bibliotheque externe
(qwen / transformers / tokenizers) et qui impriment : la source du refus.

Usage : lot47_ext.py <chemin-relatif.ipynb>
"""
import json
import re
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
PAT = re.compile(r"\b(qwen|transformers|tokenizers|AutoTokenizer|AutoModel)\b", re.I)
for i, c in enumerate(nb.get("cells", [])):
    if c.get("cell_type") != "code":
        continue
    src = "".join(c.get("source", []))
    outs = c.get("outputs") or []
    txt = "".join("".join(o.get("text") or []) if isinstance(o.get("text"), list) else (o.get("text") or "")
                  for o in outs if "text" in o)
    hit = PAT.search(src)
    if hit:
        print("=" * 80)
        print(f"cellule {i} | bibliotheque externe : {sorted(set(m.lower() for m in PAT.findall(src)))} "
              f"| sorties: {len(outs)} | texte: {len(txt)} car.")
        print("  1re ligne :", src.splitlines()[0][:110] if src.splitlines() else "")
        # les lignes de sortie qui contiennent une valeur issue de la bibliotheque
        for ln in txt.splitlines()[:6]:
            print("   >>>", ln[:130])
