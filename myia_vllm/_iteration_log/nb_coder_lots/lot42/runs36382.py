"""Etat du lot C# n°42 (issue #36382) sur le tapis : grains dans live/state.json et dossiers de run. Lecture seule."""
import json
import pathlib
import sys

ISSUE = int(sys.argv[1]) if len(sys.argv) > 1 else 36382
LIVE = pathlib.Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live")
st = json.loads((LIVE / "state.json").read_text(encoding="utf-8"))


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if str(ISSUE) in str(k):
                yield path + "/" + str(k), v
            else:
                yield from walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + "[%d]" % i)


n = 0
for p, v in walk(st):
    n += 1
    keys = ("notebook", "status", "attempts", "retry", "started", "not_before")
    short = {k: (v.get(k) if isinstance(v, dict) else None) for k in keys}
    print(short, "| run:", str(v.get("driver_log", "")).split("\\")[-2] if isinstance(v, dict) and v.get("driver_log") else "-")
print("entries mentioning %d: %d | state updated %s" % (ISSUE, n, st.get("updated")))
print("--- run dirs ---")
for d in sorted(LIVE.glob("runs/issue-%d-*" % ISSUE)):
    files = sorted(x.name for x in d.iterdir())
    print(d.name, "|", len(files), "files |", ", ".join(files)[:300])
