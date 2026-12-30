"""facts8.py : what the three Rust pages of series 8 contain, what their conformance entries compare, what the critic noted (read-only)."""
import json, re, sys, glob, os
sys.stdout.reconfigure(encoding="utf-8")
W = "D:/vllm/.tmp/grp_s8_3012/"
R = "D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/live/runs/"
PAGES = [("ICT-10-FreeEnergySurprise", "MyIA.AI.Notebooks/IIT/ICT-Series/ICT-10-FreeEnergySurprise", "ict-10-freeenergysurprise", R + "issue-35258-307935a1/verify-35258.json"),
         ("ICT-15b-EnjeuBattery-Raffinement", "MyIA.AI.Notebooks/IIT/ICT-Series/ICT-15b-EnjeuBattery-Raffinement", "ict-15b-enjeubattery-raffinement", R + "issue-35257-7d2fed7c/verify-35257.json"),
         ("ICT-15l-IndependanceGenerateur", "MyIA.AI.Notebooks/IIT/ICT-Series/ICT-11-Capstone-PhiFK/ICT-15l-IndependanceGenerateur", "ict-15l-independancegenerateur", R + "issue-35257-233c6524/verify-35257.json")]
def one(s, n):
    s = re.sub(r"\s+", " ", s if isinstance(s, str) else json.dumps(s, ensure_ascii=False))
    return s if len(s) <= n else s[:n] + " …"
for name, base, slug, vp in PAGES:
    nb = json.load(open(W + base + "-Rust.ipynb", encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    svg = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "<svg" in "".join(c["source"])]
    todo = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "TODO" in "".join(c["source"])]
    deps = sorted({m.group(0) for c in code for m in re.finditer(r":dep [^\n]{0,90}", "".join(c["source"]))})
    print(f"== {name}-Rust: cells {len(nb['cells'])} (code {len(code)}), svg cells {svg}, cells with TODO {todo}, println {sum(''.join(c['source']).count('println!') for c in code)}")
    print("   deps:", [d[:110] for d in deps])
    y = open(W + f"scripts/notebook_tools/rust_conformance.d/{slug}.yaml", encoding="utf-8").read()
    heads = [l for l in y.split("\n") if re.match(r"^[a-z_]+:", l)]
    print("   conformance yaml:", len(y.split("\n")), "lines; top keys:", [h[:60] for h in heads][:14])
    cells = re.findall(r"^\s*-?\s*cell:\s*(\S+)", y, re.M)
    print("   cells named in the entry:", cells[:40])
    v = json.load(open(vp, encoding="utf-8"))
    a = v.get("answer", {})
    for f in a.get("findings", []):
        if isinstance(f, dict):
            print("   finding:", one({k: f[k] for k in list(f)[:6]}, 520))
        else:
            print("   finding:", one(f, 420))
