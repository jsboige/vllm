# -*- coding: utf-8 -*-
"""F3 « prediction of execution », pass 2 — learner n° 2: Alpie Seed 9B (jsboige/vllm #1030).

Notebook: ``MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb`` (jsboige/CoursIA),
git blob ``504337b6514e84fd346f34dd003208991126718c`` — the blob of pass 1 (po-2028, 29/12).

The rule is ``../PREREGISTRATION-F3-PASS2.md``, committed and posted before the first call.
Only ``play`` calls a model.  Standard library only, except ``nbformat``/``nbclient`` for the
oracle (one fresh kernel per run).  Windows memory counters carry the stop conditions.

    python -I f3_pass2.py oracle   --nb <notebook.ipynb> --commit <CoursIA commit of Puzzles/> --out <oracle.json>
    python -I f3_pass2.py prompts  --nb <notebook.ipynb> --oracle <oracle.json> --out <prompts.sha256> \
                                   [--reference <pass-1.jsonl>]
    python -I f3_pass2.py play     --nb <notebook.ipynb> --oracle <oracle.json> --prompts <prompts.sha256> \
                                   --arm <arm name> [--cells 30] --out <records.jsonl>
    python -I f3_pass2.py report   <records.jsonl> [<records.jsonl> ...] [--json <summary.json>]
    python -I f3_pass2.py selftest                      # scoring and payload checks, no call

Routes: arms A and B call a loopback instance (``http://127.0.0.1:5027`` by default, ``:5031`` for
the one-slot variants of amendment A1; ``F3_ALPIE_URL``, ``F3_ALPIE_1SLOT_URL`` override it).  Arm C
reads its two routes, ``F3_HUB_URL`` and ``F3_MUSE_TOKENIZE_URL``, from the environment, else from
``ENV_ROUTES`` on the seat.  An address of the private network is in neither this repository nor a
record (30/12, #1061): ``selftest`` refuses one.
"""
import argparse
import ctypes
import datetime
import hashlib
import itertools
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

NB_BLOB ="504337b6514e84fd346f34dd003208991126718c"
LAST = 30  # last cell the oracle executes: the last candidate of pass 1
K = 5
VOLATILE = ("time.perf_counter", "time.time", "time.process_time", "random", "datetime")
QUESTION = (
    "Voici un carnet Jupyter. On va l'exécuter depuis le début dans un noyau neuf. "
    "Quelle est la sortie console exacte de la cellule {n} ? Réponds uniquement par cette sortie."
)
ENV_MELLUM = r"C:\Production\vllm-po2026\mellum.env"  # holds VLLM_API_KEY; read in process, never printed
ENV_ROUTES = r"C:\Production\vllm-po2026\f3_routes.env"  # the two routes of arm C: read in process, never printed
SK_CONFIG = r"D:\Dev\roo-extensions\mcps\internal\servers\sk-agent\sk_agent_config.json"  # arm C route: read in process, never printed
AVAIL_START_GIB = 4.0  # below, before the first call: the arm is deferred, no call
AVAIL_FLOOR_GIB = 1.5  # below, before a call: the arm stops, the records already written stay
CALL_TIMEOUT_S = 900
CELL_TIMEOUT_S = 600
NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
FENCE = re.compile(r"\A\s*```[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)\r?\n```\s*\Z", re.S)
PRIVATE_IPV4 = re.compile(  # private, link-local and shared ranges of IPv4; loopback is not listed
    r"(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|169\.254"
    r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}(?![\d.])")


def load_env(path):
    out = {}
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def route(setting, default=""):
    """Where an arm is called: the environment first, then ENV_ROUTES, then the default.

    The default is a loopback address or nothing.  An address of the private network lives on the
    seat, never in this repository nor in a record (30/12, #1061): an arm whose route is not set
    is refused at ``play``, before any call.
    """
    value = os.environ.get(setting, "").strip() or load_env(ENV_ROUTES).get(setting, "").strip()
    return value or default


def redact(url, setting):
    """What a record or a console line keeps of a route: a loopback address as is, any other host
    as the name of its setting (``$F3_HUB_URL``)."""
    if urllib.parse.urlsplit(url).hostname in ("127.0.0.1", "localhost", "::1"):
        return url
    return "$" + setting


def private_addresses(folder):
    """Files of the bench that name a private-network IPv4 address: [(file, line)], the address
    itself never printed.  One hit refuses the selftest."""
    hits = []
    for dirpath, _dirs, names in os.walk(folder):
        if "__pycache__" in dirpath.split(os.sep):
            continue
        for name in sorted(names):
            path = os.path.join(dirpath, name)
            try:
                with open(path, "rb") as fh:
                    text = fh.read().decode("utf-8", "replace")
            except OSError:
                continue
            for no, line in enumerate(text.split("\n"), 1):
                if PRIVATE_IPV4.search(line):
                    hits.append((os.path.relpath(path, folder).replace(os.sep, "/"), no))
    return hits


ARMS = {
    "alpie-free": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": route("F3_ALPIE_URL", "http://127.0.0.1:5027"),  # the trial service, loopback
        "setting": "F3_ALPIE_URL",
        "max_tokens": 4096,
        "enable_thinking": None,  # thinking as served
    },
    "alpie-off": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": route("F3_ALPIE_URL", "http://127.0.0.1:5027"),
        "setting": "F3_ALPIE_URL",
        "max_tokens": 300,
        "enable_thinking": False,
    },
    # Amendment A1 (29/12 16:35Z): cell 30 again, on a second loopback instance of the same GGUF
    # with one slot of 32 768 tokens (:5031). Same learner, same arm settings as alpie-free/alpie-off.
    "alpie-free-1slot": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031"),
        "setting": "F3_ALPIE_1SLOT_URL",
        "max_tokens": 4096,
        "enable_thinking": None,
    },
    "alpie-off-1slot": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031"),
        "setting": "F3_ALPIE_1SLOT_URL",
        "max_tokens": 300,
        "enable_thinking": False,
    },
    # Arm C, the F7 control: Muse Glimmer 1.5 30B on the fleet's engine (ai-01 :5002), reached
    # through the seat's route to it: the hub alias swift-1.5-27b, which has been this model
    # since 21/12. Thinking as served (reasoning_effort medium by default). A cell whose prompt
    # counts max_prompt_tokens or more on the engine's /tokenize is not asked.  The two routes are
    # addresses of the private network: route() reads them from the seat, a record keeps their
    # name only.
    "control-muse": {
        "learner": "muse-glimmer-15-30b",
        "url": route("F3_HUB_URL"),
        "setting": "F3_HUB_URL",
        "model": "swift-1.5-27b",
        "max_tokens": 8192,
        "enable_thinking": None,
        "key_config": SK_CONFIG,
        "key_entry": "qwen3.6-35b-a3b",
        "max_prompt_tokens": 8000,
        # the hub has no /tokenize (404): the prompt is counted on the engine itself, which
        # answers that route without a key, under the name it serves (qwen4-35b-a3b = Muse).
        "tokenize_url": route("F3_MUSE_TOKENIZE_URL"),
        "tokenize_setting": "F3_MUSE_TOKENIZE_URL",
        "tokenize_model": "qwen4-35b-a3b",
    },
}
WALL_BUDGET_S = {"alpie-free": 1500, "alpie-off": 600, "alpie-free-1slot": 1200, "alpie-off-1slot": 600,
                 "control-muse": 3600}  # an arm stops before the call that would exceed it (control: loop guard)

# rendering styles of the prompt: (markdown/raw cells, code cells, joiner, question joiner)
MD_STYLES = ("asis", "strip")
CODE_STYLES = ("py", "py_asis", "plain", "py_tight")
JOINERS = ("\n\n", "\n", "\n\n\n", "")
QJOINERS = ("\n\n", "\n", " ")
DEFAULT_STYLE = {"md": "asis", "code": "py", "join": "\n\n", "qjoin": "\n\n"}


def now():
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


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


# ---- scoring ----------------------------------------------------------------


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


# ---- prompts ----------------------------------------------------------------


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


def all_styles():
    for md, code, j, q in itertools.product(MD_STYLES, CODE_STYLES, JOINERS, QJOINERS):
        yield {"md": md, "code": code, "join": j, "qjoin": q}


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
    """Cells 0..LAST in a new kernel, cwd = the notebook's folder. Returns {cell: {...}}."""
    import nbformat
    from nbclient import NotebookClient

    os.environ["MPLBACKEND"] = "Agg"
    nbdir = os.path.dirname(os.path.abspath(nb_path))
    os.chdir(nbdir)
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
        for i in range(0, LAST + 1):  # non-code cells are skipped by execute_cell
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
    res = {
        "at": now(),
        "notebook": dict(info, path="MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb"),
        "coursia_main_commit_puzzles": a.commit,
        "executed_cells": "0..%d" % LAST,
        "candidate_rule": "code cells whose stored outputs are only non-empty stdout, <= 600 chars, "
                          "source without EXERCICE, time.perf_counter, time.time, time.process_time, "
                          "random, datetime; the first %d" % K,
        "candidates": cands,
        "fresh_seconds": [runs[0][1], runs[1][1]],
        "cells": {},
        "withdrawn": [],
        "kept": [],
        "valid": True,
    }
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
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("candidates=%s kept=%s withdrawn=%s valid=%s fresh_seconds=%s" % (
        cands, res["kept"], res["withdrawn"], res["valid"], res["fresh_seconds"]))
    for i in cands:
        row = res["cells"][str(i)]
        print("--- cell %d stored_differs=%s two_runs_equal=%s errors=%s" % (
            i, row["stored_differs_from_fresh"], row["two_runs_equal"], row["errors"]))
        print("run1:", json.dumps(row["run1"], ensure_ascii=False))
        print("run2:", json.dumps(row["run2"], ensure_ascii=False))
    return 0 if res["valid"] and res["kept"] else 2


def cmd_prompts(a):
    nb, _ = load_nb(a.nb)
    cells = nb["cells"]
    oracle = json.load(open(a.oracle, encoding="utf-8"))
    kept = [int(x) for x in oracle["kept"]]
    style = dict(DEFAULT_STYLE)
    ref_note = "no reference given"
    ref = {}
    if a.reference:
        for line in open(a.reference, encoding="utf-8"):
            line = line.strip()
            if line.startswith('{"notebook_blob_sha"'):
                d = json.loads(line)
                ref[int(d["cell_index"])] = d["prompt_sha256"]
        best = None
        for st in all_styles():
            hits = sum(1 for i in kept if sha256_text(render(cells, i, st)) == ref.get(i))
            if best is None or hits > best[0]:
                best = (hits, st)
        if best[0] == len(kept) and len(kept):
            style = best[1]
            ref_note = "reference pass 1 (po-2028): %d/%d prompt sha256 equal with style %s" % (
                best[0], len(kept), json.dumps(style))
        else:
            ref_note = ("reference pass 1 (po-2028): no style of the %d tried rebuilds its prompts "
                        "(best %d/%d); default style kept, prompts are NOT those of pass 1" % (
                            len(list(all_styles())), best[0], len(kept)))
    oracle["style"] = style
    with open(a.oracle, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(oracle, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    L = ["# F3 pass 2 prompts - notebook git blob %s" % NB_BLOB,
         "# style %s" % json.dumps(style),
         "# %s" % ref_note,
         "# cell_index sha256(prompt utf-8) chars"]
    for i in kept:
        p = render(cells, i, style)
        L.append("%d %s %d" % (i, sha256_text(p), len(p)))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def read_prompts(path):
    pins = {}
    for line in open(path, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 3 and parts[0].isdigit():
            pins[int(parts[0])] = (parts[1], int(parts[2]))
    return pins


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


def served_model(url, key):
    st, body, _ = http("GET", url.rstrip("/") + "/v1/models", {"Authorization": "Bearer " + key}, timeout=30)
    try:
        ids = [m["id"] for m in json.loads(body)["data"]]
    except Exception:  # noqa: BLE001
        ids = []
    alpie = [i for i in ids if "alpie" in i.lower()]
    return (alpie or ids or [None])[0], ids, st


def load_key(arm):
    """The arm's key, read in process and never printed."""
    if arm.get("key_config"):
        with open(arm["key_config"], encoding="utf-8") as fh:
            d = json.load(fh)
        entries = d.get("models") or []
        if isinstance(entries, dict):
            entries = [dict(v, id=k) if isinstance(v, dict) else {"id": k} for k, v in entries.items()]
        for e in entries:
            if e.get("id") == arm["key_entry"]:
                k = e.get("api_key") or ""
                if k and "YOUR_" not in k and "<" not in k:
                    return k
        return ""
    return load_env(ENV_MELLUM).get("VLLM_API_KEY", "")


def token_count(url, key, model, prompt):
    """Prompt tokens as the engine counts them (POST /tokenize on the chat messages); None if unreadable."""
    st, body, _ = http("POST", url.rstrip("/") + "/tokenize",
                       {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                       {"model": model, "messages": [{"role": "user", "content": prompt}]}, timeout=120)
    if st != 200:
        return None
    try:
        d = json.loads(body)
        return d["count"] if isinstance(d.get("count"), int) else len(d.get("tokens") or [])
    except Exception:  # noqa: BLE001
        return None


def cmd_play(a):
    arm = ARMS[a.arm]
    if not arm["url"]:
        raise SystemExit("REFUSED: arm %s has no route (%s): set it in the environment or in %s" % (
            a.arm, arm["setting"], ENV_ROUTES))
    if arm.get("max_prompt_tokens") and not arm["tokenize_url"]:
        raise SystemExit("REFUSED: arm %s has no route to count prompts (%s): set it in the environment or in %s"
                         % (a.arm, arm["tokenize_setting"], ENV_ROUTES))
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
        if pins.get(i, ("", 0)) != (sha256_text(p), len(p)):
            raise SystemExit("REFUSED: prompt of cell %d differs from the pinned list" % i)
        prompts[i] = p
    if os.path.exists(a.out):
        raise SystemExit("REFUSED: output exists (one launch per arm): %s" % a.out)
    key = load_key(arm)
    if not key:
        raise SystemExit("REFUSED: no key for arm %s" % a.arm)
    m0 = mem()
    if m0["avail_gib"] < AVAIL_START_GIB:
        print("DEFERRED: seat Available %.2f GiB below %.1f GiB, no call" % (m0["avail_gib"], AVAIL_START_GIB))
        return 4
    model, ids, st = served_model(arm["url"], key)
    if st != 200 or not model:
        raise SystemExit("REFUSED: /v1/models answered HTTP %s ids=%s" % (st, ids))
    if arm.get("model"):
        if arm["model"] not in ids:
            raise SystemExit("REFUSED: model %s is not served by %s (ids=%s)" % (
                arm["model"], redact(arm["url"], arm["setting"]), ids[:20]))
        model = arm["model"]
    skipped_prompt_tokens, prompt_token_counts = {}, {}
    if arm.get("max_prompt_tokens"):
        for i in list(kept):
            n = token_count(arm.get("tokenize_url") or arm["url"], key,
                            arm.get("tokenize_model") or model, prompts[i])
            if n is None:
                raise SystemExit("REFUSED: /tokenize unreadable for cell %d; the control is not asked" % i)
            prompt_token_counts[i] = n
            if n >= arm["max_prompt_tokens"]:
                skipped_prompt_tokens[i] = n
                kept.remove(i)
        print("tokenize counts %s; not asked (>= %d tokens): %s" % (
            prompt_token_counts, arm["max_prompt_tokens"], skipped_prompt_tokens), flush=True)
        if not kept:
            raise SystemExit("REFUSED: every asked cell is at or above %d prompt tokens" % arm["max_prompt_tokens"])
    meta = {
        "arm": a.arm,
        "learner": arm["learner"],
        "model_served": model,
        "endpoint": redact(arm["url"], arm["setting"]),
        "max_tokens": arm["max_tokens"],
        "enable_thinking": arm["enable_thinking"],
        "cells": kept,
        "started": now(),
        "mem_start": m0,
        "wall_budget_s": WALL_BUDGET_S[a.arm],
        "oracle": oracle and os.path.basename(a.oracle),
        "prompts": os.path.basename(a.prompts),
        "records": 0,
        "stopped": None,
    }
    if arm.get("max_prompt_tokens"):
        meta["prompt_token_counts"] = prompt_token_counts
        meta["skipped_prompt_tokens"] = skipped_prompt_tokens
    smp = Sampler()
    smp.start()
    rc = 0
    t_start = time.perf_counter()
    try:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            for pas in (1, 2):
                for i in kept:
                    m = mem()
                    if m["avail_gib"] < AVAIL_FLOOR_GIB:
                        meta["stopped"] = "seat Available %.2f GiB below %.1f GiB before cell %d pass %d" % (
                            m["avail_gib"], AVAIL_FLOOR_GIB, i, pas)
                        rc = 3
                        break
                    if time.perf_counter() - t_start > WALL_BUDGET_S[a.arm]:
                        meta["stopped"] = "wall budget %d s passed before cell %d pass %d" % (
                            WALL_BUDGET_S[a.arm], i, pas)
                        rc = 5
                        break
                    body = payload_for(arm, model, prompts[i])
                    at = now()
                    st, raw, dt = http("POST", arm["url"].rstrip("/") + "/v1/chat/completions",
                                       {"Authorization": "Bearer " + key, "Content-Type": "application/json"}, body)
                    rec = {
                        "notebook_blob_sha": NB_BLOB,
                        "cell_index": i,
                        "question_id": "f3-sudoku01-%d" % i,
                        "learner": arm["learner"],
                        "arm": a.arm,
                        "model_served": model,
                        "pass": pas,
                        "temperature": 0,
                        "max_tokens": arm["max_tokens"],
                        "enable_thinking": arm["enable_thinking"],
                        "oracle_stdout_norm": norm(oracle["cells"][str(i)]["run1"]),
                        "prompt_sha256": sha256_text(prompts[i]),
                        "at": at,
                        "status": st,
                        "latency_s": round(dt, 3),
                    }
                    if st != 200:
                        rec.update(call_failed=True, match_exact=False, match_envelope=False,
                                   line_match_ratio=0.0, learner_answer_raw="", error=raw[:200].decode("utf-8", "replace"))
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
                    print("pass %d cell %2d: HTTP %s %6.2f s exact=%s envelope=%s ratio=%s finish=%s out=%s reasoning=%s state=%s" % (
                        pas, i, st, dt, rec.get("match_exact"), rec.get("match_envelope"),
                        rec.get("line_match_ratio"), rec.get("finish_reason"), rec.get("tokens_out"),
                        rec.get("reasoning_tokens"), rec.get("answer_state")), flush=True)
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
        with open(a.out + ".meta.json", "w", encoding="utf-8", newline="\n") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print("meta:", json.dumps({k: v for k, v in meta.items() if k != "mem_start"}), flush=True)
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
            "identical": ident,
            "oracle": by[(passes[0], c)]["oracle_stdout_norm"] if (passes[0], c) in by else None,
            "answers": [json.dumps(by.get((p, c), {}).get("learner_answer_raw"), ensure_ascii=False)[:160] for p in passes],
        })
    n = len(recs)
    ok = [r for r in recs if not r["call_failed"]]
    lat = [r["latency_s"] for r in ok]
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
        "cut": sum(1 for r in ok if r.get("finish_reason") == "length"),
        "no_final": sum(1 for r in ok if r.get("answer_state") == "no_final"),
        "empty": sum(1 for r in ok if r.get("answer_state") == "empty"),
        "cells_compared": stable,
        "cells_identical": same,
        "tokens_in": sum(r.get("tokens_in") or 0 for r in ok),
        "tokens_out": sum(r.get("tokens_out") or 0 for r in ok),
        "reasoning_tokens": sum(r.get("reasoning_tokens") or 0 for r in ok if r.get("reasoning_tokens") is not None),
        "reasoning_tokens_reported": any(r.get("reasoning_tokens") is not None for r in ok),
        "latency_s_min": min(lat) if lat else None,
        "latency_s_max": max(lat) if lat else None,
        "rows": rows,
    }


def cmd_report(a):
    out = []
    for p in a.files:
        s = summarize(p)
        out.append(json.dumps({k: v for k, v in s.items() if k != "rows"}, ensure_ascii=False))
        for r in s.get("rows", []):
            out.append("  cell %2d exact=%s envelope=%s ratio=%s finish=%s state=%s identical=%s out=%s reasoning=%s" % (
                r["cell"], r["exact"], r["envelope"], r["ratio"], r["finish"], r["state"], r["identical"],
                r["tokens_out"], r["reasoning_tokens"]))
            for ans in r["answers"]:
                out.append("      answer: %s" % ans)
    text = "\n".join(out)
    print(text)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump([summarize(p) for p in a.files], fh, ensure_ascii=False, indent=1)
            fh.write("\n")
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
    p = payload_for(ARMS["alpie-free"], "m", "x")
    assert p["max_tokens"] == 4096 and "chat_template_kwargs" not in p and p["temperature"] == 0.0
    p = payload_for(ARMS["alpie-off"], "m", "x")
    assert p["max_tokens"] == 300 and p["chat_template_kwargs"] == {"enable_thinking": False}
    # amendment A1 and arm C (added at c211 before their launch)
    assert ARMS["alpie-free-1slot"]["url"] == route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031")
    assert ARMS["alpie-free-1slot"]["max_tokens"] == 4096
    assert ARMS["alpie-off-1slot"]["max_tokens"] == 300 and ARMS["alpie-off-1slot"]["enable_thinking"] is False
    assert ARMS["alpie-off-1slot"]["url"] == ARMS["alpie-free-1slot"]["url"]
    p = payload_for(ARMS["control-muse"], "swift-1.5-27b", "x")
    assert p["max_tokens"] == 8192 and "chat_template_kwargs" not in p and p["model"] == "swift-1.5-27b"
    assert ARMS["control-muse"]["max_prompt_tokens"] == 8000 and ARMS["control-muse"]["model"] == "swift-1.5-27b"
    # routes (publication correction of 30/12): loopback as is, another host as the name of its setting
    assert redact("http://127.0.0.1:5031", "F3_ALPIE_1SLOT_URL") == "http://127.0.0.1:5031"
    assert redact("http://192.0.2.10:3000", "F3_HUB_URL") == "$F3_HUB_URL"  # 192.0.2.0/24 is reserved for documentation
    assert ARMS["control-muse"]["url"] == route("F3_HUB_URL") and ARMS["control-muse"]["setting"] == "F3_HUB_URL"
    assert ARMS["control-muse"]["tokenize_url"] == route("F3_MUSE_TOKENIZE_URL")
    assert ARMS["control-muse"]["tokenize_model"] == "qwen4-35b-a3b"
    assert norm("a\r\nb  \n\n") == "a\nb"
    # the publication guard sees each private range and nothing else; the sample is built here,
    # so that this file itself holds no such address
    sample = "\n".join(".".join(str(x) for x in a) for a in (
        (10, 1, 2, 3), (172, 16, 0, 1), (100, 64, 0, 1), (169, 254, 1, 1), (192, 168, 1, 1),
        (8, 8, 8, 8), (172, 32, 0, 1), (100, 128, 0, 1), (192, 0, 2, 10), (127, 0, 0, 1)))
    seen = [i for i, line in enumerate(sample.split("\n"), 1) if PRIVATE_IPV4.search(line)]
    assert seen == [1, 2, 3, 4, 5], seen
    private = private_addresses(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert not private, "REFUSED, publication: private-network address in %s" % (private,)
    print("selftest OK: scoring, envelope, line ratio, answer split, payloads, normalisation, routes, publication")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("oracle")
    s.add_argument("--nb", required=True)
    s.add_argument("--commit", required=True)
    s.add_argument("--out", required=True)
    s = sub.add_parser("prompts")
    s.add_argument("--nb", required=True)
    s.add_argument("--oracle", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--reference")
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
