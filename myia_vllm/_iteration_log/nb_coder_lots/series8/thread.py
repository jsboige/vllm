"""Lot-issue threads: last comments + every comment naming the pages of a planned series (verbatim snippets)."""
import json, re, sys
files = sys.argv[1].split(",")
names = [n.lower() for n in sys.argv[2].split(",")]
for f in files:
    cs = json.load(open(f, encoding="utf-8"))
    print(f"== {f}: {len(cs)} comments, last at {cs[-1]['created_at']} by {cs[-1]['user']['login']}")
    for c in cs[-5:]:
        b = re.sub(r"\s+", " ", c["body"])
        print(f"  [{c['created_at']}] {c['user']['login']}: {b[:260]}")
    for c in cs:
        low = c["body"].lower()
        hit = [n for n in names if n in low]
        if hit:
            b = re.sub(r"[ \t]+", " ", c["body"])
            for n in hit:
                for m in list(re.finditer(re.escape(n), b.lower()))[:2]:
                    a = max(0, m.start() - 160); z = min(len(b), m.end() + 320)
                    print(f"  -- [{c['created_at']}] {c['user']['login']} / {n}: …{b[a:z].strip()}…".replace("\n", " ⏎ "))
