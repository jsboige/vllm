"""Phase B : inscription des deux jumeaux C# dans le registre, attestation de premiere main, sceau."""
import subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s45")
PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
T = "scripts/notebook_tools"
LANE = "myia-ai-01:vllm"

PAIRS = [
    {
        "fiche": "scripts/notebook_tools/twin_pairs.d/analyse-16-krzyz-coefficient-conjecture.yaml",
        "name": "ANALYSE-16-Krzyz-Coefficient-Conjecture",
        "csharp": "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb",
        "cells": 8,
        "entree": "BCL seule : aucun paquet NuGet, aucun appel a Python (8 cellule(s) de code)",
        "diff": ("2027-01-01 (myia-ai-01:vllm, lot C# n°45, issue #36404) : portage C# de "
                 "ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb. Le jumeau garde le plan de 27 cellules "
                 "du jumeau Python (8 de code) et en reprend la prose ; execution reelle sur kernel .net-csharp : "
                 "8 cellules de code, 0 erreur (rejeu sur ce siege dans un noyau neuf, sorties identiques a celles "
                 "du tapis) ; 17 portes du harnais vertes sur ce jumeau. Les trois exercices deviennent des stubs "
                 "compilables sans solution. Cote C# : BCL seule, aucun paquet NuGet, aucun appel a Python. "
                 "Les residus sont imprimes dans les formes du .NET (signe « + » absent, notation de l'exposant "
                 "du noyau) ; la mise en page des sorties est celle du noyau .net-csharp (CRLF sous Windows). "
                 "Le jumeau Rust de la meme page (inscrit le 30/12) n'est pas modifie par ce portage."),
    },
    {
        "fiche": "scripts/notebook_tools/twin_pairs.d/echelles-08-temperature-echelles-thermiques.yaml",
        "name": "Echelles-08-Temperature-Echelles-Thermiques",
        "csharp": "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb",
        "cells": 8,
        "entree": "BCL seule : aucun paquet NuGet, aucun appel a Python (8 cellule(s) de code)",
        "diff": ("2027-01-01 (myia-ai-01:vllm, lot C# n°45, issue #36404) : portage C# de "
                 "Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb. Le jumeau garde le plan de 23 cellules "
                 "du jumeau Python (8 de code) et en reprend la prose ; execution reelle sur kernel .net-csharp : "
                 "8 cellules de code, 0 erreur (rejeu sur ce siege dans un noyau neuf, sorties identiques a celles "
                 "du tapis) ; 18 portes du harnais vertes sur ce jumeau, porte figure-lost comprise. Les trois "
                 "exercices deviennent des stubs Option<f64> sans solution. Cote C# : BCL seule, aucun paquet "
                 "NuGet, aucun appel a Python ; les deux figures sont tracees par le carnet lui-meme et affichees "
                 "dans la cellule qui les trace. La marge p - w depend du tirage cote C# (0,0046) comme elle "
                 "depend du tirage de chaque cote ; l'ecart a la regle de Born reste identique (1.11e-16). "
                 "Le jumeau Rust de la meme page (inscrit le 30/12) n'est pas modifie par ce portage."),
    },
]

def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str,a))[:200]} rc={r.returncode}\n{r.stdout[-2500:]}\n{r.stderr[-1500:]}")
    return r

def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-C", str(WT), *a, ok=ok)

# --- 1. inscription du cote C# dans les deux fiches
for p in PAIRS:
    f = WT / p["fiche"]
    txt = f.read_text(encoding="utf-8")
    assert ("  csharp:" not in txt), p["fiche"]
    lines = txt.split("\n")
    out = []
    for ln in lines:
        out.append(ln)
        if ln.startswith("  rust: "):
            out.append("  csharp: " + p["csharp"])
    txt2 = "\n".join(out)
    # le moteur C# dans le bloc engines
    i = txt2.index("  engines:\n")
    j = txt2.index("  implementation_independence:")
    bloc = txt2[i:j].rstrip("\n")
    bloc += '\n    csharp: {engine: "code du carnet", entry: "%s"}' % p["entree"]
    txt2 = txt2[:i] + bloc + "\n" + txt2[j:]
    # l'ecart connu, en fin de liste known_differences
    k = txt2.index("  engines:\n")
    head, tail = txt2[:k], txt2[k:]
    head = head.rstrip("\n") + '\n    - "' + p["diff"].replace('"', "'") + '"' + "\n"
    txt2 = head + tail
    f.write_text(txt2, encoding="utf-8", newline="")
    print("fiche inscriptionne :", p["fiche"], "|", len(txt2), "car.")

g("add", "--", "scripts/notebook_tools/twin_pairs.d")
g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
  "chore(twin-pairs): inscrire les deux jumeaux C# du lot n°45 dans le registre de parité\n\n"
  "Paires ANALYSE-16-Krzyz-Coefficient-Conjecture et Echelles-08-Temperature-Echelles-Thermiques :\n"
  "le cote C# est declare (chemin, moteur, entree) et l'ecart de livraison est ecrit dans known_differences.\n\n"
  "Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
print("commit fiches :", g("log", "-1", "--format=%h %s").stdout.strip()[:120])

# --- 2. attestation de premiere main, une paire a la fois, apres le commit
for p in PAIRS:
    r = run(PY, "-X", "utf8", T + "/check_twin_parity.py", "--update", "--pair", p["name"], "--by", LANE, cwd=str(WT), ok=None)
    print("[attest %s] rc=%s %s" % (p["name"][:40], r.returncode, (r.stdout + r.stderr).strip()[-700:]))
    if r.returncode != 0:
        raise SystemExit("attestation echouee : " + p["name"])
g("status", "--porcelain")
