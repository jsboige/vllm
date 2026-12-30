import json, re, sys
from pathlib import Path
ROOT = Path("D:/vllm/.tmp/lot36c_pub_3000")
cfg = json.loads((ROOT / "lot36c.json").read_text(encoding="utf-8"))
FIG = {"s02": 24, "s09": 12, "s21": 34, "s25": 11, "s26": 13}
KEYS = list(FIG)
REQU = ["- Source Python :", "- Cible C# :", "## Cellules à porter", "## Acceptation",
        "Bibliothèques nommées avant l'écriture", "bibliothèque standard .NET seule",
        "Dépendances : aucune", "Bibliothèques NuGet", "PlotSvg"]
for i, k in enumerate(KEYS):
    md = (ROOT / f"draft/{k}.md").read_text(encoding="utf-8")
    tgt = cfg["leaves"][i]["target"]
    src = cfg["leaves"][i]["target"].replace("-CSharp.ipynb", "-Python.ipynb")
    miss = [r for r in REQU if r not in md]
    # la cellule de figure doit etre dans l'inventaire
    fig = FIG[k]
    fig_in = bool(re.search(r"cellule\s+%d\b" % fig, md)) or bool(re.search(r"\|\s*%d\s*\|" % fig, md))
    # chemin local interdit
    loc = re.findall(r"[A-Za-z]:[\\/][^\s`)\"']+", md)
    print(k, "octets", len(md.encode()), "| manque", miss or "-", "| figure", fig, "presente" if fig_in else "ABSENTE",
          "| chemins locaux", loc or "-", "| cible", "`%s`" % tgt in md)
