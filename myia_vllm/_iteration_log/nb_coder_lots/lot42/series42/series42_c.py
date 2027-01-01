"""Lot C# n°42 — phase C : rejeu des cinq jumeaux C# dans un noyau .net-csharp neuf.

Deux mesures par jumeau :
  1. les sorties commitees dans la branche de serie sont-elles celles du tapis ?
     (comparaison cellule par cellule avec le carnet construit par le harnais)
  2. le rejeu sur ce siege, dans un noyau neuf, reproduit-il ces sorties ?
     (exec_nb.py --ref <carnot commite>)
"""
import json, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

WT = Path("D:/vllm/.tmp/cs_s42")
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live")
OUT = Path("D:/vllm/.tmp/cyc1345/lot42")
OUT.mkdir(parents=True, exist_ok=True)
EXEC = "D:/vllm/.tmp/cyc1200/exec_nb.py"

PAIRS = [
    ("ANALYSE-18", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/"
                   "ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean-CSharp.ipynb",
     "issue-36382-6d66539d"),
    ("Argumentation-06g", "MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/"
                           "Argumentation-06g-Evidences-Residuelles-CSharp.ipynb",
     "issue-36382-589fa583"),
    ("GOL-10", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran-CSharp.ipynb",
     "issue-36382-4c2371ea"),
    ("LANGLANDS-07", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/"
                     "LANGLANDS-07-chabauty-kim-iwasawa-CSharp.ipynb",
     "issue-36382-36ac9862"),
    ("Lean-47", "MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser-CSharp.ipynb",
     "issue-36382-1bcac47c"),
]


def norm_out(o):
    if o.get("output_type") == "stream":
        return ("stream", o.get("name"), "".join(o.get("text", "")))
    if o.get("output_type") in ("display_data", "execute_result"):
        data = {k: ("".join(v) if isinstance(v, list) else v) for k, v in o.get("data", {}).items()}
        return (o["output_type"], json.dumps(data, sort_keys=True, ensure_ascii=False))
    if o.get("output_type") == "error":
        return ("error", o.get("ename"), o.get("evalue"))
    return (o.get("output_type"), json.dumps(o, sort_keys=True, ensure_ascii=False))


def compare(a_nb, b_nb):
    """Difference de sorties entre deux carnets, cellule par cellule (cellules de code)."""
    diffs = []
    for i, (ca, cb) in enumerate(zip(a_nb["cells"], b_nb["cells"])):
        if ca["cell_type"] != "code":
            continue
        oa = [norm_out(o) for o in ca.get("outputs", [])]
        ob = [norm_out(o) for o in cb.get("outputs", [])]
        if oa != ob:
            diffs.append((i, len(oa), len(ob)))
    return diffs


def run(*a):
    return subprocess.run([str(x) for x in a], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


for name, rel, run_id in PAIRS:
    nb = WT / rel
    built = LIVE / "runs" / run_id / ("nb_%s_built.ipynb" % run_id.split("-")[-1][:6])
    # le nom du carnet construit peut differer : on cherche dans le dossier du run
    cands = sorted((LIVE / "runs" / run_id).glob("*built*.ipynb"))
    print("=== %s" % name, flush=True)
    if cands:
        b = json.loads(cands[0].read_text(encoding="utf-8"))
        a = json.loads(nb.read_text(encoding="utf-8"))
        d = compare(a, b)
        print("   [tapis] carnet construit : %s | differences de sorties : %d %s"
              % (cands[0].name, len(d), d[:6] if d else ""), flush=True)
    else:
        print("   [tapis] pas de carnet construit dans %s" % (LIVE / "runs" / run_id), flush=True)
    out = OUT / ("replay_%s.ipynb" % name)
    r = run("D:/cycle-sc21/venv-py/Scripts/python.exe", EXEC, "--nb", str(nb), "--out", str(out), "--ref", str(nb), "--timeout", "300")
    log = (r.stdout or "") + (r.stderr or "")
    (OUT / ("replay_%s.out" % name)).write_text(log, encoding="utf-8")
    tail = [l for l in log.split("\n") if l.startswith(("cells with output", "DIFF", "TIMEOUT", "Error", "Traceback"))]
    print("   [rejeu] rc=%s | %s" % (r.returncode, " ; ".join(tail[-6:])), flush=True)
print("FIN", flush=True)
