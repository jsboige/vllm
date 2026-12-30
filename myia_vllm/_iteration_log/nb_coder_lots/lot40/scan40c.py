"""scan40c.py : static flags for an explicit list of pages (one base path per line, without the -Python suffix)."""
import json, re, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
STD = set(getattr(sys, "stdlib_module_names", ())) | {"__future__"}
IMP = re.compile(r"^\s*(?:from\s+([\w\.]+)\s+import|import\s+([\w\.,\s]+))", re.M)
FLAGS = [
    ("alea", r"\brandom\b|default_rng|np\.random|\.seed\(|\.choice\(|\.shuffle\(|\.randint\(|\.uniform\(|\.sample\(|\.random\(|\.normal\(|\.rand\("),
    ("fig", r"matplotlib|\bplt\.|savefig|seaborn|\bsns\.|\bfigure\(|imshow"),
    ("time", r"\btime\.|perf_counter|datetime\.now|timeit|\bsleep\(|date\.today|utcnow"),
    ("file", r"\bopen\(|read_csv|read_text|read_json|\bglob\b|listdir|\b__file__\b|Path\(|\.exists\(\)"),
    ("subproc", r"subprocess|os\.system|os\.popen"),
    ("input", r"\binput\(|getpass"),
    ("net", r"\brequests\b|urllib|http[s]?://|socket|boto3|huggingface|openai|anthropic|\badk\b|langchain|langgraph"),
    ("jupy", r"\bdisplay\(|IPython|widgets|%matplotlib|%%|!pip|\basyncio\.run|await |threading|multiprocessing"),
]
tree = set(git("ls-tree", "-r", "--name-only", "origin/main").splitlines())
for b in [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]:
    b = "MyIA.AI.Notebooks/" + b
    p = b + "-Python.ipynb"
    if p not in tree:
        print(f"{b.replace('MyIA.AI.Notebooks/', '')} | ABSENT de origin/main"); continue
    nb = json.loads(git("show", f"origin/main:{p}"))
    cells = nb.get("cells", [])
    code = [c for c in cells if c.get("cell_type") == "code"]
    src = "\n".join("".join(c.get("source", [])) for c in code)
    mods = set()
    for m in IMP.finditer(src):
        for g in m.groups():
            if g:
                for x in g.split(","):
                    x = x.strip().split(" as ")[0].split(".")[0]
                    if x:
                        mods.add(x)
    third = sorted(m for m in mods if m not in STD)
    flags = {k: len(re.findall(v, src)) for k, v in FLAGS}
    printed = 0; nlines = 0; figs = []; errs = 0
    for i, c in enumerate(cells):
        if c.get("cell_type") != "code":
            continue
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                t = t if isinstance(t, list) else [t]
                for x in t:
                    printed += len(x); nlines += 1
            elif o.get("output_type") in ("display_data", "execute_result"):
                d = o.get("data") or {}
                if "image/png" in d or "image/svg+xml" in d:
                    figs.append(i)
                elif "text/plain" in d:
                    t = d["text/plain"]
                    t = t if isinstance(t, list) else [t]
                    printed += sum(len(x) for x in t); nlines += len(t)
            elif o.get("output_type") == "error":
                errs += 1
    fl_s = " ".join(f"{k}={v}" for k, v in flags.items() if v) or "-"
    print(f"{b.replace('MyIA.AI.Notebooks/', '')} | code={len(code)} out={printed}c/{nlines}l figs={figs} err={errs} "
          f"| rust={b + '-Rust.ipynb' in tree} csharp={b + '-CSharp.ipynb' in tree} | {fl_s} | tiers={third}")
