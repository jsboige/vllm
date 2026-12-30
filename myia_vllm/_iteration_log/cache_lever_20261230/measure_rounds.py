"""measure_rounds.py : prefixe commun de deux ronds REELS d'un meme carnet, selon l'ordre de la vue.

Pour chaque dossier de course du tapis qui porte au moins deux verdicts (verify-<k>.json) :
  - les cellules citees de chaque rond = cited_cells(findings du verdict) ;
  - le carnet = le carnet construit du dossier (b_<issue>_built.ipynb) -- MEME etat pour les
    deux ronds : la mesure isole l'effet de l'ORDRE, pas les reecritures du carnet ;
  - pour chaque ordre, la longueur du prefixe commun des vues des deux premiers ronds.
Le pilote importe est celui du worktree de la PR (il porte le parametre `order`).
Lecture seule. Sortie : measure_rounds.txt
"""
import importlib.util as _il
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = "D:/vllm/.tmp/ms_revprefix/servers/sk-agent/harness/nb_coder"
RUNS = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/runs")
sys.path.insert(0, H)
m = _il.spec_from_file_location("nb_coder_driver", H + "/nb_coder_driver.py")
D = _il.module_from_spec(m)
sys.modules["nb_coder_driver"] = D
m.loader.exec_module(D)
assert "order" in D.revision_view.__code__.co_varnames, "le pilote importe ne porte pas `order`"


def common(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def findings_of(v: Path):
    j = json.loads(v.read_text(encoding="utf-8"))
    for holder in (j.get("answer") or {}, j):
        f = holder.get("findings")
        if isinstance(f, list) and f:
            return f
    return []


rows, notes = [], []
for d in sorted(RUNS.glob("issue-*")):
    vs = sorted(d.glob("verify-*.json"))
    if len(vs) < 2:
        continue
    nb = next(iter(d.glob("b_*_built.ipynb")), None)
    if not nb:
        continue
    cites = [D.cited_cells(findings_of(v)) for v in vs[:2]]
    if not any(cites):
        continue
    a1 = D.revision_view(nb, cited=cites[0], order="cited_first")
    b1 = D.revision_view(nb, cited=cites[1], order="cited_first")
    a2 = D.revision_view(nb, cited=cites[0], order="notebook_first")
    b2 = D.revision_view(nb, cited=cites[1], order="notebook_first")
    n = len(json.loads(nb.read_text(encoding="utf-8")).get("cells", []))
    rows.append({"run": d.name, "cells": n, "c1": cites[0], "c2": cites[1], "len": len(a2),
                 "cf": common(a1, b1), "nf": common(a2, b2)})

notes.append(f"dossiers avec >= 2 verdicts et un carnet construit, cites non vides : {len(rows)}")
tot = {"len": 0, "cf": 0, "nf": 0}
for r in rows:
    notes.append(f"{r['run']:30} cellules {r['cells']:3} | cites r1 {r['c1']} r2 {r['c2']} | "
                 f"vue {r['len']:6} car. | prefixe commun : citees en tete {r['cf']:6} "
                 f"({100 * r['cf'] / max(r['len'], 1):5.1f} %) -> carnet d'abord {r['nf']:6} "
                 f"({100 * r['nf'] / max(r['len'], 1):5.1f} %)")
    tot["len"] += r["len"]; tot["cf"] += r["cf"]; tot["nf"] += r["nf"]
if rows:
    notes.append(f"TOTAL sur {len(rows)} dossiers : vue {tot['len']} car. | citees en tete {tot['cf']} "
                 f"({100 * tot['cf'] / tot['len']:.1f} %) | carnet d'abord {tot['nf']} "
                 f"({100 * tot['nf'] / tot['len']:.1f} %)")
    worst = min(rows, key=lambda r: r["nf"] / max(r["len"], 1))
    notes.append(f"le moins bon dossier en carnet d'abord : {worst['run']} "
                 f"{100 * worst['nf'] / max(worst['len'], 1):.1f} %")
Path("D:/vllm/.tmp/cyc30a/measure_rounds.txt").write_text("\n".join(notes), encoding="utf-8", newline="")
print("\n".join(notes[-4:]))
