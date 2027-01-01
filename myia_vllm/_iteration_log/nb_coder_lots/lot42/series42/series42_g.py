"""Lot C# n°42 — phase G : preuve que les deux gardes rouges de l'arbre de série sont héritées.

Un second worktree sur origin/main (même commit que la base de la série), avec le MÊME cône
clairsemé ; les deux gardes y sont rejouées avec les mêmes arguments ; les sorties sont
comparées octet pour octet. Rien n'est modifié dans l'arbre de série.
"""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

CLONE = "D:/Production/nbcoder/coursia-tapis"
SERIE = Path("D:/vllm/.tmp/cs_s42")
BASE = Path("D:/vllm/.tmp/cs_s42_base")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LOT = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot42")
FOLDERS = ["scripts",
           "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse",
           "MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS",
           "MyIA.AI.Notebooks/SymbolicAI/Lean",
           "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata",
           "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands"]


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r


MB = run("git", "-C", SERIE, "merge-base", "origin/main", "HEAD").stdout.strip()
MAIN = run("git", "-C", SERIE, "rev-parse", "origin/main").stdout.strip()
print("merge-base", MB[:12], "| origin/main", MAIN[:12])
assert MB == MAIN, "la base de la série n'est pas origin/main : mettre au niveau d'abord"

if BASE.exists():
    run("git", "-C", str(BASE), "checkout", "-q", "--detach", MAIN)
else:
    run("git", "-C", CLONE, "worktree", "add", "-q", "--detach", "--no-checkout", str(BASE), MAIN)
    run("git", "-C", str(BASE), "sparse-checkout", "set", "--cone", *FOLDERS)
    run("git", "-C", str(BASE), "checkout", "-q", "--detach", MAIN)
cone_s = run("git", "-C", str(SERIE), "sparse-checkout", "list").stdout
cone_b = run("git", "-C", str(BASE), "sparse-checkout", "list").stdout
assert cone_s == cone_b, (cone_s, cone_b)
print("cône identique sur les deux worktrees : %d dossier(s)" % len(cone_s.split()))

GUARDS = {
    "navchain": [T + "/check_notebook_nav_chain.py", "--check", "--diff-base", MB],
    "navlinks": [T + "/check_notebook_navlinks.py", "--check", "--diff-base", MB, "--quiet", "--tracked-only"],
}
for name, args in GUARDS.items():
    for tag, wt in (("serie", SERIE), ("base", BASE)):
        r = subprocess.run([PY, "-X", "utf8", *args], cwd=str(wt), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        (LOT / ("%s_%s.out" % (name, tag))).write_text(r.stdout + r.stderr, encoding="utf-8", newline="")
        print("%-9s %-6s rc=%s | %d car. | dernière ligne : %s"
              % (name, tag, r.returncode, len(r.stdout + r.stderr), (r.stdout + r.stderr).strip().split("\n")[-1][:150]))
    a = (LOT / ("%s_serie.out" % name)).read_bytes()
    b = (LOT / ("%s_base.out" % name)).read_bytes()
    print("   >>> %s : sorties %s" % (name, "IDENTIQUES octet pour octet" if a == b else "DIFFERENTES (%d vs %d)" % (len(a), len(b))))
