"""lot49_dump.py — profil mesure des candidats courts du lot 48 (lecture seule).

Pour chaque candidat : chaque cellule de code (index depuis 0), toutes ses lignes
d'import, ses drapeaux de risque (lecture de disque, reseau, alea, temps, figure,
bibliotheque tierce), la longueur de sa sortie et sa premiere ligne de sortie.

Usage : lot49_dump.py <lot49_short.json> [grain ...]   (sans grain : resume compact)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
cands = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
only = set(sys.argv[2:])

IMP = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", re.M)
FLAGS = [
    ("DISQUE", re.compile(r"\bopen\(|read_csv|read_text|Path\(|os\.path|\.exists\(|json\.load|loadtxt|read_json|glob\(")),
    ("RESEAU", re.compile(r"requests\.|urllib|http[s]?://|socket\.|urlopen\(")),
    ("ALEA", re.compile(r"\brandom\b|np\.random|rng\b|default_rng|RandomState|shuffle\(|\.sample\(|choice\(")),
    ("TEMPS", re.compile(r"\btime\.|perf_counter|datetime|sleep\(")),
    ("FIGURE", re.compile(r"plt\.|matplotlib|\.plot\(|savefig|seaborn|\bsns\.|tqdm")),
    ("TIERCE", re.compile(r"\bnumpy\b|\bnp\.|\bpandas\b|\bpd\.|\bsympy\b|\bscipy\b|\bnetworkx\b|\btorch\b|sklearn|semantic_kernel|tweety\b")),
    ("SUBPROCESS", re.compile(r"subprocess|os\.system|\bexec\(|eval\(|__import__|importlib")),
    ("ENV", re.compile(r"sys\.version|platform\.|os\.environ|getcwd|sys\.executable|__file__")),
]
STD_PY = set("abc argparse array bisect collections cmath contextlib copy csv datetime decimal enum fractions functools hashlib heapq itertools json math operator os pathlib pprint random re statistics string struct subprocess sys time typing warnings".split())


def git_show(path):
    return subprocess.run(["git", "-C", REPO, "show", f"origin/main:{path}"], capture_output=True).stdout.decode("utf-8", "replace")


def out_text(c):
    parts = []
    for o in c.get("outputs") or []:
        t = o.get("text")
        parts.append("".join(t) if isinstance(t, list) else (t or ""))
        d = (o.get("data") or {}).get("text/plain")
        if d:
            parts.append("".join(d) if isinstance(d, list) else d)
        if o.get("output_type") == "error":
            parts.append("<<ERROR " + str(o.get("ename")) + ">>")
    return "\n".join(parts)


for e in cands:
    if only and e["grain"] not in only:
        continue
    nb = json.loads(git_show(e["source"]))
    cells = nb["cells"]
    code = [(i, c) for i, c in enumerate(cells) if c.get("cell_type") == "code"]
    print("=" * 110)
    print(e["grain"], "|", len(cells), "cellules,", len(code), "code |", e["source"])
    allroots = set()
    for i, c in code:
        src = "".join(c.get("source") or [])
        roots = sorted({m.group(1).split(".")[0] for m in IMP.finditer(src)})
        allroots |= set(roots)
        flags = [name for name, rx in FLAGS if rx.search(src)]
        o = out_text(c)
        first = next((ln for ln in o.split("\n") if ln.strip()), "")
        ex = any(o_.get("execution_count") for o_ in (c.get("outputs") or []))
        nerr = sum(1 for o_ in (c.get("outputs") or []) if o_.get("output_type") == "error")
        print("  [%2d] %-4s src=%4d out=%5d %s%s %s" % (
            i, "exe" if ex else "NOEX", len(src), len(o),
            ("imports=" + ",".join(roots)) if roots else "",
            (" ERREUR" if nerr else ""),
            (" " + "/".join(flags)) if flags else ""))
        print("        1re ligne src : " + src.strip().split("\n")[0][:96])
        print("        1re ligne out : " + first[:96])
    tierce = sorted(r for r in allroots if r not in STD_PY)
    print("  racines d'import :", ",".join(sorted(allroots)) or "(aucune)", "| tierces :", ",".join(tierce) or "aucune")
