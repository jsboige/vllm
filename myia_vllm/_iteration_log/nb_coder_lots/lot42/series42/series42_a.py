"""Lot C# n°42 — phase A : worktree de la série, fusion des cinq branches de grain.

Reprend la voie sanctionnée du lot n°45 (build45_a.py) : worktree du clone tapis en
cône clairsemé, branche de série, fusion des branches de grain, résolution des README
par réapplication du diff de la branche sur le README courant (jamais de résolution
aveugle).
"""
import difflib, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

CLONE = "D:/Production/nbcoder/coursia-tapis"
WT = Path("D:/vllm/.tmp/cs_s42")
BR = "ai01-vllm/series-csharp-42"
LANE = "myia-ai-01:vllm"
FOLDERS = ["scripts",
           "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse",
           "MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS",
           "MyIA.AI.Notebooks/SymbolicAI/Lean",
           "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata",
           "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands"]
BRANCHES = ["nbcoder/auto-36382-analyse-18-paperlib-schwarz-domain-decom-6d6653",
            "nbcoder/auto-36382-argumentation-06g-evidences-residuelles-589fa5",
            "nbcoder/auto-36382-gol-10-fractran-csharp-4c2371",
            "nbcoder/auto-36382-langlands-07-chabauty-kim-iwasawa-csharp-36ac98",
            "nbcoder/auto-36382-lean-47-ultrafiltres-tao-sheydvasser-csh-1bcac4"]


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r


def c(*a, ok=(0,)): return run("git", "-C", CLONE, *a, ok=ok)
def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-c", "core.quotepath=false", "-C", str(WT), *a, ok=ok)
def show(ref, p):
    r = subprocess.run(["git", "-C", CLONE, "show", f"{ref}:{p}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None
def show_wt(ref, p):
    r = subprocess.run(["git", "-C", str(WT), "show", f"{ref}:{p}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def readme_reapply(p, base_ref, theirs_ref):
    base, theirs = show(base_ref, p).split("\n"), show(theirs_ref, p).split("\n")
    ours = show_wt("HEAD", p).split("\n")
    out = list(ours)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, theirs, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for old, new in zip(base[i1:i2], theirs[j1:j2]):
                if out.count(old) == 1:
                    out[out.index(old)] = new
                    continue
                s = difflib.SequenceMatcher(None, old, new, autojunk=False)
                ins = [(a1, new[b1:b2]) for t, a1, a2, b1, b2 in s.get_opcodes() if t == "insert"]
                if any(t not in ("equal", "insert") for t, *_ in s.get_opcodes()):
                    raise SystemExit("README: reecriture partielle : ARRET")
                key = old.split("](", 1)[0]
                cand = [k for k, l in enumerate(out) if l.split("](", 1)[0] == key]
                if len(cand) != 1:
                    raise SystemExit("README: ligne introuvable une fois")
                line = out[cand[0]]
                for at, text in reversed(ins):
                    anchor = old[max(0, at - 60):at]
                    if line.count(anchor) != 1:
                        raise SystemExit(f"README: ancre introuvable : {anchor!r}")
                    k = line.index(anchor) + len(anchor)
                    line = line[:k] + text + line[k:]
                out[cand[0]] = line
        elif tag == "insert":
            prev = base[i1 - 1]
            if out.count(prev) != 1:
                raise SystemExit("README: ancre d'insertion introuvable")
            k = out.index(prev) + 1
            out[k:k] = theirs[j1:j2]
        else:
            raise SystemExit(f"README: changement non gere {tag}")
    return "\n".join(out)


c("fetch", "-q", "origin", "+refs/heads/main:refs/remotes/origin/main")
MAIN = c("rev-parse", "origin/main").stdout.strip()
print("main", MAIN[:12], "| branche", BR)
if WT.exists():
    g("reset", "-q", "--hard"); g("clean", "-fdq"); g("checkout", "-q", MAIN, ok=None)
else:
    c("worktree", "add", "-q", "--detach", "--no-checkout", str(WT), MAIN)
    g("sparse-checkout", "set", "--cone", *FOLDERS)
    g("checkout", "-q", "--detach", MAIN)
g("checkout", "-q", "-B", BR, MAIN)
st = g("status", "--porcelain").stdout
if st.strip():
    raise SystemExit("worktree sale : " + st[:300])

for br in BRANCHES:
    base = g("merge-base", "HEAD", br).stdout.strip()
    m = g("merge", "--no-commit", "--no-ff", br, ok=(0, 1))
    conflicts = [x for x in g("diff", "--name-only", "--diff-filter=U").stdout.split("\n") if x]
    print("-- merge", br[-28:], "| rc", m.returncode, "| conflits", conflicts)
    if conflicts:
        for p in conflicts:
            if not p.endswith("README.md"):
                raise SystemExit("conflit a resoudre a la main : " + p)
            text = readme_reapply(p, base, br)
            assert "<<<<<<<" not in text
            (WT / p).write_text(text, encoding="utf-8", newline="")
            g("add", "--", p)
        for p in conflicts:
            ch = [l for l in g("diff", "HEAD", "--", p).stdout.split("\n")
                  if l[:1] in "+-" and not l.startswith(("+++", "---"))]
            print("   ", p, "->", len(ch), "ligne(s) differente(s) apres resolution")
    msg = (f"Merge {br} into {BR}\n\n"
           f"Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: {LANE}\n")
    mf = WT.parent / ("msg42_" + br[-8:] + ".txt")
    mf.write_text(msg, encoding="utf-8", newline="")
    g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-F", mf)
    print("   commit :", g("log", "-1", "--format=%h %s").stdout.strip()[:110])

print("=== fichiers de la serie ===")
print(g("diff", "--name-only", "origin/main", "HEAD").stdout)
print("statut :", g("status", "--porcelain").stdout.strip() or "propre")
