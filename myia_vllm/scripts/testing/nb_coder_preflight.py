"""preflight_lib.py : classify(path) -> (class, flags, info) for one Python page on origin/main (read-only, no model call).
Classes: SAFE (nothing that a strict text-equality gate would catch), SOFT (float-heavy algorithms only), RISK, UNREADABLE.
Flags: RAND, CLOCK, ENV, LIBS, FLOATS, FLOATY; 'neutral' and 'local' are informational."""
import json, re, subprocess

T = "D:/Production/nbcoder/coursia-tapis"
STDLIB = set("""abc array ast asyncio atexit base64 bisect builtins calendar cmath collections contextlib contextvars copy
copyreg csv ctypes dataclasses datetime decimal difflib dis enum fractions functools gc gzip hashlib heapq html http
importlib inspect io itertools json keyword linecache logging math mimetypes multiprocessing numbers operator os pathlib
pickle pprint queue random re resource secrets select shelve shlex shutil signal socket sqlite3 stat statistics string
struct subprocess sys tarfile tempfile textwrap threading time timeit traceback types typing unicodedata urllib uuid
warnings weakref xml xmlrpc zipfile zlib marshal platform getpass glob fnmatch""".split())
NEUTRAL = {"numpy", "matplotlib", "PIL", "seaborn", "IPython"}
RX = {
    "RAND": re.compile(r"(?<![\w.])(random\.(random|randint|randrange|choice|choices|shuffle|sample|uniform|normal|gauss|betavariate|expovariate|seed|Random|random)\b|np\.random|numpy\.random|default_rng|RandomState|\brng\.|(?<![\w.])(rand|randn|randint|choice|shuffle|permutation|normal|uniform|binomial|poisson|exponential|beta|gamma)\()", re.I),
    "CLOCK": re.compile(r"perf_counter|time\.time\(|process_time\(|datetime\.now|date\.today|utcnow|\btimeit\b|%%time|\btime\.sleep|monotonic\("),
    "ENV": re.compile(r"os\.walk|os\.listdir|os\.scandir|glob\.glob|\.glob\(|subprocess|os\.environ|getcwd\(|__file__|platform\.(system|python_version|machine)|sys\.version|socket\.|requests\.(get|post)|urllib\.request|os\.path\.getsize|getsizeof|os\.path\.exists|os\.path\.isfile|\bopen\(|\.read_text\(|\.exists\(\)|shutil\."),
    "FLOATS": re.compile(r"np\.linalg|linalg\.(inv|solve|eig|svd|lstsq|det|qr|norm|pinv|matrix_power)|\.fit\(|\.fit_transform\(|least_squares|minimize\(|newton|brentq|quad\(|odeint|solve_ivp|\.backward\(|optimizer|gradient"),
}
_TREE = None

def tree():
    global _TREE
    if _TREE is None:
        _TREE = set(subprocess.run(["git", "-C", T, "ls-tree", "-r", "-z", "--name-only", "origin/main"], capture_output=True).stdout.decode("utf-8").split("\0"))
    return _TREE

def classify(path, nb=None):
    if nb is None:
        raw = subprocess.run(["git", "-C", T, "show", f"origin/main:{path}"], capture_output=True).stdout
        try:
            nb = json.loads(raw.decode("utf-8"))
        except Exception as e:
            return "UNREADABLE", {"ERR": [str(e)[:80]]}, {}
    code, outs, ncode, nerr = [], [], 0, 0
    for c in nb.get("cells", []):
        s = c.get("source", ""); s = "".join(s) if isinstance(s, list) else s
        if c.get("cell_type") == "code":
            ncode += 1; code.append(s)
        for o in c.get("outputs", []) or []:
            t = o.get("text") or (o.get("data") or {}).get("text/plain") or ""
            t = "".join(t) if isinstance(t, list) else t
            if o.get("output_type") == "error":
                nerr += 1
            outs.append(t)
    src = "\n".join(code); otxt = "\n".join(outs)
    flags = {k: sorted({m.group(0)[:40] for m in rx.finditer(src)}) for k, rx in RX.items()}
    flags = {k: v for k, v in flags.items() if v}
    imps = set()
    for m in re.finditer(r"^[ \t]*from\s+([\w\.]+)\s+import\b", src, re.M):
        imps.add(m.group(1).split(".")[0])
    for m in re.finditer(r"^[ \t]*import\s+([\w\.]+)", src, re.M):
        imps.add(m.group(1).split(".")[0])
    imps = {i for i in imps if i not in STDLIB}
    tr = tree()
    local = sorted(i for i in imps if any(t.endswith("/" + i + ".py") for t in tr))
    eng = sorted(i for i in imps if i not in NEUTRAL and i not in local)
    if eng:
        flags["LIBS"] = eng
    if local:
        flags["local"] = local
    if any(i in NEUTRAL for i in imps):
        flags["neutral"] = sorted(i for i in imps if i in NEUTRAL)
    floats = {m.group(0) for m in re.finditer(r"-?\d+\.\d{6,}", otxt[:40000])}
    if len(floats) >= 8:
        flags["FLOATY"] = [str(len(floats))]
    hard = any(k in flags for k in ("RAND", "CLOCK", "ENV", "LIBS", "ERR"))
    cls = "RISK" if hard else ("SOFT" if "FLOATS" in flags else "SAFE")
    return cls, flags, {"code_cells": ncode, "errors": nerr, "out_chars": len(otxt), "kernel": (nb.get("metadata", {}).get("kernelspec") or {}).get("name")}
