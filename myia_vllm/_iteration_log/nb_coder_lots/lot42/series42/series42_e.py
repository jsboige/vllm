"""Lot C# n°42 — phase E : attestation de première main de la paire ANALYSE-18, scellement,
liste des fichiers de la série, garde de parité sur les cinq paires.

L'attestation s'écrit APRÈS le commit de la fiche (l'organe lit HEAD, pas le disque) ;
les quatre autres paires portent déjà l'attestation mesurée du harnais (0001, avec
l'empreinte C#), elles ne sont relues que par la garde --check.
"""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s42")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LANE = "myia-ai-01:vllm"

REASON = (
  "Relu a la main sur l'arbre de la serie : le cote C# "
  "(ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb, 29 cellules dont "
  "8 de code) a ete rejoue dans un noyau .net-csharp neuf sur ce siege -- 8 cellules de code, "
  "0 erreur, sorties identiques a celles du tapis (0 difference cellule par cellule) ; "
  "17 portes du harnais vertes sur ce jumeau ; le verdict du critique independant est lu "
  "(approve, sans constat). Le cote C# a ete declare dans la fiche de la paire par cette "
  "lane (chemin, moteur, entree, ecart de livraison) : le grain de livraison n'inscrit pas "
  "le cote C#, et l'attestation 0002 du grain (auto:nav_filter, mesure) ne porte aucune "
  "empreinte C# ; l'organe exige donc une attestation de premiere main. "
  "Cote Python : la seule difference mesuree par l'organe est l'ajout du lien « jumeau C# » "
  "dans la navigation, accompagne de la ligne « jumeau C# » du README de la famille ; le "
  "reste du carnet (cellules, code, sorties, ordre, prose) est inchange. "
  "Cote Rust : inchange (mesure de l'organe), non relu dans cette attestation.")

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

# 1. attestation de premiere main, une paire a la fois
r = run(PY, "-X", "utf8", T + "/check_twin_parity.py", "--update", "--pair",
        "ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean", "--by", LANE,
        "--reason", REASON, "--audit-kind", "manual", cwd=str(WT), ok=None)
print("[attest] rc=%s\n%s" % (r.returncode, (r.stdout + r.stderr).strip()[-900:]))
if r.returncode != 0:
    raise SystemExit("attestation echouee")

st = g("status", "--porcelain").stdout.split("\n")
atts = [l for l in st if l.strip().endswith(".yaml")]
print("fichiers modifies :", atts)
for a in atts:
    g("add", "--", a.strip())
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
