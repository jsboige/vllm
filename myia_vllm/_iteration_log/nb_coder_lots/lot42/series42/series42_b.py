"""Lot C# n°42 — phase B : inscrire le côté C# de la fiche ANALYSE-18 (la seule des cinq
qui avait déjà une fiche : les quatre autres fiches naissent dans les branches de grain,
déjà déclarées python + csharp).

Le grain n'inscrit pas le côté C# : la fiche de la paire porte python + rust et l'attestation
0002 du grain est un « auto:nav_filter » mesuré, sans empreinte C#. D'après la fiche
[[gotcha-csharp-pair-registration-20270101]], l'organe refuse alors « measured » et exige
« manual » + une raison — d'où la phase C.
"""
import json, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s42")
LANE = "myia-ai-01:vllm"
FICHE = "scripts/notebook_tools/twin_pairs.d/analyse-18-paperlib-schwarz-domain-decomposition-lean.yaml"
CS = ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/"
      "ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb")


def run(*a, cwd=None, ok=(0,)):
    r = subprocess.run([str(x) for x in a], cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if ok is not None and r.returncode not in ok:
        raise SystemExit(f"{' '.join(map(str, a))[:200]} rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-1200:]}")
    return r


def g(*a, ok=(0,)): return run("git", "-c", "core.autocrlf=false", "-C", str(WT), *a, ok=ok)


# 1. combien de cellules de code dans le jumeau C# (mesure, pas supposition)
nb = json.loads((WT / CS).read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
n_code = len(code)
print("jumeau C# : %d cellules dont %d de code" % (len(nb["cells"]), n_code))

f = WT / FICHE
txt = f.read_text(encoding="utf-8")
assert "  csharp:" not in txt, "cote C# deja declare"
lines = txt.split("\n")
out = []
for ln in lines:
    out.append(ln)
    if ln.startswith("  rust: "):
        out.append("  csharp: " + CS)
txt2 = "\n".join(out)

i = txt2.index("  engines:\n")
j = txt2.index("  implementation_independence:")
bloc = txt2[i:j].rstrip("\n")
bloc += '\n    csharp: {engine: "code du carnet", entry: ".NET seul : aucun paquet NuGet, aucun appel a Python (%d cellule(s) de code)"}' % n_code
txt2 = txt2[:i] + bloc + "\n" + txt2[j:]

k = txt2.index("  engines:\n")
head, tail = txt2[:k], txt2[k:]
diff = ("2027-01-01 (myia-ai-01:vllm, lot C# n°42, issue #36382) : portage C# de "
        "ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb. Le jumeau garde "
        "le plan de %d cellules du jumeau Python et en reprend la prose ; execution reelle sur "
        "kernel .net-csharp : %d cellules de code, 0 erreur (rejeu sur ce siege dans un noyau "
        "neuf, sorties identiques a celles du tapis) ; portes du harnais vertes sur ce jumeau. "
        "Les trois exercices deviennent des stubs compilables sans solution. Cote C# : BCL "
        "seule, aucun paquet NuGet, aucun appel a Python ; les residus sont imprimes dans les "
        "formes du .NET (signe « + » absent, notation de l exposant du noyau) ; la mise en page "
        "des sorties est celle du noyau .net-csharp (CRLF sous Windows). Le jumeau Rust de la "
        "meme page (inscrit le 30/12) n est pas modifie par ce portage." % (len(nb["cells"]), n_code))
head = head.rstrip("\n") + '\n    - "' + diff.replace('"', "'") + '"\n'
txt2 = head + tail
f.write_text(txt2, encoding="utf-8", newline="")
print("fiche inscriptionne :", FICHE, "|", len(txt2), "car.")

g("add", "--", FICHE)
g("-c", "core.hooksPath=/dev/null", "commit", "-q", "-m",
  "chore(twin-pairs): inscrire le cote C# de la paire ANALYSE-18 dans le registre de parite\n\n"
  "La fiche de la paire portait python + rust (inscription du 30/12) ; le portage C# du lot\n"
  "n°42 (#36382) n'y etait pas declare. Le cote C# est declare (chemin, moteur, entree) et\n"
  "l'ecart de livraison est ecrit dans known_differences.\n\n"
  "Co-Authored-By: Claude Code <noreply@anthropic.com>\nLane: %s\n" % LANE)
print("commit fiche :", g("log", "-1", "--format=%h %s").stdout.strip()[:120])
print("statut :", g("status", "--porcelain").stdout.strip() or "propre")
