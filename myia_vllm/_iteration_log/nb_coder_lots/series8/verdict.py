"""verdict.py <issue> [--all] : read-only compact dump of the latest verdict of a grain.

Prints the verdict's scalar header, then every finding with its severity, cell, and text fields
(truncated). `--all` prints every pre-verdict of the run folder too, one line each.
"""
import json, sys, glob, os, re
sys.stdout.reconfigure(encoding="utf-8")
R = "D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/runs/"
TRUNC = 700

def txt(v, n=TRUNC):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= n else s[:n] + " …"

def dump(path, full=True):
    d = json.load(open(path, encoding="utf-8"))
    print("=" * 110)
    print(os.path.basename(path), "| keys:", sorted(k for k in d.keys()))
    for k, v in d.items():
        if not isinstance(v, (dict, list)):
            print(f"  {k} = {txt(str(v), 300)}")
        elif isinstance(v, list) and not v:
            print(f"  {k} = []")
    if not full:
        return
    for k, v in d.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            print(f"--- {k} ({len(v)})")
            for i, f in enumerate(v):
                if not isinstance(f, dict):
                    print("   ", txt(f, 300)); continue
                head = " | ".join(f"{a}={txt(str(f.get(a)), 90)}" for a in ("id", "severity", "kind", "type", "status", "cell", "cell_index", "title", "summary") if a in f)
                print(f"  [{i}] {head}")
                for a, b in f.items():
                    if a in ("id", "severity", "kind", "type", "status", "cell", "cell_index", "title", "summary"):
                        continue
                    print(f"       .{a}: {txt(b)}")
        elif isinstance(v, dict) and v:
            print(f"--- {k} (dict, {len(v)} keys)")
            for a, b in list(v.items())[:12]:
                print(f"       .{a}: {txt(b, 400)}")

issue = sys.argv[1]
pre = "--all" in sys.argv
folders = sorted(glob.glob(R + f"issue-{issue}-*"), key=os.path.getmtime)
for fo in folders:
    final = os.path.join(fo, f"verify-{issue}.json")
    pres = sorted(glob.glob(os.path.join(fo, f"verify-{issue}.pre*Z.json")))
    if pre:
        for p in pres:
            print(f"pre: {os.path.basename(p)}  mtime={os.path.getmtime(p):.0f}")
    if os.path.exists(final):
        dump(final, full=not pre)
        print("pre-verdicts in this folder:", [os.path.basename(p) for p in pres])
    else:
        print("no final verdict in", fo, "| files:", sorted(os.listdir(fo))[:30])
