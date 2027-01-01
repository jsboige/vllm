"""lot49_rank.py — classe les 219 cibles par FACILITE REELLE de portage (mesure, lecture seule).

Une cellule de code est « pure » si elle ne lit pas le disque, ne lance pas de
sous-processus, n'appelle pas le reseau, n'importe aucune racine tierce (hors
bibliotheque standard Python) et ne depend pas d'un helper du depot. Les cellules
d'exercice (sortie « a completer » ou TODO etudiant) sont comptées à part : ce
sont des stubs. Une page est d'autant meilleure qu'elle a plusieurs cellules pures
à sortie non vide et aucune cellule impure hors exercices.

Usage : lot49_rank.py <lot49_cands.json>
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
cands = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
IMP = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", re.M)
STD_PY = set("""abc argparse array asyncio base64 bisect builtins collections cmath contextlib copy csv
ctypes dataclasses datetime decimal difflib enum fractions functools gc gzip hashlib heapq html http
importlib inspect io itertools json keyword linecache math multiprocessing operator os pathlib pickle
pprint queue random re secrets select shelve shutil signal socket sqlite3 statistics string struct
subprocess sys tempfile textwrap threading time traceback types typing unicodedata urllib uuid warnings
weakref zipfile zlib __future__""".split())
BAD = [
    ("DISQUE", re.compile(r"\bopen\(|read_csv|read_text|Path\(|os\.path|\.exists\(|json\.load\(|loadtxt|read_json|glob\(|os\.listdir|os\.walk|os\.scandir|\.read\(|readlines\(")),
    ("RESEAU", re.compile(r"requests\.|urllib|http[s]?://|socket\.|urlopen\(|urllib\.request")),
    ("SUBPROC", re.compile(r"subprocess|os\.system|\bexec\(|\beval\(|__import__|importlib")),
    ("ALEA", re.compile(r"\brandom\.|np\.random|default_rng|RandomState|\.shuffle\(|\.sample\(|\.choice\(")),
    ("TEMPS", re.compile(r"\btime\.|perf_counter|datetime|sleep\(")),
    ("FIGURE", re.compile(r"plt\.|matplotlib|\.plot\(|savefig|seaborn|\bsns\.|show\(")),
    ("ENV", re.compile(r"sys\.version|platform\.|os\.environ|getcwd|sys\.executable|__file__|getsizeof|id\(")),
]
EXO = re.compile(r"compl[ée]ter|TODO|à vous|a vous", re.I)


def out_text(c):
    parts = []
    for o in c.get("outputs") or []:
        t = o.get("text")
        parts.append("".join(t) if isinstance(t, list) else (t or ""))
        d = (o.get("data") or {}).get("text/plain")
        if d:
            parts.append("".join(d) if isinstance(d, list) else d)
        if o.get("output_type") == "error":
            parts.append("<<ERROR>>")
    return "\n".join(parts)


rows = []
for e in cands:
    raw = subprocess.run(["git", "-C", REPO, "show", f"origin/main:{e['source']}"], capture_output=True).stdout
    try:
        nb = json.loads(raw.decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        continue
    pure = impur = exo = 0
    duree = env = fig = 0
    outs = 0
    tierces = set()
    for i, c in enumerate(nb["cells"]):
        if c.get("cell_type") != "code":
            continue
        src = "".join(c.get("source") or [])
        o = out_text(c)
        roots = {m.group(1).split(".")[0] for m in IMP.finditer(src)}
        tier = {r for r in roots if r not in STD_PY}
        tierces |= tier
        fl = [n for n, rx in BAD if rx.search(src)]
        is_exo = bool(EXO.search(src) or EXO.search(o)) and len(o) < 400
        if is_exo:
            exo += 1
            continue
        bad = [f for f in fl if f not in ("TEMPS", "ENV")] or tier
        if bad:
            impur += 1
        else:
            pure += 1
            if o.strip():
                outs += 1
        duree += "TEMPS" in fl
        env += "ENV" in fl
        fig += "FIGURE" in fl
    rows.append(dict(grain=e["grain"], source=e["source"], target=e["target"], code=pure + impur + exo,
                     pure=pure, pure_out=outs, impur=impur, exo=exo, duree=duree, env=env, fig=fig,
                     tierces=sorted(tierces), cells=len(nb["cells"])))

rows.sort(key=lambda r: (r["impur"] > 0, r["fig"] > 0, r["duree"] > 0, r["env"] > 0, -r["pure_out"], r["code"]))
print("%-50s %4s %4s %5s %5s %4s %5s %4s %4s  %s" % (
    "grain", "cell", "code", "purOK", "impur", "exo", "duree", "env", "fig", "tierces"))
for r in rows[:60]:
    print("%-50s %4d %4d %5d %5d %4d %5d %4d %4d  %s" % (
        r["grain"][:50], r["cells"], r["code"], r["pure_out"], r["impur"], r["exo"],
        r["duree"], r["env"], r["fig"], ",".join(r["tierces"])[:40]))
Path("D:/vllm/.tmp/cyc0730/lot49v/lot49_ranked.json").write_text(
    json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("\nsans aucune cellule impure :", sum(1 for r in rows if r["impur"] == 0),
      "| dont sans duree ni figure ni env :", sum(1 for r in rows if r["impur"] == 0 and not (r["duree"] or r["fig"] or r["env"])),
      "| sur", len(rows))
