"""Lot C# n°42 — phase D : portes du harnais jouées en local, en lecture seule, sur les cinq
jumeaux C# rejoués (mêmes fonctions que le harnais épinglé, importées sans écrire d'octet).

usage : python -I -B gates_run.py <source-Python.ipynb> <jumeau-CSharp.exec.ipynb> <spec.md> <rel> <sortie.json>
"""
import shutil, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

PY = r"D:/cycle-sc21/venv-py/Scripts/python.exe"
GATES = "D:/vllm/.tmp/cyc1345/lot43/gates_run.py"
WT = Path("D:/vllm/.tmp/cs_s42")
SCR = Path("D:/vllm/.tmp/cyc1345/lot42/gates_scratch")
SCR.mkdir(parents=True, exist_ok=True)
LOT = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot42")

PAIRS = [
    ("ANALYSE-18", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/"
                   "ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean", "spec_analyse18.md"),
    ("Argumentation-06g", "MyIA.AI.Notebooks/SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/"
                           "Argumentation-06g-Evidences-Residuelles", "spec_argum06g.md"),
    ("GOL-10", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-10-Fractran", "spec_gol10.md"),
    ("LANGLANDS-07", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Langlands/"
                     "LANGLANDS-07-chabauty-kim-iwasawa", "spec_langlands07.md"),
    ("Lean-47", "MyIA.AI.Notebooks/SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser", "spec_lean47.md"),
]

for name, base, spec in PAIRS:
    replay = Path("D:/vllm/.tmp/cyc1345/lot42/replay_%s.ipynb" % name)
    if not replay.exists():
        print("=== %s : rejeu absent, ABORT" % name, flush=True)
        raise SystemExit(1)
    exec_nb = SCR / ("%s.exec.ipynb" % base.split("/")[-1])
    shutil.copyfile(replay, exec_nb)
    src = WT / (base + "-Python.ipynb")
    rel = base + "-CSharp.ipynb"
    out = LOT / ("gates_%s.json" % name.lower().replace("-", "_"))
    log = LOT / ("gates_%s.out" % name.lower().replace("-", "_"))
    r = subprocess.run([PY, "-I", "-B", GATES, str(src), str(exec_nb), str(LOT / spec), rel, str(out)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    first = [l for l in (r.stdout or "").split("\n") if l.startswith("portes :")]
    last = [l for l in (r.stdout or "").split("\n") if l.startswith("bloquantes")]
    print("=== %s rc=%s | %s | %s" % (name, r.returncode, first[0] if first else "?",
                                      last[0] if last else "?"), flush=True)
print("FIN", flush=True)
