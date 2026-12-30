"""attempts.py <issue>... : status, attempts and verdict of grains, matched on their `issue` field (read-only)."""
import json, sys
sys.stdout.reconfigure(encoding="utf-8")
g = json.load(open("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/state.json", encoding="utf-8"))["grains"]
for n in sys.argv[1:]:
    for k, v in g.items():
        if str(v.get("issue")) == str(n):
            print(n, "| status", v.get("status"), "| attempts", v.get("attempts"), "| last_verdict", v.get("last_verdict"),
                  "| finished", v.get("finished"), "| started", v.get("started"), "| elapsed_s", v.get("elapsed_s"),
                  "|", k.split("/")[-1])
