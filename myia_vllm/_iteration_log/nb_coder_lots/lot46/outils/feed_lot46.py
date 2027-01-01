"""feed_lot46.py — prépare, VALIDE et dépose les deux lignes de file du lot Rust n°46 dans le
pending du feeder (le seul point d'entrée : la file du convoyeur n'est jamais touchée ici).

La validation utilise le chargeur fermé du scheduler vivant (celui que le feeder utilise
lui-même) : une ligne refusée par lui ne doit jamais arriver dans la file.

usage : python feed_lot46.py [--dry]
"""
import importlib.util, json, os, sys, tempfile, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
LOT = 36437
META = "MyIA.AI.Notebooks/GameTheory/GameTheory-15-CooperativeGames-Rust.ipynb"
CIBLES = [
    ("MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Rust.ipynb",
     "MyIA.AI.Notebooks/Probas/PyMC/PyMC-07b-TrueSkill-Formules-Fermees-Python.ipynb"),
    ("MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Rust.ipynb",
     "MyIA.AI.Notebooks/Search/Part2-CSP/CSP-08b-Spatial-RCC8-Python.ipynb"),
]
BASE = {"issue": LOT, "meta_from": META, "claim": True, "max_stage": 5, "hold_pr": True,
        "repair_rounds": 3, "timeout": 5400, "claim_late": True}

lignes = []
for cible, source in CIBLES:
    d = dict(BASE)
    d["notebook"] = cible
    d["source_nb"] = source
    lignes.append(json.dumps(d, ensure_ascii=False))

# --- validation par le chargeur du scheduler vivant ------------------------------------------------
spec = importlib.util.spec_from_file_location("nb_coder_scheduler", HARNESS / "nb_coder_scheduler.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["nb_coder_scheduler"] = mod
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "queue.jsonl"
    p.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="")
    items, digest = mod.load_queue(p)
print("chargeur du scheduler : %d ligne(s) acceptee(s), sha256=%s" % (len(items), digest[:12]))

# --- dépôt dans le pending du feeder ------------------------------------------------------------------
existant = PENDING.read_text(encoding="utf-8-sig").splitlines() if PENDING.exists() else []
deja = set()
for l in existant:
    l = l.strip()
    if not l:
        continue
    try:
        d = json.loads(l)
    except Exception:
        continue
    deja.add((d.get("issue"), d.get("notebook")))
nouvelles = []
for l in lignes:
    d = json.loads(l)
    if (d["issue"], d["notebook"]) in deja:
        print("deja en attente : %s" % d["notebook"])
        continue
    nouvelles.append(l)
if not nouvelles:
    print("rien a deposer")
    raise SystemExit(0)
if "--dry" in sys.argv:
    print("DRY : %d ligne(s) seraient deposees" % len(nouvelles))
    for l in nouvelles:
        print("   " + l)
    raise SystemExit(0)
with open(PENDING, "a", encoding="utf-8", newline="\n") as fh:
    for l in nouvelles:
        fh.write(l + "\n")
print("depose dans %s : %d ligne(s) a %s" % (PENDING, len(nouvelles),
      time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
for l in nouvelles:
    print("   " + l)
