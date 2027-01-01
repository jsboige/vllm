"""belt_mine — lecture seule : les grains des lots de la lane (issue, carnet, statut, essai, heures, verdict)."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
PEND = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
NAMES = ("SERRE-01", "Echelles-01", "RAG-04", "Infer-07b", "GROTH-09", "GROTH-10", "GROTH-12",
         "LANGLANDS-03", "Droit-03", "Geometry-03", "Geometry-04", "NLP-10")
st = json.loads(LIVE.read_text(encoding="utf-8"))
g = st["grains"]
rows = []
for key, d in g.items():
    nb = str(d.get("notebook", ""))
    if not any(n in nb for n in NAMES):
        continue
    if str(d.get("status")) == "withdrawn":
        continue
    rows.append((nb.split("/")[-1], str(d.get("issue")), str(d.get("status")), str(d.get("retry")),
                 str(d.get("attempts")), str(d.get("started", ""))[:19], str(d.get("finished", ""))[:19],
                 str(d.get("last_verdict")), str(d.get("returncode")), str(d.get("elapsed_s"))[:6]))
for r in sorted(rows):
    print("%-58s #%s %-9s retry=%s att=%s start=%s fin=%s verdict=%s rc=%s %ss" % r)
print("--- file d'entree (pending.jsonl) :")
for line in PEND.read_text(encoding="utf-8").splitlines():
    if line.strip():
        q = json.loads(line)
        print("  #%s %s retry=%s" % (q.get("issue"), str(q.get("notebook", q.get("target", ""))).split("/")[-1], q.get("retry")))
