"""feed_lot51.py [--dry] -- pose les cinq lignes de file du lot 51 (issue 36541) dans le pending du feeder.

Meme procedure que feed_lot48/49/50.py : un seul point d'entree (le pending du feeder), validation
par le chargeur du scheduler vivant, puis par le controle de ligne du feeder et par
`queue_line_check.py`. Ces cinq grains sont neufs : aucune generation n'est encore enregistree
pour eux, donc pas de « retry ». Les cinq specs ont ete republiees AVANT cette offre
(20:53Z et 20:56Z).

Usage : feed_lot51.py [--dry]
"""
import importlib.util
import json
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
LOT = 36541
META = "MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb"

CIBLES = [
    ("MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb",
     "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Python.ipynb"),
    ("MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb",
     "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Lean-38-Capstone-Geometry-Lean-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Geometry/Geometry-05-Pont-Formel-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/GOL-06-Translateur-Life-Python.ipynb"),
]

lignes = []
for cible, source in CIBLES:
    lignes.append(json.dumps({"issue": LOT, "claim": True, "max_stage": 5, "hold_pr": True,
                              "repair_rounds": 3, "timeout": 5400, "claim_late": True,
                              "notebook": cible, "source_nb": source,
                              "meta_from": META}, ensure_ascii=False))

spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "queue.jsonl"
    p.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="")
    items, digest = mod.load_queue(p)
print("chargeur du scheduler : %d/%d ligne(s) acceptee(s), sha256=%s"
      % (len(items), len(lignes), digest[:12]))

try:
    spec2 = importlib.util.spec_from_file_location("nb_coder_feeder", HARNESS / "nb_coder_feeder.py")
    fed = importlib.util.module_from_spec(spec2)
    sys.modules["nb_coder_feeder"] = fed
    spec2.loader.exec_module(fed)
    for it in items:
        print("  line_defect ->", fed.line_defect(it) or "OK")
except Exception as e:  # noqa: BLE001
    print("line_defect indisponible :", e)

deja = set()
if PENDING.exists():
    for l in PENDING.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if not l:
            continue
        try:
            d = json.loads(l)
        except Exception:  # noqa: BLE001
            continue
        deja.add((d.get("issue"), d.get("notebook")))
nouvelles = [c for c, _ in CIBLES if (LOT, c) not in deja]
print("deja en attente :", len(CIBLES) - len(nouvelles), "| a deposer :", len(nouvelles))
if "--dry" in sys.argv:
    for l in lignes:
        print("DRY :", l)
    raise SystemExit(0)
if not nouvelles:
    raise SystemExit(0)
with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
    for l in lignes:
        d = json.loads(l)
        if d["notebook"] in nouvelles:
            fh.write(l + "\n")
print("depose dans %s a %s" % (PENDING, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
for l in lignes:
    print("   ", l)
