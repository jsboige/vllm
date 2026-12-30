"""preflight30.py --prefix <folder> [--prefix ...] [--all-list <file>] [--json out.json] [--max N]
Conformance pre-flight of Rust-twin candidates, read-only, no model call.

A page is a candidate when its `-Python.ipynb` is on origin/main, has no `-Rust.ipynb` sibling on origin/main,
and is not known to the belt. Each candidate is read from the git tree (never a worktree) and flagged for what
makes the strict `rust-conformance` gate fail when the spec declares no tolerance row:
  RAND   random draws (two generators never draw the same series)
  CLOCK  wall-clock durations
  ENV    counts or reads that depend on the machine, the checkout or the network
  LIBS   an import that is not the Python standard library (a Rust port of the standard library alone cannot follow)
  FLOATS linear algebra, fitting, optimisation, integration (last digits differ between two implementations)
"""
import json, re, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
T = "D:/Production/nbcoder/coursia-tapis"
B = "D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/"
args = sys.argv[1:]
prefixes = [args[i + 1] for i, a in enumerate(args) if a == "--prefix"]
jout = args[args.index("--json") + 1] if "--json" in args else "D:/vllm/.tmp/cyc30a/preflight30.json"
cap = int(args[args.index("--max") + 1]) if "--max" in args else 10 ** 9

def git(*a):
    return subprocess.run(["git", "-C", T, *a], capture_output=True).stdout

tree = git("ls-tree", "-r", "-z", "--name-only", "origin/main").decode("utf-8").split("\0")
treeset = set(tree)
st = json.load(open(B + "live/state.json", encoding="utf-8"))["grains"]
known = {g["source_nb"] for g in st.values() if g.get("source_nb")} | {g["notebook"] for g in st.values()}
knownrust = {n for n in known if n.endswith("-Rust.ipynb")}
known = known | {n.replace("-Rust.ipynb", "-Python.ipynb") for n in knownrust}
cands = [p for p in tree if p.endswith("-Python.ipynb") and any(p.startswith(x) for x in prefixes)
         and (p[:-len("-Python.ipynb")] + "-Rust.ipynb") not in treeset and p not in known]

NEUTRAL = {"numpy", "matplotlib", "PIL", "Pillow", "seaborn", "IPython"}
ENGINE = {"torch", "tensorflow", "jax", "sklearn", "scikit_learn", "ortools", "z3", "pulp", "networkx", "pandas",
          "statsmodels", "sympy", "numba", "cvxpy", "xgboost", "lightgbm", "nltk", "spacy", "clips", "pysat",
          "argumentation_lib", "jpype", "cv2", "librosa", "astropy", "Bio", "plotly", "bokeh", "duckdb",
          "sqlite3", "pydantic", "langchain", "openai", "anthropic", "transformers", "faiss", "gensim", "nltk",
          "igraph", "pygraphviz", "graphviz", "fast_downward_backend", "boucle_revisable", "fallacy_rules",
          "gurobipy", "cplex", "pyscipopt", "pysat_exact", "dd", "abz", "clarabel", "osqp", "ecos", "scs",
          "web3", "eth_account", "brownie", "ipfsapi", "tweepy", "requests", "PIL", "cv2"}
STDLIB = set("""abc array ast asyncio atexit base64 bisect builtins calendar cmath collections contextlib contextvars copy
copyreg csv ctypes dataclasses datetime decimal difflib dis enum fractions functools gc gzip hashlib heapq html http
importlib inspect io itertools json keyword linecache logging math mimetypes multiprocessing numbers operator os pathlib
pickle pprint queue random re resource secrets select shelve shlex shutil signal socket sqlite3 stat statistics string
struct subprocess sys tarfile tempfile textwrap threading time timeit traceback types typing unicodedata urllib uuid
warnings weakref xml xmlrpc zipfile zlib marshal platform getpass glob fnmatch""".split())
RX = {
    "RAND": re.compile(r"(?<![\w.])(random\.(random|randint|randrange|choice|choices|shuffle|sample|uniform|normal|gauss|gauss|betavariate|expovariate|seed|Random|random)\b|np\.random|numpy\.random|default_rng|RandomState|\brng\.|(?<![\w.])(rand|randn|randint|choice|shuffle|permutation|normal|uniform|binomial|poisson|exponential|beta|gamma)\()", re.I),
    "CLOCK": re.compile(r"perf_counter|time\.time\(|process_time\(|datetime\.now|date\.today|utcnow|\btimeit\b|%%time|\btime\.sleep|monotonic\("),
    "ENV": re.compile(r"os\.walk|os\.listdir|os\.scandir|glob\.glob|\.glob\(|subprocess|os\.environ|getcwd\(|__file__|platform\.(system|python_version|machine)|sys\.version|socket\.|requests\.(get|post)|urllib\.request|os\.path\.getsize|getsizeof|os\.path\.exists|os\.path\.isfile|\bopen\(|\.read_text\(|\.exists\(\)|shutil\."),
    "FLOATS": re.compile(r"np\.linalg|linalg\.(inv|solve|eig|svd|lstsq|det|qr|norm|pinv|matrix_power)|scipy\.(linalg|optimize|integrate|interpolate|stats|sparse|signal|ndimage)|\.fit\(|\.fit_transform\(|least_squares|minimize\(|newton|brentq|quad\(|odeint|solve_ivp|\.backward\(|optimizer|gradient"),
}
rows = []
for p in cands[:cap]:
    raw = git("show", f"origin/main:{p}")
    try:
        nb = json.loads(raw.decode("utf-8"))
    except Exception as e:
        rows.append({"path": p, "class": "UNREADABLE", "flags": {"ERR": [str(e)[:80]]}, "imports": []}); continue
    code, outs, ncode, nerr = [], [], 0, 0
    for c in nb.get("cells", []):
        s = c.get("source", "")
        s = "".join(s) if isinstance(s, list) else s
        if c.get("cell_type") == "code":
            ncode += 1; code.append(s)
        for o in c.get("outputs", []) or []:
            txt = o.get("text") or (o.get("data") or {}).get("text/plain") or ""
            txt = "".join(txt) if isinstance(txt, list) else txt
            if o.get("output_type") == "error":
                nerr += 1
            outs.append(txt)
    src = "\n".join(code); otxt = "\n".join(outs)
    flags = {k: sorted({m.group(0)[:40] for m in rx.finditer(src)}) for k, rx in RX.items()}
    flags = {k: v for k, v in flags.items() if v}
    imps = set()
    for m in re.finditer(r"^[ \t]*from\s+([\w\.]+)\s+import\b", src, re.M):
        imps.add(m.group(1).split(".")[0])
    for m in re.finditer(r"^[ \t]*import\s+([\w\.]+)", src, re.M):
        imps.add(m.group(1).split(".")[0])
    imps = {i for i in imps if i not in STDLIB}  # engines and neutral libraries only
    local = sorted(i for i in imps if any(t.endswith("/" + i + ".py") for t in treeset))  # helper modules of the series
    if imps:
        eng = sorted(i for i in imps if i not in NEUTRAL and i not in local)  # default-deny: anything outside the stdlib and the neutral set
        if eng:
            flags["LIBS"] = eng
        neut = sorted(i for i in imps if i in NEUTRAL)
        if neut:
            flags["neutral"] = neut
        if local:
            flags["local"] = local
    floats = {m.group(0) for m in re.finditer(r"-?\d+\.\d{6,}", otxt[:40000])}
    if len(floats) >= 8:
        flags["FLOATY"] = [str(len(floats))]
    out_clock = sorted({m.group(0)[:24] for m in re.finditer(r"\b\d+(?:[.,]\d+)?\s*(?:ms|s|moy|sec|secondes?)\b[^\n]{0,12}", otxt[:20000]) if re.search(r"temps|dur[ée]e|elapsed|time|secondes|moy", otxt[max(0, m.start() - 40):m.end() + 10], re.I)})[:4]
    hard = any(k in flags for k in ("RAND", "CLOCK", "ENV", "LIBS", "ERR"))
    cls = "RISK" if hard else ("SOFT" if "FLOATS" in flags else "SAFE")
    rows.append({"path": p, "class": cls, "flags": flags, "code_cells": ncode, "errors": nerr,
                 "out_chars": len(otxt), "out_clock": out_clock, "blob_len": len(raw)})
json.dump(rows, open(jout, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
order = {"SAFE": 0, "SOFT": 1, "RISK": 2, "UNREADABLE": 3}
rows.sort(key=lambda r: (order[r["class"]], len(r["flags"]), r["path"]))
print(f"candidates {len(rows)} (of {len(cands)}) under {prefixes}")
from collections import Counter
print(dict(Counter(r["class"] for r in rows)))
for r in rows:
    f = r["flags"]
    print(f"{r['class']:6} {r['path'].split('/')[-1]:46} c={r.get('code_cells','?'):>2} err={r.get('errors','?')} out={r.get('out_chars','?'):>6} "
          + ",".join(k for k in ("RAND", "CLOCK", "ENV", "FLOATS", "LIBS", "FLOATY", "ERR") if k in f))
