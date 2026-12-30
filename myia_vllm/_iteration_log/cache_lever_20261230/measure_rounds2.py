"""measure_rounds2.py : prefixe commun des vues de rounds REELS d'un meme grain, selon l'ordre.

Dans chaque dossier de course, le harnais garde :
  - nb_<n>_built.rK.ipynb : l'etat du carnet au round K (r0 = la construction, r1 = apres la
    revision du round 1, ...) ;
  - verify-<n>.pre<ts>.json : le verdict de chaque round, dans l'ordre du temps (le dernier
    est verify-<n>.json).
Le reviseur du round j voit le carnet r(j-1) et cite les cellules du verdict j. La mesure
prend donc les vues REELLES de rounds consecutifs et mesure leur prefixe commun, dans
l'ordre « citees en tete » (l'ordre mesure) et dans l'ordre « carnet d'abord » (celui de la PR).
Lecture seule. Sortie : measure_rounds.txt
"""
import importlib.util as _il
import json
import re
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
assert "order" in D.revision_view.__code__.co_varnames


def common(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def findings_of(v: Path):
    j = json.loads(v.read_text(encoding="utf-8"))
    found = []

    def walk(o):
        if isinstance(o, dict):
            for k, val in o.items():
                if k == "findings" and isinstance(val, list) and val:
                    found.extend(x for x in val if isinstance(x, dict))
                else:
                    walk(val)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(j)
    return found


rows, notes = [], []
for d in sorted(RUNS.glob("issue-*")):
    states = {}
    for nb in d.glob("nb_*_built.r*.ipynb"):
        m2 = re.search(r"\.r(\d+)\.ipynb$", nb.name)
        if m2:
            states[int(m2.group(1))] = nb
    if not states:
        continue
    verdicts = []
    for v in list(d.glob("verify-*.pre*.json")) + list(d.glob("verify-*.json")):
        ts = re.search(r"(\d{8}T\d{6}Z)", v.name)
        verdicts.append((ts.group(1) if ts else "", v))
    verdicts = [v for _, v in sorted(verdicts, key=lambda x: x[0])]
    rounds = []
    for j, v in enumerate(verdicts):
        state = states.get(j)                      # le round j voit l'etat r(j)
        if state is None:
            break
        cited = D.cited_cells(findings_of(v))
        if not cited:
            continue
        rounds.append((state, cited))
    if len(rounds) < 2:
        continue
    for (s1, c1), (s2, c2) in zip(rounds, rounds[1:]):
        a1 = D.revision_view(s1, cited=c1, order="cited_first")
        b1 = D.revision_view(s2, cited=c2, order="cited_first")
        a2 = D.revision_view(s1, cited=c1, order="notebook_first")
        b2 = D.revision_view(s2, cited=c2, order="notebook_first")
        rows.append({"run": d.name, "cited": (c1, c2), "len": len(a2),
                     "cf": common(a1, b1), "nf": common(a2, b2)})

notes.append(f"paires de rounds REELS mesurees : {len(rows)}")
tot = {"len": 0, "cf": 0, "nf": 0}
for r in rows[:40]:
    notes.append(f"{r['run']:30} cites {str(r['cited']):28} vue {r['len']:6} car. | prefixe commun : "
                 f"citees en tete {r['cf']:6} ({100 * r['cf'] / max(r['len'], 1):5.1f} %) -> "
                 f"carnet d'abord {r['nf']:6} ({100 * r['nf'] / max(r['len'], 1):5.1f} %)")
for r in rows:
    tot["len"] += r["len"]; tot["cf"] += r["cf"]; tot["nf"] += r["nf"]
if rows:
    notes.append(f"TOTAL sur {len(rows)} paires : vue {tot['len']} car. | citees en tete {tot['cf']} "
                 f"({100 * tot['cf'] / tot['len']:.1f} %) | carnet d'abord {tot['nf']} "
                 f"({100 * tot['nf'] / tot['len']:.1f} %)")
    better = sum(1 for r in rows if r["nf"] > r["cf"])
    worse = sum(1 for r in rows if r["nf"] < r["cf"])
    same = len(rows) - better - worse
    notes.append(f"paires ameliorees {better} | inchangees {same} | degradees {worse}")
    gain = sum(r["nf"] - r["cf"] for r in rows if r["nf"] > r["cf"])
    loss = sum(r["cf"] - r["nf"] for r in rows if r["nf"] < r["cf"])
    notes.append(f"caracteres gagnes sur les paires ameliorees {gain} | perdus sur les degradees {loss} "
                 f"| pire degradation {max((r['cf'] - r['nf'] for r in rows if r['nf'] < r['cf']), default=0)}")
    notes.append("pairs degradees (run, cites r1 -> r2, perdu) :")
    for r in rows:
        if r["nf"] < r["cf"]:
            notes.append(f"  {r['run']} {r['cited']} perdu {r['cf'] - r['nf']} car.")
    med_cf = sorted(r["cf"] / max(r["len"], 1) for r in rows)[len(rows) // 2]
    med_nf = sorted(r["nf"] / max(r["len"], 1) for r in rows)[len(rows) // 2]
    notes.append(f"mediane du prefixe commun : citees en tete {100 * med_cf:.1f} % | "
                 f"carnet d'abord {100 * med_nf:.1f} %")
    worst = min(rows, key=lambda r: r["nf"] / max(r["len"], 1))
    notes.append(f"le moins bon dossier en carnet d'abord : {worst['run']} "
                 f"{100 * worst['nf'] / max(worst['len'], 1):.1f} %")
Path("D:/vllm/.tmp/cyc30a/measure_rounds.txt").write_text("\n".join(notes), encoding="utf-8", newline="")
print("\n".join(notes[-3:]))
