import json, io, os, glob, sys

LIVE = r"D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live"
state = json.load(io.open(os.path.join(LIVE, "state.json"), encoding="utf-8"))
grains = state["grains"]
needle = sys.argv[1].lower()
for key, g in grains.items():
    if needle not in key.lower():
        continue
    log = g.get("driver_log") or ""
    d = os.path.dirname(log)
    print("==", key.split(":", 1)[1], "|", g.get("status"), "| retry", g.get("retry"), "|", d)
    for f in sorted(os.listdir(d)):
        if f.startswith("prior-") and not f.endswith(".pre" + "20270101T000000Z.json"):
            pass
    priors = [f for f in sorted(os.listdir(d)) if f.startswith("prior-")]
    for f in priors[-1:]:
        rec = json.load(io.open(os.path.join(d, f), encoding="utf-8"))
        print("   prior file:", f, "keys:", sorted(rec.keys())[:12])
        findings = rec.get("findings") or rec.get("constats") or []
        print("   findings:", len(findings))
        for fi in findings[:8]:
            if isinstance(fi, dict):
                print("   -", fi.get("severity"), fi.get("cell"), "|",
                      str(fi.get("text") or fi.get("detail") or fi.get("message"))[:300])
    traces = [f for f in sorted(os.listdir(d)) if f.endswith(".json") and "prior" not in f and "verify" not in f and "facts" not in f]
    for f in traces[-1:]:
        try:
            rec = json.load(io.open(os.path.join(d, f), encoding="utf-8"))
        except Exception as e:
            print("   trace unreadable:", e); continue
        print("   trace:", f, "verdict:", rec.get("verdict"), "| keys:", sorted(rec.keys())[:14])
