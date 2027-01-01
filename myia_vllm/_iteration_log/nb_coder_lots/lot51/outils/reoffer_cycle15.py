"""reoffer_cycle15.py [--dry] -- remet en file les deux grains refuses par le critique le 01/01
(Fallacy-03 du lot 51, Infer-07b du lot 47), apres republication de leurs specs (21:57Z-21:58Z).

Les specs ont ete REPUBLIEES avant cette offre :
- Geometry-05-Pont-Formel : commentaire 8291896428 (21:57:39Z)
- Fallacy-03-taxonomy-coverage-gap : commentaire 8291903402 (21:58:02Z)
- Infer-07b-TrueSkill-Formules-Fermees : commentaire 8291904220 (21:58:04Z)

Validation par le chargeur du scheduler vivant, puis par `line_defect` du feeder, puis controle de
l'etat vivant (ni en attente, ni en cours, retry vivant < retry pose), avant tout depot dans
l'unique point d'entree.

Usage : reoffer_cycle15.py [--dry]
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
STATE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
META = "MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb"

LIGNES = [
    {"issue": 36541, "notebook": "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Rust.ipynb",
     "source_nb": "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-03-taxonomy-coverage-gap-Python.ipynb",
     "retry": 1},
    {"issue": 36458, "notebook": "MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Rust.ipynb",
     "source_nb": "MyIA.AI.Notebooks/Probas/Infer/Infer-07b-TrueSkill-Formules-Fermees-Python.ipynb",
     "retry": 6},
]

spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)

lignes = []
for d in LIGNES:
    lignes.append(json.dumps({"issue": d["issue"], "claim": True, "max_stage": 5, "hold_pr": True,
                               "repair_rounds": 3, "timeout": 5400, "claim_late": True,
                               "notebook": d["notebook"], "source_nb": d["source_nb"],
                               "meta_from": META, "retry": d["retry"]}, ensure_ascii=False))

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

state = json.loads(STATE.read_text(encoding="utf-8"))
grain = state["grains"]
depose = []
for d, ligne in zip(LIGNES, lignes):
    cle = "#%d:%s" % (d["issue"], d["notebook"])
    g = grain.get(cle) or {}
    print("etat vivant %s : status=%s retry=%s last_verdict=%s"
          % (cle.split(":")[1].split("/")[-1], g.get("status"), g.get("retry"), g.get("last_verdict")))
    if g.get("status") == "running":
        raise SystemExit("rien depose : %s est en cours" % cle)
    if int(g.get("retry") or 0) >= d["retry"]:
        raise SystemExit("rien depose : retry vivant %s >= %s" % (g.get("retry"), d["retry"]))
    depose.append(ligne)

if PENDING.exists():
    for l in PENDING.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if not l:
            continue
        dd = json.loads(l)
        for d in LIGNES:
            if dd.get("issue") == d["issue"] and dd.get("notebook") == d["notebook"]:
                raise SystemExit("rien depose : %s est deja en attente" % d["notebook"])

if "--dry" in sys.argv:
    for l in depose:
        print("DRY :", l)
    raise SystemExit(0)

with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
    for l in depose:
        fh.write(l + "\n")
print("depose dans %s a %s" % (PENDING, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
for l in depose:
    print("   ", l)
