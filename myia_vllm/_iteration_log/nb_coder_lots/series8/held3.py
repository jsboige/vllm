"""Held grains for a series PR: path, status, branch, head, issue (from live/state.json)."""
import json, sys, os
B = "D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise"
st = json.load(open(B + "/live/state.json", encoding="utf-8"))
gr = st.get("grains", st)
keys = sys.argv[1:]
rows = []
for path, g in gr.items():
    if not isinstance(g, dict):
        continue
    low = path.lower()
    if any(k in low for k in keys):
        rows.append((path, g))
print("entries", len(gr), "matched", len(rows))
for path, g in sorted(rows):
    keep = {k: g.get(k) for k in ("status", "issue", "attempts", "branch", "held_branch", "head", "verdict", "held_reason", "finished", "updated") if k in g}
    print(path)
    print("   ", json.dumps(keep, ensure_ascii=False)[:420])
