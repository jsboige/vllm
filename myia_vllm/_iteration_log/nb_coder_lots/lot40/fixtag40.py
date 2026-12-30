import pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot40_3012") / (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else "draft")
TAG = "Grain: MED/notebook-rust -- lane myia-ai-01:vllm -- prev: MED/notebook-rust #35520"
for p in sorted(ROOT.glob("*.md")):
    t = p.read_text(encoding="utf-8")
    lines = t.split("\n")
    assert lines[1].startswith("Grain: "), (p.name, lines[1][:60])
    lines[1] = TAG
    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(p.name, "tag fixed")
