"""refused_detail -- lecture seule : le détail du refus de deux grains (refused-target-unresolved)."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json")
st = json.loads(LIVE.read_text(encoding="utf-8"))
for key, d in st["grains"].items():
    nb = str(d.get("notebook", ""))
    if not ("RAG-04b" in nb or "Infer-07b" in nb and str(d.get("issue")) == "36458"):
        continue
    if str(d.get("retry")) != "3":
        continue
    print("==", key)
    for k, v in d.items():
        if k in ("notebook", "issue", "status", "retry", "attempts", "run_dir", "worktree", "branch",
                 "last_verdict", "started", "finished", "detail", "last_detail", "verdict_detail",
                 "reason", "stage0", "preflight", "queue_line", "sha", "line_sha", "spec_comment",
                 "spec_id", "spec_sha", "run", "log", "driver_log"):
            print("  %-14s %s" % (k, str(v)[:600]))
    print("  keys:", ", ".join(sorted(d.keys())))
