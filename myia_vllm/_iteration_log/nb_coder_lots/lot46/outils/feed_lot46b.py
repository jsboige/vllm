"""feed_lot46b.py — dépose les DEUX lignes de file supplémentaires du lot Rust n°46
(Compression-06d, Echelles-10) dans le pending du feeder (seul point d'entrée).

Même validation que feed_lot46.py : le chargeur fermé du scheduler vivant doit accepter
les lignes avant leur dépôt. Le contrôle anti-doublon porte sur le pending courant ET
sur le journal du feeder : une ligne déjà partie en file ne doit pas être redéposée.

usage : python feed_lot46b.py [--dry]
"""
import importlib.util, json, sys, tempfile, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HARNESS = Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
PENDING = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
LOG = Path("D:/vllm/.tmp/nbcoder/feeder/feeder.log")
LOT = 36437
META = "MyIA.AI.Notebooks/GameTheory/GameTheory-15-CooperativeGames-Rust.ipynb"
CIBLES = [
    ("MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Compression/Compression-06d-Predire-TroisSens-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Rust.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-10-Flot-Renormalisation-Python.ipynb"),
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
if len(items) != len(lignes):
    raise SystemExit("le chargeur a refuse une ligne : on ne depose rien")

# --- anti-doublon : pending courant + journal du feeder --------------------------------------------
deja = set()
if PENDING.exists():
    for l in PENDING.read_text(encoding="utf-8-sig").splitlines():
        l = l.strip()
        if not l:
            continue
        try:
            d = json.loads(l)
        except Exception:
            continue
        deja.add((d.get("issue"), d.get("notebook")))
log = LOG.read_text(encoding="utf-8", errors="replace") if LOG.exists() else ""
nouvelles = []
for l in lignes:
    d = json.loads(l)
    cle = (d["issue"], d["notebook"])
    if cle in deja:
        print("deja en attente : %s" % d["notebook"])
        continue
    if d["notebook"] in log:
        print("DEJA PARTI (journal du feeder) : %s" % d["notebook"])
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
