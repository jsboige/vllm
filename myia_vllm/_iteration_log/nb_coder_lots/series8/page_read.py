"""page_read.py <notebook.ipynb>... : a compact digest of a page, for a reader that must judge portability.
Per cell: index, type, source (truncated), and the length of the printed output."""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 14
for p in sys.argv[2:] if len(sys.argv) > 2 else sys.argv[1:]:
    nb = json.load(open(p, encoding="utf-8"))
    print("=" * 100)
    print(p, "| cells", len(nb["cells"]))
    for i, c in enumerate(nb["cells"]):
        s = "".join(c["source"]).split("\n")
        out = ""
        for o in c.get("outputs", []):
            t = o.get("text") or ("".join(o.get("data", {}).get("text/plain", "")) if isinstance(o.get("data"), dict) else "")
            out += t if isinstance(t, str) else str(t)
        print(f"--- cell {i} [{c['cell_type']}] {len(s)} lines, output {len(out)} chars")
        for l in s[:N]:
            print("   ", l[:220])
        if len(s) > N:
            print(f"    … (+{len(s) - N} lines)")
        if out:
            print("    OUT:", re.sub(r"\s+", " ", out)[:600])
