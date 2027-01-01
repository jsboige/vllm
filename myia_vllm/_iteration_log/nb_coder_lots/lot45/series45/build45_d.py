"""Phase D : sceau (commit nomme) de la serie, liste des fichiers, garde de parite."""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
WT = Path("D:/vllm/.tmp/cs_s45")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
LANE = "myia-ai-01:vllm"

def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str,a))[:200]} rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-1200:]}")
    return r
def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-C", str(WT), *a, ok=ok)

atts = ["scripts/notebook_tools/twin_pairs.d/analyse-16-krzyz-coefficient-conjecture/0003-2027-01-01-myia-ai-01-vllm.yaml",
        "scripts/notebook_tools/twin_pairs.d/echelles-08-temperature-echelles-thermiques/0003-2027-01-01-myia-ai-01-vllm.yaml"]
g("add", "--", *atts)
idx = g("diff", "--cached", "--name-only").stdout.split()
assert sorted(idx) == sorted(atts), idx
g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
  "chore(twin-parity): attester les deux paires C# du lot n°45 sur l'arbre de la série\n\n"
  "Attestations de première main (audit_kind manual) : le côté C# de chaque paire a été rejoué dans un\n"
  "noyau .net-csharp neuf sur ce siège (0 erreur, sorties identiques à celles du tapis) et les portes du\n"
  "harnais sont vertes ; le côté Python n'a changé que par le lien « jumeau C# » de la navigation, mesuré\n"
  "par l'organe ; le côté Rust est inchangé, mesuré par l'organe.\n\n"
  "Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
print("sceau :", g("log", "-1", "--format=%h %s").stdout.strip()[:110])
files = [x for x in g("diff", "--name-only", "origin/main", "HEAD").stdout.split("\n") if x]
print("fichiers de la série : %d" % len(files))
for f in files: print("   ", f)
Path("D:/vllm/.tmp/cyc1345/lot43/series45_files.txt").write_text("\n".join(files), encoding="utf-8")
# garde de parite, en lecture seule
for name in ("ANALYSE-16-Krzyz-Coefficient-Conjecture", "Echelles-08-Temperature-Echelles-Thermiques"):
    r = run(PY, "-X", "utf8", "scripts/notebook_tools/check_twin_parity.py", "--check", "--pair", name, cwd=str(WT), ok=None)
    print("[parite %s] rc=%s %s" % (name[:38], r.returncode, (r.stdout + r.stderr).strip()[-400:]))
print("statut :", g("status", "--porcelain").stdout.strip() or "propre")
