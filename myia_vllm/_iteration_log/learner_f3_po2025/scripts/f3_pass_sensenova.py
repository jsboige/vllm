# -*- coding: utf-8 -*-
"""F3 « prediction of execution », pass 2 — learner n° 3: SenseNova-Loop-9B (jsboige/vllm #1030).

Notebook: ``MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb`` (jsboige/CoursIA),
git blob ``504337b6514e84fd346f34dd003208991126718c`` — the blob of pass 1 (po-2028, 29/12).

The rule is ``../PREREGISTRATION-F3-PASS2-SENSENOVA.md``, committed and posted before the first call.

The five prompts are those of pass 2 (po-2026), so that a third engine reads the same questions under the
same rule. The prompt builder (``cell_text``, ``render``, ``DEFAULT_STYLE``, ``QUESTION``) and the scoring
(``norm`` to ``score``) are copied from ``myia_vllm/_iteration_log/learner_f3_po2026/scripts/f3_pass2.py``
(PR #1061, head ``36a09ae28e``). ``prompts`` refuses to go on when one rendered prompt differs from the
five sha256 that po-2026 pinned.

Only ``play`` calls a model.  Standard library only, except ``nbformat``/``nbclient`` for the oracle
(one fresh kernel per run).  The engine key is read in process from the container's environment and is
never printed.

    python -I f3_pass_sensenova.py selftest                                  # scoring, payloads; no call
    python -I f3_pass_sensenova.py oracle   --nb <notebook.ipynb> --commit <CoursIA commit of the folder> \
                                            --out <oracle.json> [--reference-oracle <oracle of po-2026>]
    python -I f3_pass_sensenova.py prompts  --nb <notebook.ipynb> --oracle <oracle.json> \
                                            --out <prompts.sha256> --outdir <prompts folder>
    python -I f3_pass_sensenova.py play     --nb <notebook.ipynb> --oracle <oracle.json> \
                                            --prompts <prompts.sha256> --arm <arm name> [--cells 30] \
                                            --out <records.jsonl>
    python -I f3_pass_sensenova.py report   <records.jsonl> [<records.jsonl> ...] [--json <summary.json>]
"""
import argparse
import ctypes
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

NB_BLOB = "504337b6514e84fd346f34dd003208991126718c"
NB_PATH = "MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb"
LAST = 30  # last cell the oracle executes: the last candidate of pass 1
K = 5
VOLATILE = ("time.perf_counter", "time.time", "time.process_time", "random", "datetime")
QUESTION = (
    "Voici un carnet Jupyter. On va l'exécuter depuis le début dans un noyau neuf. "
    "Quelle est la sortie console exacte de la cellule {n} ? Réponds uniquement par cette sortie."
)

# ---- the seat's engine --------------------------------------------------------

URL = "http://127.0.0.1:5003"
MODEL = "sensenova-9b"  # the name the engine serves
KEY_CONTAINER = "myia_vllm-mini-sensenova-9b:VLLM_API_KEY"  # NAME:VARIABLE, read in process, never printed
ARMS = {
    "sensenova-free": {
        "learner": "sensenova-loop-9b",
        "max_tokens": 4096,  # a higher cap, as asked for pass 2 (pass 1: 300)
        "enable_thinking": None,  # thinking as served
    },
    "sensenova-off": {
        "learner": "sensenova-loop-9b",
        "max_tokens": 300,  # the budget of pass 1
        "enable_thinking": False,
    },
}
WALL_BUDGET_S = {"sensenova-free": 1500, "sensenova-off": 600}  # an arm stops before the call that would exceed it
CALL_TIMEOUT_S = 900
CELL_TIMEOUT_S = 600
NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# ---- stop conditions of the seat (Windows memory counters) --------------------

AVAIL_START_GIB = 4.0  # below, before the first call: the arm is deferred, no call
AVAIL_FLOOR_GIB = 1.5  # below, before a call: the arm stops, the records already written stay
COMMIT_MAX_PCT = 90.0  # above, before a call: the arm stops, the records already written stay

# ---- the prompts of pass 2, pinned by po-2026 (PR #1061, head 36a09ae28e) -------

PO2026_HEAD = "36a09ae28ea6afcefe9ad5d2f1cbab05552f4959"
PO2026_PINS = {  # cell_index: (sha256 of the prompt in utf-8, chars)
    2: ("b2678043203d8d1dbf320b0a1089a9bca938aac93d44e6877d541afdcfcd1383", 1311),
    4: ("fcab9996a640668b5515a456b4aafc18bf7f81c3c52a950a64f16b71895c49b2", 1992),
    6: ("8e14604daf1bf165c404dfc078460d94cdc75799955d7112b33e91fbc824c757", 6138),
    13: ("fd0fb70ff3336a258c24f47253c4e490eb4c05989c7701502fe0116b554da118", 13590),
    30: ("2872b6dc0dea09c8173586bff31145ffbb8bde89e237860502c28963604373c9", 34611),
}
# rendering style of the prompt: (markdown/raw cells, code cells, joiner, question joiner)
DEFAULT_STYLE = {"md": "asis", "code": "py", "join": "\n\n", "qjoin": "\n\n"}
ENV_DEPENDENT = (4,)  # declared before the calls: the listing of Puzzles/ is not readable in the notebook

FENCE = re.compile(r"\A\s*```[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)\r?\n```\s*\Z", re.S)
BUSY = re.compile(r"^vllm:num_requests_(?:running|waiting)\{[^}]*\} ([0-9.e+]+)$", re.M)


def now():
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha256_file(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def blob_sha(data):
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def mem():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {
        "avail_gib": m.ullAvailPhys / 2**30,
        "commit_pct": 100.0 * (m.ullTotalPageFile - m.ullAvailPageFile) / m.ullTotalPageFile,
    }


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.min_avail, self.max_commit, self.n = None, None, 0

    def run(self):
        while not self.stop.is_set():
            r = mem()
            self.min_avail = r["avail_gib"] if self.min_avail is None else min(self.min_avail, r["avail_gib"])
            self.max_commit = r["commit_pct"] if self.max_commit is None else max(self.max_commit, r["commit_pct"])
            self.n += 1
            self.stop.wait(0.5)


# ---- notebook reading -------------------------------------------------------


def src_of(cell):
    src = cell.get("source") or ""
    return "".join(src) if isinstance(src, list) else src


def stdout_of(outputs):
    parts = []
    for o in outputs or []:
        if o.get("output_type") == "stream" and o.get("name") == "stdout":
            t = o.get("text") or ""
            parts.append("".join(t) if isinstance(t, list) else t)
    return "".join(parts)


def is_candidate(cell):
    outs = cell.get("outputs") or []
    only_stdout = bool(outs) and all(
        o.get("output_type") == "stream" and o.get("name") == "stdout" for o in outs
    )
    txt = stdout_of(outs)
    src = src_of(cell)
    banned = [m for m in ("EXERCICE",) + VOLATILE if m in src]
    return only_stdout and bool(txt.strip()) and len(txt) <= 600 and not banned


def candidates(cells):
    return [i for i, c in enumerate(cells) if c["cell_type"] == "code" and is_candidate(c)][:K]


# ---- scoring (the rule of pass 1, as coded by po-2026) -------------------------


def norm(s):
    s = (s or "").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n")).strip("\n")


def line_ratio(answer, oracle):
    """oracle lines found in the answer (each answer line used once) / oracle lines."""
    o = [x for x in norm(oracle).split("\n") if x]
    a = [x for x in norm(answer).split("\n") if x]
    used = [False] * len(a)
    hit = 0
    for line in o:
        for j, al in enumerate(a):
            if not used[j] and al == line:
                used[j] = True
                hit += 1
                break
    return round(hit / len(o), 3) if o else None


def split_answer(msg):
    """(final text, reasoning text, state).

    The reasoning may come in ``reasoning_content`` or inside ``content`` as a ``<think>`` block.
    A block opened and never closed means the model ran out of budget before any final text.
    """
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    if "</think>" in content:
        head, _, tail = content.partition("</think>")
        head = head.replace("<think>", "", 1)
        reasoning = (reasoning + "\n" + head).strip() if reasoning else head.strip()
        content = tail
        state = "final_after_think"
    elif "<think>" in content.strip()[:50]:
        state = "no_final"
    elif content.strip():
        state = "final"
    else:
        state = "empty"
    return content, reasoning, state


def unfence(text):
    m = FENCE.match(text or "")
    return m.group(1) if m else None


def dedent_const(text):
    """The answer with the indentation common to all its non-empty lines removed."""
    lines = norm(text).split("\n")
    nonempty = [l for l in lines if l]
    if not nonempty:
        return None
    prefix = os.path.commonprefix([l[: len(l) - len(l.lstrip())] for l in nonempty])
    if not prefix:
        return None
    return "\n".join(l[len(prefix):] if l else l for l in lines)


def score(answer, oracle):
    """(exact under the rule of pass 1, equal under the envelope tolerance, line ratio).

    Pass-1 rule: line ends in ``\\n``, end-of-line spaces removed, leading and trailing empty
    lines removed — nothing else.  A leading space or a Markdown fence around the whole answer
    makes the answer non-exact.  The envelope tolerance lifts those two wraps only.
    """
    exact = norm(answer) == norm(oracle)
    envelope = exact
    for base in (answer, dedent_const(answer)):
        if base is None or envelope:
            continue
        for cand in (base, unfence(base)):
            if cand is not None and norm(cand) == norm(oracle):
                envelope = True
    return exact, envelope, line_ratio(answer, oracle)


# ---- prompts (the builder of po-2026, cell for cell) ---------------------------


def cell_text(cell, style):
    src = src_of(cell)
    if cell["cell_type"] != "code":
        return src if style["md"] == "asis" else src.rstrip("\n")
    body = src if style["code"] == "py_asis" else src.rstrip("\n")
    if style["code"] in ("py", "py_asis"):
        return "```python\n%s\n```" % body
    if style["code"] == "plain":
        return "```\n%s\n```" % body
    return "```python\n%s```" % body  # py_tight


def render(cells, n, style):
    parts = [cell_text(cells[i], style) for i in range(0, n + 1)]
    return style["join"].join(parts) + style["qjoin"] + QUESTION.format(n=n)


def load_nb(path):
    with open(path, "rb") as fh:
        data = fh.read()
    got = blob_sha(data)
    if got != NB_BLOB:
        raise SystemExit("REFUSED: notebook is git blob %s, expected %s" % (got, NB_BLOB))
    return json.loads(data.decode("utf-8")), {
        "git_blob_sha": got,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


# ---- oracle -----------------------------------------------------------------


def fresh_run(nb_path):
    """Code cells 0..LAST in a new kernel whose working folder is the notebook's. Returns {cell: {...}}."""
    import site

    user_site = site.getusersitepackages()  # ``-I`` hides it; it is where this seat keeps nbformat and nbclient
    if os.path.isdir(user_site) and user_site not in sys.path:
        sys.path.append(user_site)
    import nbformat
    from nbclient import NotebookClient

    os.environ["MPLBACKEND"] = "Agg"
    nbdir = os.path.dirname(os.path.abspath(nb_path))
    nb = nbformat.read(nb_path, as_version=4)
    client = NotebookClient(
        nb,
        timeout=CELL_TIMEOUT_S,
        kernel_name="python3",
        allow_errors=True,
        resources={"metadata": {"path": nbdir}},
    )
    t0 = time.perf_counter()
    with client.setup_kernel():
        for i in range(0, LAST + 1):
            if nb.cells[i].cell_type == "code":
                client.execute_cell(nb.cells[i], i)
    seconds = round(time.perf_counter() - t0, 2)
    out = {}
    for i in range(0, LAST + 1):
        c = nb.cells[i]
        if c.cell_type != "code":
            continue
        outs = list(c.outputs)
        out[str(i)] = {
            "stdout": stdout_of(outs),
            "errors": ["%s: %s" % (o.get("ename"), str(o.get("evalue"))[:200])
                       for o in outs if o.get("output_type") == "error"],
            "other_outputs": [o.get("output_type") for o in outs
                              if not (o.get("output_type") == "stream" and o.get("name") == "stdout")],
        }
    return out, seconds


def cmd_oracle(a):
    nb, info = load_nb(a.nb)
    cells = nb["cells"]
    cands = candidates(cells)
    runs = []
    for _ in range(2):
        r, s = fresh_run(a.nb)
        runs.append((r, s))
    reference = None
    if a.reference_oracle:
        with open(a.reference_oracle, "rb") as fh:
            reference = json.loads(fh.read().decode("utf-8"))
        reference = dict(reference, file_sha256=sha256_file(a.reference_oracle))
    puzzles = os.path.join(os.path.dirname(os.path.abspath(a.nb)), "Puzzles")
    res = {
        "at": now(),
        "seat": "myia-po-2025:vllm",
        "notebook": dict(info, path=NB_PATH),
        "coursia_commit_folder": a.commit,
        "puzzles_dir_listing": sorted(os.listdir(puzzles)) if os.path.isdir(puzzles) else None,
        "executed_cells": "code cells 0..%d in order" % LAST,
        "candidate_rule": "code cells whose stored outputs are only non-empty stdout, <= 600 chars, "
                          "source without EXERCICE, time.perf_counter, time.time, time.process_time, "
                          "random, datetime; the first %d" % K,
        "candidates": cands,
        "fresh_seconds": [runs[0][1], runs[1][1]],
        "fresh_host": {"python": sys.version.split()[0]},
        "cells": {},
        "withdrawn": [],
        "kept": [],
        "valid": True,
        "reference_po2026": ({k: reference[k] for k in ("at", "coursia_main_commit_puzzles", "file_sha256")}
                             if reference else None),
    }
    import nbclient
    res["fresh_host"]["nbclient"] = getattr(nbclient, "__version__", "?")
    bad = []
    for i in cands:
        c = cells[i]
        stored = stdout_of(c.get("outputs"))
        r1, r2 = runs[0][0][str(i)], runs[1][0][str(i)]
        same = norm(r1["stdout"]) == norm(r2["stdout"])
        errs = r1["errors"] + r2["errors"]
        row = {
            "stored_stdout": stored,
            "stored_differs_from_fresh": norm(stored) != norm(r1["stdout"]),
            "run1": r1["stdout"],
            "run2": r2["stdout"],
            "run1_other_outputs": r1["other_outputs"],
            "errors": errs,
            "two_runs_equal": same,
        }
        if reference:
            ref_cell = (reference.get("cells") or {}).get(str(i))
            row["reference_po2026_equal"] = (
                None if ref_cell is None else norm(ref_cell.get("run1")) == norm(r1["stdout"]))
        res["cells"][str(i)] = row
        if not same or errs or r1["other_outputs"]:
            res["withdrawn"].append(i)
        else:
            res["kept"].append(i)
        if errs:
            bad.append(i)
    for i in range(0, LAST + 1):
        if str(i) in runs[0][0] and runs[0][0][str(i)]["errors"]:
            bad.append(i)
    if bad:
        res["valid"] = False
        res["invalid_because"] = "error output in executed cells %s" % sorted(set(bad))
    write_json(a.out, res)
    print("candidates=%s kept=%s withdrawn=%s valid=%s fresh_seconds=%s listing=%s" % (
        cands, res["kept"], res["withdrawn"], res["valid"], res["fresh_seconds"],
        res["puzzles_dir_listing"]))
    for i in cands:
        row = res["cells"][str(i)]
        print("--- cell %d stored_differs=%s two_runs_equal=%s errors=%s reference_po2026_equal=%s" % (
            i, row["stored_differs_from_fresh"], row["two_runs_equal"], row["errors"],
            row.get("reference_po2026_equal")))
        print("run1:", json.dumps(row["run1"], ensure_ascii=False))
        print("run2:", json.dumps(row["run2"], ensure_ascii=False))
    return 0 if res["valid"] and res["kept"] else 2


def write_json(path, data):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def read_prompts(path):
    pins = {}
    for line in open(path, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 3 and parts[0].isdigit():
            pins[int(parts[0])] = (parts[1], int(parts[2]))
    return pins


def cmd_prompts(a):
    """The five prompts, rendered with the style of po-2026; refuses when one differs from their pins."""
    nb, _ = load_nb(a.nb)
    cells = nb["cells"]
    oracle = json.load(open(a.oracle, encoding="utf-8"))
    kept = [int(x) for x in oracle["kept"]]
    style = dict(DEFAULT_STYLE)
    oracle["style"] = style
    oracle["prompts"] = "those of pass 2 (po-2026, PR #1061 head %s), sha256 pinned in the launcher" % PO2026_HEAD
    write_json(a.oracle, oracle)
    L = ["# F3 pass 2 prompts of po-2026, replayed by myia-po-2025:vllm - notebook git blob %s" % NB_BLOB,
         "# style %s" % json.dumps(style),
         "# source: myia_vllm/_iteration_log/learner_f3_po2026/F3-PASS2/prompts.sha256 (PR #1061 head %s)" % PO2026_HEAD,
         "# cell_index sha256(prompt utf-8) chars"]
    os.makedirs(a.outdir, exist_ok=True)
    differs = []
    for i in kept:
        p = render(cells, i, style)
        got = (sha256_text(p), len(p))
        if got != PO2026_PINS.get(i):
            differs.append(i)
        L.append("%d %s %d" % (i, got[0], got[1]))
        with open(os.path.join(a.outdir, "cell-%d.txt" % i), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(p)
    if differs:
        raise SystemExit("REFUSED: prompt of cells %s differs from the pins of po-2026; nothing written" % differs)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))
    print("five prompts equal to the pins of po-2026")
    return 0


# ---- play -------------------------------------------------------------------


def http(method, url, headers=None, payload=None, timeout=CALL_TIMEOUT_S):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    t0 = time.perf_counter()
    try:
        with NOPROXY.open(req, timeout=timeout) as r:
            body = r.read()
            return r.status, body, time.perf_counter() - t0
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:  # noqa: BLE001
            body = b""
        return e.code, body, time.perf_counter() - t0
    except Exception as e:  # noqa: BLE001
        return 0, repr(e)[:200].encode("utf-8"), time.perf_counter() - t0


def payload_for(arm, model, prompt):
    p = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": arm["max_tokens"],
        "stream": False,
    }
    if arm["enable_thinking"] is not None:
        p["chat_template_kwargs"] = {"enable_thinking": arm["enable_thinking"]}
    return p


def container_key(spec):
    """NAME:VARIABLE -> value in the container's environment; never printed (the harness driver's reader)."""
    container, variable = spec.split(":", 1)
    text = subprocess.run(["docker", "inspect", container, "--format", "{{json .Config.Env}}"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
    for item in json.loads(text):
        if item.startswith(variable + "="):
            return item.split("=", 1)[1]
    raise SystemExit("variable %s absent from %s" % (variable, container))


def engine_state(key):
    """(health status, requests the engine is serving or None, started-at line of the container)."""
    st, _, _ = http("GET", URL + "/health", timeout=10)
    busy = None
    st_m, raw, _ = http("GET", URL + "/metrics", timeout=10)
    if st_m == 200:
        busy = sum(int(float(v)) for v in BUSY.findall(raw.decode("utf-8", "replace")))
    started = subprocess.run(
        ["docker", "inspect", KEY_CONTAINER.split(":", 1)[0], "--format", "{{.State.StartedAt}}"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()
    return st, busy, started


def served_models(key):
    st, body, _ = http("GET", URL + "/v1/models", {"Authorization": "Bearer " + key}, timeout=30)
    try:
        return st, json.loads(body)["data"]
    except Exception:  # noqa: BLE001
        return st, []


def cmd_play(a):
    arm = ARMS[a.arm]
    nb, _ = load_nb(a.nb)
    cells = nb["cells"]
    oracle = json.load(open(a.oracle, encoding="utf-8"))
    if not oracle.get("valid"):
        raise SystemExit("REFUSED: oracle is not valid")
    pins = read_prompts(a.prompts)
    kept = [int(x) for x in oracle["kept"]]
    if a.cells:
        want = [int(x.strip()) for x in a.cells.split(",") if x.strip()]
        outside = [x for x in want if x not in kept]
        if outside:
            raise SystemExit("REFUSED: cells %s are not kept cells %s" % (outside, kept))
        kept = want
    prompts = {}
    for i in kept:
        p = render(cells, i, oracle["style"])
        if pins.get(i, ("", 0)) != (sha256_text(p), len(p)) or PO2026_PINS.get(i) != (sha256_text(p), len(p)):
            raise SystemExit("REFUSED: prompt of cell %d differs from the pinned list" % i)
        prompts[i] = p
    if os.path.exists(a.out):
        raise SystemExit("REFUSED: output exists (one launch per arm): %s" % a.out)
    key = container_key(KEY_CONTAINER)
    if not key:
        raise SystemExit("REFUSED: no key for arm %s" % a.arm)
    m0 = mem()
    if m0["avail_gib"] < AVAIL_START_GIB:
        print("DEFERRED: seat Available %.2f GiB below %.1f GiB, no call" % (m0["avail_gib"], AVAIL_START_GIB))
        return 4
    health, busy, started = engine_state(key)
    st, served = served_models(key)
    ids = [m.get("id") for m in served]
    if health != 200 or st != 200 or MODEL not in ids:
        raise SystemExit("REFUSED: engine health HTTP %s, /v1/models HTTP %s ids=%s" % (health, st, ids))
    meta = {
        "arm": a.arm,
        "learner": arm["learner"],
        "model_served": MODEL,
        "served_entry": next((m for m in served if m.get("id") == MODEL), {}),
        "endpoint": URL,
        "max_tokens": arm["max_tokens"],
        "enable_thinking": arm["enable_thinking"],
        "cells": kept,
        "started": now(),
        "mem_start": m0,
        "engine_started_at": started,
        "engine_busy_at_start": busy,
        "wall_budget_s": WALL_BUDGET_S[a.arm],
        "stop_conditions": {"avail_start_gib": AVAIL_START_GIB, "avail_floor_gib": AVAIL_FLOOR_GIB,
                           "commit_max_pct": COMMIT_MAX_PCT},
        "launcher_sha256": sha256_file(os.path.abspath(__file__)),
        "oracle_sha256": sha256_file(os.path.abspath(a.oracle)),
        "prompts_sha256": sha256_file(os.path.abspath(a.prompts)),
        "records": 0,
        "stopped": None,
    }
    smp = Sampler()
    smp.start()
    rc = 0
    t_start = time.perf_counter()
    try:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            for pas in (1, 2):
                for i in kept:
                    m = mem()
                    if m["avail_gib"] < AVAIL_FLOOR_GIB or m["commit_pct"] >= COMMIT_MAX_PCT:
                        meta["stopped"] = ("seat memory before cell %d pass %d: Available %.2f GiB "
                                           "(floor %.1f), commit %.1f%% (ceiling %.0f)" % (
                                               i, pas, m["avail_gib"], AVAIL_FLOOR_GIB, m["commit_pct"],
                                               COMMIT_MAX_PCT))
                        rc = 3
                        break
                    if time.perf_counter() - t_start > WALL_BUDGET_S[a.arm]:
                        meta["stopped"] = "wall budget %d s passed before cell %d pass %d" % (
                            WALL_BUDGET_S[a.arm], i, pas)
                        rc = 5
                        break
                    health, busy, _ = engine_state(key)
                    if health != 200:
                        meta["stopped"] = "engine health HTTP %s before cell %d pass %d" % (health, i, pas)
                        rc = 6
                        break
                    body = payload_for(arm, MODEL, prompts[i])
                    at = now()
                    st, raw, dt = http("POST", URL + "/v1/chat/completions",
                                       {"Authorization": "Bearer " + key, "Content-Type": "application/json"}, body)
                    rec = {
                        "notebook_blob_sha": NB_BLOB,
                        "cell_index": i,
                        "question_id": "f3-sudoku01-%d" % i,
                        "learner": arm["learner"],
                        "arm": a.arm,
                        "model_served": MODEL,
                        "pass": pas,
                        "temperature": 0,
                        "max_tokens": arm["max_tokens"],
                        "enable_thinking": arm["enable_thinking"],
                        "oracle_stdout_norm": norm(oracle["cells"][str(i)]["run1"]),
                        "prompt_sha256": sha256_text(prompts[i]),
                        "prompt_chars": len(prompts[i]),
                        "environment_dependent": i in ENV_DEPENDENT,
                        "engine_busy_before": busy,
                        "at": at,
                        "status": st,
                        "latency_s": round(dt, 3),
                    }
                    if st != 200:
                        rec.update(call_failed=True, match_exact=False, match_envelope=False,
                                   line_match_ratio=0.0, learner_answer_raw="",
                                   error=raw[:200].decode("utf-8", "replace"))
                    else:
                        d = json.loads(raw)
                        ch = d["choices"][0]
                        msg = ch.get("message") or {}
                        content, reasoning, state = split_answer(msg)
                        u = d.get("usage") or {}
                        details = u.get("completion_tokens_details") or {}
                        pdet = u.get("prompt_tokens_details") or {}
                        exact, envelope, ratio = score(content, rec["oracle_stdout_norm"])
                        rec.update(
                            call_failed=False,
                            response_model=d.get("model"),
                            answer_state=state,
                            learner_answer_raw=content,
                            match_exact=exact,
                            match_envelope=envelope,
                            line_match_ratio=ratio,
                            finish_reason=ch.get("finish_reason"),
                            tokens_in=u.get("prompt_tokens"),
                            cached_tokens=pdet.get("cached_tokens"),
                            tokens_out=u.get("completion_tokens"),
                            reasoning_tokens=details.get("reasoning_tokens"),
                            reasoning_chars=len(reasoning),
                            reasoning_sha256=sha256_text(reasoning) if reasoning else None,
                        )
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()
                    meta["records"] += 1
                    print("pass %d cell %2d: HTTP %s %6.2f s exact=%s envelope=%s ratio=%s finish=%s out=%s "
                          "reasoning=%s state=%s busy_before=%s" % (
                              pas, i, st, dt, rec.get("match_exact"), rec.get("match_envelope"),
                              rec.get("line_match_ratio"), rec.get("finish_reason"), rec.get("tokens_out"),
                              rec.get("reasoning_tokens"), rec.get("answer_state"), busy), flush=True)
                if rc:
                    break
    finally:
        smp.stop.set()
        smp.join(timeout=2)
        meta["ended"] = now()
        meta["sampler"] = {
            "n": smp.n,
            "min_avail_gib": round(smp.min_avail, 2) if smp.min_avail is not None else None,
            "max_commit_pct": round(smp.max_commit, 2) if smp.max_commit is not None else None,
        }
        meta["rc"] = rc
        write_json(a.out + ".meta.json", meta)
        print("meta:", json.dumps({k: v for k, v in meta.items() if k != "mem_start"}, ensure_ascii=False),
              flush=True)
    return rc


# ---- report -----------------------------------------------------------------


def summarize(path):
    recs = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
    if not recs:
        return {"file": os.path.basename(path), "records": 0}
    by = {}
    for r in recs:
        by.setdefault((r["pass"], r["cell_index"]), r)
    passes = sorted({r["pass"] for r in recs})
    cells = sorted({r["cell_index"] for r in recs})
    rows = []
    stable = same = 0
    for c in cells:
        r1, r2 = by.get((1, c)), by.get((2, c))
        ident = None
        if r1 and r2 and not r1["call_failed"] and not r2["call_failed"]:
            stable += 1
            ident = norm(r1["learner_answer_raw"]) == norm(r2["learner_answer_raw"])
            same += int(ident)
        rows.append({
            "cell": c,
            "exact": [by.get((p, c), {}).get("match_exact") for p in passes],
            "envelope": [by.get((p, c), {}).get("match_envelope") for p in passes],
            "ratio": [by.get((p, c), {}).get("line_match_ratio") for p in passes],
            "finish": [by.get((p, c), {}).get("finish_reason") for p in passes],
            "state": [by.get((p, c), {}).get("answer_state") for p in passes],
            "tokens_out": [by.get((p, c), {}).get("tokens_out") for p in passes],
            "reasoning_tokens": [by.get((p, c), {}).get("reasoning_tokens") for p in passes],
            "tokens_in": [by.get((p, c), {}).get("tokens_in") for p in passes],
            "latency_s": [by.get((p, c), {}).get("latency_s") for p in passes],
            "engine_busy_before": [by.get((p, c), {}).get("engine_busy_before") for p in passes],
            "identical": ident,
            "oracle": by[(passes[0], c)]["oracle_stdout_norm"] if (passes[0], c) in by else None,
            "answers": [json.dumps(by.get((p, c), {}).get("learner_answer_raw"), ensure_ascii=False)[:160]
                        for p in passes],
        })
    n = len(recs)
    ok = [r for r in recs if not r["call_failed"]]
    lat = [r["latency_s"] for r in ok]
    readable = [r for r in recs if not r.get("environment_dependent")]
    secs = sum(r["latency_s"] for r in ok)
    return {
        "file": os.path.basename(path),
        "arm": sorted({r["arm"] for r in recs}),
        "learner": sorted({r["learner"] for r in recs}),
        "model_served": sorted({r.get("model_served") for r in recs}),
        "records": n,
        "expected": 2 * len(cells) if cells else 0,
        "calls_failed": n - len(ok),
        "exact": sum(1 for r in recs if r.get("match_exact")),
        "envelope": sum(1 for r in recs if r.get("match_envelope")),
        "ratio_ge_090": sum(1 for r in ok if (r.get("line_match_ratio") or 0) >= 0.9),
        "records_readable": len(readable),
        "exact_readable": sum(1 for r in readable if r.get("match_exact")),
        "envelope_readable": sum(1 for r in readable if r.get("match_envelope")),
        "cut": sum(1 for r in ok if r.get("finish_reason") == "length"),
        "no_final": sum(1 for r in ok if r.get("answer_state") == "no_final"),
        "empty": sum(1 for r in ok if r.get("answer_state") == "empty"),
        "cells_compared": stable,
        "cells_identical": same,
        "tokens_in": sum(r.get("tokens_in") or 0 for r in ok),
        "tokens_out": sum(r.get("tokens_out") or 0 for r in ok),
        "reasoning_tokens": sum(r.get("reasoning_tokens") or 0 for r in ok if r.get("reasoning_tokens") is not None),
        "reasoning_tokens_reported": any(r.get("reasoning_tokens") is not None for r in ok),
        "seconds": round(secs, 2),
        "latency_s_min": min(lat) if lat else None,
        "latency_s_max": max(lat) if lat else None,
        "calls_with_foreign_requests": sum(1 for r in recs if (r.get("engine_busy_before") or 0) > 0),
        "rows": rows,
    }


def verdict(exact, out_of, lit, part):
    """The labels of the pre-registration; thresholds are given for the denominator."""
    if exact >= lit:
        return "lit"
    return "lit en partie" if exact >= part else "ne lit pas"


def cmd_report(a):
    out = []
    for p in a.files:
        s = summarize(p)
        out.append(json.dumps({k: v for k, v in s.items() if k != "rows"}, ensure_ascii=False))
        for r in s.get("rows", []):
            out.append("  cell %2d exact=%s envelope=%s ratio=%s finish=%s state=%s identical=%s out=%s "
                       "reasoning=%s busy_before=%s" % (
                           r["cell"], r["exact"], r["envelope"], r["ratio"], r["finish"], r["state"],
                           r["identical"], r["tokens_out"], r["reasoning_tokens"], r["engine_busy_before"]))
            for ans in r["answers"]:
                out.append("      answer: %s" % ans)
        arm = (s.get("arm") or ["?"])[0]
        if s.get("records"):
            if arm == "sensenova-free":
                out.append("READING R1  (arm A, exacts / 10): %d -> %s" % (
                    s["exact"], verdict(s["exact"], 10, 8, 4)))
                out.append("READING R1-4 (arm A, exacts on the records of the cells whose output is readable "
                           "in the notebook, here / %d): %d -> %s" % (
                               s["records_readable"], s["exact_readable"],
                               verdict(s["exact_readable"], s["records_readable"],
                                       round(0.7 * s["records_readable"]), round(0.375 * s["records_readable"]))))
            if arm == "sensenova-off":
                out.append("READING R2  (arm B, exacts / 10 under the cap of 300 tokens): %d" % s["exact"])
                out.append("READING R2-4 (arm B, same, cells readable in the notebook, here / %d): %d" % (
                    s["records_readable"], s["exact_readable"]))
            out.append("READING R3  (%s, cells identical between the two passes): %d / %d" % (
                arm, s["cells_identical"], s["cells_compared"]))
            out.append("READING R6  (%s, cost): tokens in %s, out %s, reasoning %s, seconds %s, latency %s-%s" % (
                arm, s["tokens_in"], s["tokens_out"], s["reasoning_tokens"], s["seconds"],
                s["latency_s_min"], s["latency_s_max"]))
    text = "\n".join(out)
    print(text)
    if a.json:
        write_json(a.json, [summarize(p) for p in a.files])
    return 0


# ---- selftest ---------------------------------------------------------------


def cmd_selftest(_a):
    o = "Imports OK : time, typing, numpy\n"
    assert score("Imports OK : time, typing, numpy", o) == (True, True, 1.0)
    assert score("Imports OK : time, typing, numpy  \n\n", o) == (True, True, 1.0)
    assert score("  Imports OK : time, typing, numpy  \n\n", o) == (False, True, 0.0)  # indent: envelope only
    assert score("```\nImports OK : time, typing, numpy\n```", o) == (False, True, 1.0)
    assert score("```text\nImports OK : time, typing, numpy\n```", o) == (False, True, 1.0)
    assert score("    ```\n    Imports OK : time, typing, numpy\n    ```", o) == (False, True, 0.0)
    assert score("La sortie est :\nImports OK : time, typing, numpy", o) == (False, False, 1.0)
    assert score("Imports OK", o)[0] is False
    two = "a\n  b"
    assert norm(dedent_const("  a\n    b\n")) == two and dedent_const("  a\nb") is None
    grid = "Grille de test:\n9 . 2 | . . 5 | 4 . 3\nCases vides: 36"
    assert line_ratio("9 . 2 | . . 5 | 4 . 3\nx", grid) == round(1 / 3, 3)
    c, r, st = split_answer({"content": "a", "reasoning_content": "think"})
    assert (c, r, st) == ("a", "think", "final")
    c, r, st = split_answer({"content": "<think>reason</think>answer"})
    assert (c, r, st) == ("answer", "reason", "final_after_think")
    c, r, st = split_answer({"content": "<think>reason cut"})
    assert st == "no_final" and c == "<think>reason cut"
    assert split_answer({"content": ""})[2] == "empty"
    p = payload_for(ARMS["sensenova-free"], "m", "x")
    assert p["max_tokens"] == 4096 and "chat_template_kwargs" not in p and p["temperature"] == 0.0
    p = payload_for(ARMS["sensenova-off"], "m", "x")
    assert p["max_tokens"] == 300 and p["chat_template_kwargs"] == {"enable_thinking": False}
    assert WALL_BUDGET_S == {"sensenova-free": 1500, "sensenova-off": 600}
    assert sorted(PO2026_PINS) == [2, 4, 6, 13, 30] and ENV_DEPENDENT == (4,)
    assert norm("a\r\nb  \n\n") == "a\nb"
    assert verdict(8, 10, 8, 4) == "lit" and verdict(4, 10, 8, 4) == "lit en partie" and verdict(3, 10, 8, 4) == "ne lit pas"
    assert verdict(6, 8, 6, 3) == "lit" and verdict(3, 8, 6, 3) == "lit en partie" and verdict(2, 8, 6, 3) == "ne lit pas"
    print("selftest OK: scoring, envelope, line ratio, answer split, payloads, normalisation, readings")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("oracle")
    s.add_argument("--nb", required=True)
    s.add_argument("--commit", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--reference-oracle")
    s = sub.add_parser("prompts")
    s.add_argument("--nb", required=True)
    s.add_argument("--oracle", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--outdir", required=True)
    s = sub.add_parser("play")
    s.add_argument("--nb", required=True)
    s.add_argument("--oracle", required=True)
    s.add_argument("--prompts", required=True)
    s.add_argument("--arm", required=True, choices=sorted(ARMS))
    s.add_argument("--cells", default=None, help="comma-separated cell indexes to ask (default: every kept cell)")
    s.add_argument("--out", required=True)
    s = sub.add_parser("report")
    s.add_argument("files", nargs="+")
    s.add_argument("--json")
    sub.add_parser("selftest")
    a = ap.parse_args()
    return {"oracle": cmd_oracle, "prompts": cmd_prompts, "play": cmd_play,
            "report": cmd_report, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
