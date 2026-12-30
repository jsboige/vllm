"""vsum.py <run folder>... : compact summary of the latest verify-<n>.json of each run folder (read-only)."""
import json, sys, glob, os, re
sys.stdout.reconfigure(encoding="utf-8")
def txt(v, n=240):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[:n] + " …"
for d in sys.argv[1:]:
    vs = [p for p in glob.glob(d + "/verify-*.json") if not re.search(r"\.pre\d{8}T\d{6}Z\.json$", p)]
    for p in sorted(vs, key=os.path.getmtime)[-1:]:
        j = json.load(open(p, encoding="utf-8"))
        print("=" * 100)
        print(os.path.basename(d), os.path.basename(p), "mtime", __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime(os.path.getmtime(p))))
        for k, v in j.items():
            if not isinstance(v, (dict, list)):
                print(f"  {k} = {txt(str(v), 200)}")
        for k in ("answer", "gates", "critic"):
            v = j.get(k)
            if isinstance(v, dict):
                print(f"--- {k} keys: {sorted(v.keys())[:30]}")
                for a, b in v.items():
                    if isinstance(b, (str, int, float, bool)) or b is None:
                        print(f"    .{a} = {txt(str(b), 220)}")
                    elif isinstance(b, list):
                        print(f"    .{a} = list({len(b)})")
                    elif isinstance(b, dict):
                        print(f"    .{a} = dict({len(b)}) {txt(b, 260)}")
            elif isinstance(v, list):
                print(f"--- {k}: list({len(v)}) {txt(v, 300)}")
