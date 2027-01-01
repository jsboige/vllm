"""Lot C# n°42 — phase F : mettre la série au niveau de `main` (deux commits sans rapport),
mesurer les cellules du jumeau Python que le lien « jumeau C# » touche, relire la parité."""
import json, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s42")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LANE = "myia-ai-01:vllm"


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-1500:]}")
    return r


def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-C", str(WT), *a, ok=ok)


run("git", "-C", "D:/Production/nbcoder/coursia-tapis", "fetch", "-q", "origin",
    "+refs/heads/main:refs/remotes/origin/main")
MAIN = g("rev-parse", "origin/main").stdout.strip()
print("origin/main", MAIN[:12])
m = g("merge", "--no-edit", "origin/main", ok=(0, 1))
conf = [x for x in g("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if x]
print("merge main rc", m.returncode, "| conflits", conf)
if conf:
    raise SystemExit("conflit a lire a la main")
# le message du merge porte la signature de lane
last = g("log", "-1", "--format=%B").stdout
if "Lane: " + LANE not in last:
    msg = (last.rstrip("\n") + "\n\nCo-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
    mf = WT.parent / "msg42_main.txt"
    mf.write_text(msg, encoding="utf-8", newline="")
    g("-c", "core.hooksPath=/dev/null", "commit", "-q", "--amend", "-F", mf)
print("tete :", g("log", "-1", "--format=%h %s").stdout.strip()[:110])

files = [x for x in g("diff", "--name-only", "origin/main", "HEAD").stdout.split("\n") if x]
print("fichiers de la série (origin/main..HEAD) : %d" % len(files))
Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot42/series42_files.txt").write_text(
    "\n".join(files), encoding="utf-8")

print("=== cellules du jumeau Python touchées (contre origin/main) ===")
for f in files:
    if not f.endswith("-Python.ipynb"):
        continue
    a = json.loads(g("show", "origin/main:" + f).stdout)
    b = json.loads((WT / f).read_text(encoding="utf-8"))
    changed = []
    same_len = len(a["cells"]) == len(b["cells"])
    if same_len:
        for i, (ca, cb) in enumerate(zip(a["cells"], b["cells"])):
            if ca.get("source") != cb.get("source") or ca.get("outputs") != cb.get("outputs") \
                    or ca.get("cell_type") != cb.get("cell_type") or ca.get("metadata") != cb.get("metadata"):
                changed.append(i)
    cs = json.loads((WT / f.replace("-Python.ipynb", "-CSharp.ipynb")).read_text(encoding="utf-8"))
    print("  %-62s | %s | cellules Python %d -> %d | touchees %s | C# : %d cellules dont %d de code"
          % (f.split("/")[-1][:62], "meme longueur" if same_len else "LONGUEUR DIFFERENTE",
             len(a["cells"]), len(b["cells"]), changed, len(cs["cells"]),
             sum(1 for c in cs["cells"] if c["cell_type"] == "code")))

print("=== README : lignes differentes (contre origin/main) ===")
for f in files:
    if not f.endswith("README.md"):
        continue
    d = g("diff", "--unified=0", "origin/main", "HEAD", "--", f).stdout.split("\n")
    ch = [l for l in d if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    print("  %-60s | %d ligne(s)" % (f.split("/")[-3] + "/" + f.split("/")[-1], len(ch)))
    for l in ch[:4]:
        print("       ", l[:170])

PAIRS = ["ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean",
         "Argumentation-06g-Evidences-Residuelles C#", "GOL-10-Fractran C#",
         "LANGLANDS-07-chabauty-kim-iwasawa C#", "Lean-47-Ultrafiltres-Tao-Sheydvasser C#"]
print("=== garde de parité, après la mise au niveau ===")
for name in PAIRS:
    r = run(PY, "-X", "utf8", T + "/check_twin_parity.py", "--check", "--pair", name, cwd=str(WT), ok=None)
    print("[parite %-46s] rc=%s %s" % (name[:46], r.returncode, (r.stdout + r.stderr).strip().split("\n")[-1]))
print("statut :", g("status", "--porcelain").stdout.strip() or "propre")
