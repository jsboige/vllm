import json, io, os, glob, sys, datetime, re

LIVE = r"D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/runs"
issue = sys.argv[1] if len(sys.argv) > 1 else "36499"
names = sys.argv[2:] or []

for d in sorted(glob.glob(os.path.join(LIVE, "issue-" + issue + "-*")), key=os.path.getmtime, reverse=True):
    log = os.path.join(d, "driver.log")
    if not os.path.exists(log):
        continue
    raw = io.open(log, encoding="utf-8", errors="replace").read()
    m = re.findall(r'([A-Za-z0-9_.\-]+\.ipynb)', raw)
    nb = m[-1] if m else "?"
    verdicts = re.findall(r'"verdict":\s*"([^"]+)"', raw)
    if names and not any(n.lower() in nb.lower() for n in names):
        continue
    print(datetime.datetime.fromtimestamp(os.path.getmtime(d), datetime.UTC).strftime("%H:%M:%SZ"),
          os.path.basename(d), nb.split("/")[-1][:46], "|", verdicts[-1] if verdicts else "(none)")
    if len(verdicts) > 1:
        print("      earlier:", verdicts[:3])
