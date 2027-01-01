"""Phase C : attestation de premiere main, une paire a la fois (apres le commit des fiches)."""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
WT = Path("D:/vllm/.tmp/cs_s45")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LANE = "myia-ai-01:vllm"

REASONS = {
 "ANALYSE-16-Krzyz-Coefficient-Conjecture": (
   "Relu a la main sur l'arbre de la serie : le cote C# "
   "(ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb, 27 cellules dont 8 de code) a ete rejoue dans un "
   "noyau .net-csharp neuf sur ce siege -- 8 cellules de code, 0 erreur, sorties identiques a celles du tapis "
   "(0 difference cellule par cellule) ; 17 portes du harnais vertes sur ce jumeau ; le verdict du critique "
   "independant est lu (approve, sans constat). Cote Python : la seule difference mesuree par l'organe est "
   "l'ajout du lien « jumeau C# » dans la navigation (cellules 0 et 26), accompanyee de la ligne « jumeau C# » "
   "du README de la famille ; le reste du carnet (cellules, code, sorties, ordre, prose) est inchange. "
   "Cote Rust : inchange (mesure de l'organe), non relu dans cette attestation."),
 "Echelles-08-Temperature-Echelles-Thermiques": (
   "Relu a la main sur l'arbre de la serie : le cote C# "
   "(Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb, 23 cellules dont 8 de code) a ete rejoue dans un "
   "noyau .net-csharp neuf sur ce siege -- 8 cellules de code, 0 erreur, sorties identiques a celles du tapis "
   "(0 difference cellule par cellule) ; 18 portes du harnais vertes sur ce jumeau, porte figure-lost comprise ; "
   "le verdict du critique independant est lu (approve, sans constat). Cote Python : la seule difference "
   "mesuree par l'organe est l'ajout du lien « jumeau C# » dans la navigation (cellule 0), accompagne de la ligne "
   "« jumeau C# » du README de la famille ; le reste du carnet (cellules, code, sorties, ordre, prose) est "
   "inchange. Cote Rust : inchange (mesure de l'organe), non relu dans cette attestation."),
}

def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str,a))[:200]} rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-1500:]}")
    return r

for name, reason in REASONS.items():
    r = run(PY, "-X", "utf8", T + "/check_twin_parity.py", "--update", "--pair", name, "--by", LANE,
            "--reason", reason, "--audit-kind", "manual", cwd=str(WT), ok=None)
    print("[attest %s] rc=%s\n%s" % (name[:38], r.returncode, (r.stdout + r.stderr).strip()[-900:]))
    if r.returncode != 0:
        raise SystemExit("attestation echouee : " + name)
print("=== statuts ===")
print(run("git", "-C", str(WT), "status", "--porcelain").stdout)
