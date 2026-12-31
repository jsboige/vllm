"""lot43_scan16e.py -- structure of GameTheory-16e: per cell, type, size, flags (http, rng, file, sleep, subprocess)."""
import io, re, sys
sys.stdout.reconfigure(encoding="utf-8")
t = io.open("D:/vllm/.tmp/cyc2347/lot40/lot43_16e.txt", encoding="utf-8").read()
blocks = re.split(r"\n={78}\nCELL (\d+) \[(\w+)\]\n={78}\n", t)
# blocks: ['', idx, type, body, idx, type, body, ...]
flags = {
    "http": re.compile(r"\b(requests|urllib|httpx|http\.client|openai|OpenAI|socket)\b"),
    "rng": re.compile(r"(random\.Random\(|default_rng\(|np\.random|random\.seed\(|random\.choice)"),
    "file": re.compile(r"(open\(|read_text|Path\(|glob\(|\.csv|\.json\b|savefig)"),
    "sleep": re.compile(r"time\.sleep"),
    "proc": re.compile(r"(subprocess|os\.system|!pip|%pip)"),
    "net": re.compile(r"(localhost|127\.0\.0\.1|:5002|:5003|api_key|API_KEY)"),
}
heads = []
for i in range(1, len(blocks), 3):
    idx, typ, body = int(blocks[i]), blocks[i + 1], blocks[i + 2]
    src, _, out = body.partition("\n" + "-" * 30 + " OUTPUTS")
    fl = [k for k, r in flags.items() if r.search(src)]
    title = ""
    if typ == "markdown":
        m = re.search(r"^#{1,3} (.+)$", src, flags=re.M)
        title = m.group(1)[:90] if m else src.strip().splitlines()[0][:90] if src.strip() else ""
    nout = out.count("[stream") + out.count("[execute_result]") + out.count("[display_data]")
    print("%2d %-8s src=%5d out_blocks=%d flags=%-18s %s" % (idx, typ, len(src), nout, ",".join(fl), title))
print("total chars", len(t))
