"""feed_lot52.py [--dry] -- pose les cinq lignes de file du lot C# 52 (issue 36559) dans le pending
du feeder.

Meme procedure que feed_lot51.py : un seul point d'entree (le pending du feeder), validation par le
chargeur du scheduler vivant, puis par `line_defect` du feeder. Ces cinq grains sont neufs :
aucune generation n'est encore enregistree pour eux, donc pas de « retry ». Les cinq specs ont
ete republiees AVANT cette offre (22:01Z) et le [CLAIMED] pose a 22:01:26Z (commentaire
8291967000) ; `nb_coder_leaf_check.py --issue 36559` rend `feedable: true`, `last_marker` =
[CLAIMED, myia-ai-01:vllm].

Usage : feed_lot52.py [--dry]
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
LOT = 36559
# Donneur de noyau C# : doit etre sur origin/main (controle du chargeur).
META = "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Automata/Automata-04-MachinesDeTuring-CSharp.ipynb"

CIBLES = [
    ("MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-CSharp.ipynb",
     "MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-Python.ipynb"),
    ("MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-CSharp.ipynb",
     "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-11-corps-quadratiques-reciprocite-quadratique-Python.ipynb"),
    ("MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-CSharp.ipynb",
     "MyIA.AI.Notebooks/Search/Part3-Cas-pratiques/App-25b-Base-Motifs-RushHour-Python.ipynb"),
    ("MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-CSharp.ipynb",
     "MyIA.AI.Notebooks/SymbolicAI/SmartContracts/02-Solidity-Advanced/SC-07b-ERC20-Invariant-Verification-Python.ipynb"),
    ("MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/Audio-06-3-Diffusion-Comparison-A-vs-B-CSharp.ipynb",
     "MyIA.AI.Notebooks/GenAI/Audio/06-Diffusion-SOTA/Audio-06-3-Diffusion-Comparison-A-vs-B-Python.ipynb"),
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
