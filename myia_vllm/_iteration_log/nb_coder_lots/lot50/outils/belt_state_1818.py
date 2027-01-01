"""belt_state — lecture seule de l'etat vivant du tapis et de la file d'entree (scratch de cycle)."""
import collections
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
PEND = Path("D:/vllm/.tmp/nbcoder/feeder/pending.jsonl")
st = json.loads(LIVE.read_text(encoding="utf-8"))
print("state.json : age %.0f s | cles : %s" % (time.time() - LIVE.stat().st_mtime, ", ".join(sorted(st.keys()))[:300]))
g = st.get("grains") or st.get("issues") or {}
items = list(g.items()) if isinstance(g, dict) else [(str(i), x) for i, x in enumerate(g)]
by = collections.Counter()
rows = []
for key, d in items:
    if not isinstance(d, dict):
        continue
    status = str(d.get("status"))
    by[status] += 1
    if status in ("done", "delivered", "withdrawn", "closed"):
        continue
    scal = {k: (str(v)[:70] if not isinstance(v, (dict, list)) else "<%s>" % type(v).__name__)
            for k, v in d.items()}
    rows.append((key, scal))
print("statuts :", dict(by))
if items and isinstance(items[0][1], dict):
    print("champs d'un grain :", sorted(items[0][1].keys()))
for key, scal in rows:
    print("-", key, json.dumps(scal, ensure_ascii=False)[:900])
n = 0
kinds = collections.Counter()
if PEND.exists():
    for line in PEND.read_text(encoding="utf-8").splitlines():
        if line.strip():
            n += 1
            try:
                q = json.loads(line)
                kinds[str(q.get("status", q.get("kind", "?")))] += 1
            except Exception as e:  # noqa: BLE001
                kinds["<illisible>"] += 1
print("pending.jsonl : %d ligne(s) | %s | age %.0f s" % (n, dict(kinds), time.time() - PEND.stat().st_mtime if PEND.exists() else -1))
