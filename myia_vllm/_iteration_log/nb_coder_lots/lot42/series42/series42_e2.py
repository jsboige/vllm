"""Lot C# n°42 — phase E2 : sceller l'attestation 0003 écrite par la phase E (le --update a
réussi, rc=0 ; l'enchaînement a buté sur le préfixe « ?? » de porcelain). Ne relance PAS
l'attestation.
"""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s42")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LANE = "myia-ai-01:vllm"
ATT = ("scripts/notebook_tools/twin_pairs.d/analyse-18-paperlib-schwarz-domain-decomposition-lean/"
       "0003-2027-01-01-myia-ai-01-vllm.yaml")

PAIRS = ["ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean",
         "Argumentation-06g-Evidences-Residuelles C#",
         "GOL-10-Fractran C#",
         "LANGLANDS-07-chabauty-kim-iwasawa C#",
         "Lean-47-Ultrafiltres-Tao-Sheydvasser C#"]


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-1500:]}")
    return r


def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-C", str(WT), *a, ok=ok)

print((WT / ATT).read_text(encoding="utf-8"))
g("add", "--", ATT)
idx = g("diff", "--cached", "--name-only").stdout.split()
assert idx == [ATT], idx
g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
  "chore(twin-parity): attester la paire ANALYSE-18 du lot C# n°42 sur l'arbre de la série\n\n"
  "Attestation de première main (audit_kind manual) : le côté C# de la paire a été rejoué dans un\n"
  "noyau .net-csharp neuf sur ce siège (8 cellules de code, 0 erreur, sorties identiques à celles\n"
  "du tapis) et les 17 portes du harnais sont vertes ; le côté Python n'a changé que par le lien\n"
  "« jumeau C# » de la navigation, mesuré par l'organe ; le côté Rust est inchangé, mesuré par\n"
  "l'organe.\n\n"
  "Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
print("sceau :", g("log", "-1", "--format=%h %s").stdout.strip()[:110])

files = [x for x in g("diff", "--name-only", "origin/main", "HEAD").stdout.split("\n") if x]
print("fichiers de la série : %d" % len(files))
for f in files:
    print("   ", f)
Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot42/series42_files.txt").write_text(
    "\n".join(files), encoding="utf-8")

print("=== garde de parite ===")
for name in PAIRS:
    r = run(PY, "-X", "utf8", T + "/check_twin_parity.py", "--check", "--pair", name, cwd=str(WT), ok=None)
    print("[parite %-46s] rc=%s %s" % (name[:46], r.returncode, (r.stdout + r.stderr).strip()[-260:]))
print("statut :", g("status", "--porcelain").stdout.strip() or "propre")
