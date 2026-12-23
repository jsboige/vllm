"""Service-qualification measures for the seat model (pass 6 of the Q-P2026-5 bench).

Three measures against one OpenAI-compatible endpoint, same regime as
real_task_bench.py (temperature 0, thinking off, answers judged after `</think>`):

  S3  generation rate : 1 call cut by a 200-token budget;
                       rate = completion tokens / call duration
  S4  tool calling    : 8 fixed tasks with `tools`; exact = right function name AND
                       JSON-decoded arguments equal to the expected object
  S2  concurrency     : the frozen 40-task pack, 4 calls in flight, graded by the
                       bench's own checkers

S1 (the unmodified bench script, sequential) is run separately; it is the number of
passes 3-5.

A sampler thread reads GlobalMemoryStatusEx every 0.5 s during the measures. It reports
the minimum of available physical memory (standby list included) and the maximum of
commit charge.

No key is handled here: the Mellum arm goes through a loopback proxy that adds it.
Standard library only, Windows only (``GlobalMemoryStatusEx``). Usage, from anywhere::

    python -I <this file> LABEL URL MODEL [--workers 4]
    python -I <this file> --mem        # one memory line, no call
    python -I <this file> --selftest   # payloads and pack only, no call
"""

import argparse
import concurrent.futures as cf
import ctypes
import datetime
import importlib.util
import json
import os
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

# four levels up: scripts / alpie_seed_eval_po2026 / _iteration_log / myia_vllm
ROOT = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")
)
PACK = os.path.join(ROOT, "myia_vllm/scripts/testing/corpus/real_tasks_pack.json")
BENCH = os.path.join(ROOT, "myia_vllm/scripts/testing/real_task_bench.py")
OUT = os.path.join(ROOT, ".tmp/s6")  # git-ignored scratch of the seat
AVAIL_FLOOR_GIB = 1.5  # stop condition of the pre-registration (during a call)
NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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
        "phys_in_use_pct": m.dwMemoryLoad,
        "commit_pct": 100.0
        * (m.ullTotalPageFile - m.ullAvailPageFile)
        / m.ullTotalPageFile,
    }


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.stop = threading.Event()
        self.min_avail, self.max_commit, self.n = None, None, 0

    def run(self):
        while not self.stop.is_set():
            r = mem()
            self.min_avail = (
                r["avail_gib"]
                if self.min_avail is None
                else min(self.min_avail, r["avail_gib"])
            )
            self.max_commit = (
                r["commit_pct"]
                if self.max_commit is None
                else max(self.max_commit, r["commit_pct"])
            )
            self.n += 1
            self.stop.wait(0.5)


def post(url, payload, timeout=180):
    """Rend (status, json, durée) ; une erreur réseau rend (0, {"error": …}, durée)."""
    req = urllib.request.Request(
        url.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    try:
        with NOPROXY.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read()), time.perf_counter() - t0
    except urllib.error.HTTPError as e:
        try:
            body = json.loads(e.read())
        except Exception:  # noqa: BLE001
            body = {"error": "non-JSON body"}
        return e.code, body, time.perf_counter() - t0
    except Exception as e:  # noqa: BLE001
        return 0, {"error": repr(e)[:200]}, time.perf_counter() - t0


def f(name, desc, params, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {
                "type": "object",
                "properties": params,
                "required": required,
            },
        },
    }


S_CITY = {"type": "string", "description": "City name"}
TOOL_TASKS = [
    {
        "q": "What is the weather in Paris? Give it in celsius. Use the tool.",
        "tools": [
            f(
                "get_weather",
                "Current weather for a city",
                {"city": S_CITY, "unit": {"type": "string", "enum": ["c", "f"]}},
                ["city", "unit"],
            )
        ],
        "name": "get_weather",
        "args": {"city": "Paris", "unit": "c"},
    },
    {
        "q": "Use the add tool to compute 17 + 25.",
        "tools": [
            f(
                "add",
                "Adds two integers",
                {"a": {"type": "integer"}, "b": {"type": "integer"}},
                ["a", "b"],
            )
        ],
        "name": "add",
        "args": {"a": 17, "b": 25},
    },
    {
        "q": "What time is it in Europe/Paris? Use the tool.",
        "tools": [
            f("get_weather", "Current weather for a city", {"city": S_CITY}, ["city"]),
            f(
                "get_time",
                "Current time in an IANA time zone",
                {"timezone": {"type": "string"}},
                ["timezone"],
            ),
        ],
        "name": "get_time",
        "args": {"timezone": "Europe/Paris"},
    },
    {
        "q": "Find flights from Lyon to Oslo on 2027-01-12.",
        "tools": [
            f(
                "search_flights",
                "Searches flights",
                {
                    "from": {"type": "string"},
                    "to": {"type": "string"},
                    "date": {"type": "string", "description": "YYYY-MM-DD"},
                },
                ["from", "to", "date"],
            ),
            f(
                "book_flight",
                "Books a flight by its id",
                {"flight_id": {"type": "string"}},
                ["flight_id"],
            ),
        ],
        "name": "search_flights",
        "args": {"from": "Lyon", "to": "Oslo", "date": "2027-01-12"},
    },
    {
        "q": "Create a task titled 'Write report', due 2027-02-01, with high priority.",
        "tools": [
            f(
                "create_task",
                "Creates a task",
                {
                    "title": {"type": "string"},
                    "due_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                },
                ["title", "due_date", "priority"],
            )
        ],
        "name": "create_task",
        "args": {"title": "Write report", "due_date": "2027-02-01", "priority": "high"},
    },
    {
        "q": (
            "Send an email to bob@example.org with subject 'Hello' "
            "and body 'See you tomorrow'."
        ),
        "tools": [
            f(
                "send_email",
                "Sends an email",
                {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                ["to", "subject", "body"],
            )
        ],
        "name": "send_email",
        "args": {
            "to": "bob@example.org",
            "subject": "Hello",
            "body": "See you tomorrow",
        },
    },
    {
        "q": "Look up order 48213.",
        "tools": [
            f(
                "lookup_order",
                "Looks up an order by its numeric id",
                {"order_id": {"type": "integer"}},
                ["order_id"],
            )
        ],
        "name": "lookup_order",
        "args": {"order_id": 48213},
    },
    {
        "q": "Convert 250 USD to EUR.",
        "tools": [
            f(
                "convert_currency",
                "Converts an amount",
                {
                    "amount": {"type": "number"},
                    "from": {"type": "string"},
                    "to": {"type": "string"},
                },
                ["amount", "from", "to"],
            ),
            f(
                "get_exchange_rate",
                "Rate between two currencies",
                {"base": {"type": "string"}, "quote": {"type": "string"}},
                ["base", "quote"],
            ),
        ],
        "name": "convert_currency",
        "args": {"amount": 250, "from": "USD", "to": "EUR"},
    },
]
RATE_PROMPT = "Count from 1 to 300, one integer per line, nothing else."


def base(model, content, max_tokens):
    return {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
        "chat_template_kwargs": {"enable_thinking": False},
    }


def s3_rate(url, model):
    st, d, dt = post(url, base(model, RATE_PROMPT, 200))
    if st != 200:
        return {"status": st, "dt": dt, "error": d.get("error")}
    u = d.get("usage") or {}
    n = u.get("completion_tokens")
    ch = d["choices"][0]
    return {
        "status": st,
        "dt": round(dt, 2),
        "completion_tokens": n,
        "finish_reason": ch.get("finish_reason"),
        "prompt_tokens": u.get("prompt_tokens"),
        "tok_per_s": round(n / dt, 1) if n and dt else None,
    }


def s4_tools(url, model):
    rows = []
    for i, t in enumerate(TOOL_TASKS):
        p = base(model, t["q"], 300)
        p["tools"] = t["tools"]
        p["tool_choice"] = "auto"
        st, d, dt = post(url, p)
        row = {
            "i": i,
            "status": st,
            "dt": round(dt, 2),
            "expect": [t["name"], t["args"]],
        }
        if st != 200:
            row.update(exact=False, why=f"http {st}", detail=str(d.get("error"))[:160])
        else:
            msg = d["choices"][0]["message"]
            tcs = msg.get("tool_calls") or []
            if not tcs:
                row.update(
                    exact=False,
                    why="no tool call",
                    detail=(msg.get("content") or "")[:160].replace("\n", " "),
                )
            else:
                fn = tcs[0].get("function") or {}
                try:
                    args = json.loads(fn.get("arguments") or "")
                except Exception:  # noqa: BLE001
                    args = None
                ok = fn.get("name") == t["name"] and args == t["args"]
                row.update(
                    exact=ok,
                    got=[fn.get("name"), args],
                    n_tool_calls=len(tcs),
                    why="ok"
                    if ok
                    else (
                        "wrong name"
                        if fn.get("name") != t["name"]
                        else "wrong arguments"
                    ),
                )
        rows.append(row)
        extra = (
            ""
            if row["exact"]
            else json.dumps(row.get("got", row.get("detail")), ensure_ascii=False)[:140]
        )
        flag = "OK  " if row["exact"] else "FAIL"
        print(f"  tool {i} {flag} {row['why']} {extra}", flush=True)
    return {
        "n": len(rows),
        "exact": sum(1 for r in rows if r["exact"]),
        "rows": rows,
        "http_failed": sum(1 for r in rows if r["status"] != 200),
    }


def s2_concurrent(url, model, workers, bench):
    tasks = bench.load_pack(PACK)

    def one(t):
        st, d, dt = post(url, base(model, t["prompt"], 400))
        row = {"cat": t["cat"], "dt": round(dt, 2), "status": st}
        if st != 200:
            row.update(
                ok=False,
                detail=f"appel en échec http {st}",
                err=str(d.get("error"))[:160],
            )
        else:
            out = bench.strip_thinking(d["choices"][0]["message"]["content"] or "")
            ok, detail = bench.CHECKERS[t["checker"]](out, t["oracle"])
            row.update(
                ok=ok,
                detail=detail,
                err=None,
                finish_reason=d["choices"][0].get("finish_reason"),
                completion_tokens=(d.get("usage") or {}).get("completion_tokens"),
            )
        return row

    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(one, tasks))
    el = time.perf_counter() - t0
    cats = {}
    for r in rows:
        c = cats.setdefault(r["cat"], {"n": 0, "ok": 0})
        c["n"] += 1
        c["ok"] += int(r["ok"])
    dts = [r["dt"] for r in rows]
    return {
        "workers": workers,
        "n": len(rows),
        "ok": sum(1 for r in rows if r["ok"]),
        "elapsed_s": round(el, 1),
        "failed": sum(1 for r in rows if r["err"]),
        "cut": sum(1 for r in rows if r.get("finish_reason") == "length"),
        "dt_median": round(statistics.median(dts), 3),
        "dt_max": max(dts),
        "completion_tokens": sum(r.get("completion_tokens") or 0 for r in rows),
        "tok_per_s": round(sum(r.get("completion_tokens") or 0 for r in rows) / el, 1)
        if el
        else None,
        "by_cat": cats,
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("label", nargs="?")
    ap.add_argument("url", nargs="?")
    ap.add_argument("model", nargs="?")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--mem", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.mem:
        print(json.dumps(mem()))
        return 0
    spec = importlib.util.spec_from_file_location("rtb", BENCH)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    tasks = bench.load_pack(PACK)
    if a.selftest:
        bad = [
            i
            for i, t in enumerate(TOOL_TASKS)
            if t["name"] not in [x["function"]["name"] for x in t["tools"]]
        ]
        for t in TOOL_TASKS:  # every payload must serialize
            json.dumps(
                dict(base("m", t["q"], 300), tools=t["tools"], tool_choice="auto")
            )
        keys = sorted({t["checker"] for t in tasks})
        msg = f"selftest OK: pack {len(tasks)} tasks, tool tasks {len(TOOL_TASKS)}, "
        print(msg + f"malformed {bad}, checkers {keys}")
        return 0 if not bad and len(tasks) == 40 else 1
    if not (a.label and a.url and a.model):
        ap.error("label, url and model are required")
    res = {
        "label": a.label,
        "url": a.url,
        "model": a.model,
        "at": datetime.datetime.now(datetime.UTC).isoformat(),
        "mem_start": mem(),
        "avail_floor_gib": AVAIL_FLOOR_GIB,
    }
    smp = Sampler()
    smp.start()
    try:
        print("S3 rate:", flush=True)
        res["s3_rate"] = s3_rate(a.url, a.model)
        print("  ", json.dumps(res["s3_rate"]), flush=True)
        res["mem_after_s3"] = mem()
        print("  mem:", json.dumps(res["mem_after_s3"]), flush=True)
        if res["mem_after_s3"]["avail_gib"] < AVAIL_FLOOR_GIB:
            res["abort"] = "avail memory below floor after S3"
        if "abort" not in res:
            print("S4 tools:", flush=True)
            res["s4_tools"] = s4_tools(a.url, a.model)
            s4 = res["s4_tools"]
            print(
                f"  exact {s4['exact']}/{s4['n']}, http failed {s4['http_failed']}",
                flush=True,
            )
            res["mem_after_s4"] = mem()
            print("  mem:", json.dumps(res["mem_after_s4"]), flush=True)
            if res["mem_after_s4"]["avail_gib"] < AVAIL_FLOOR_GIB:
                res["abort"] = "avail memory below floor after S4"
        if "abort" not in res:
            print(f"S2 concurrency x{a.workers}:", flush=True)
            res["s2_concurrent"] = s2_concurrent(a.url, a.model, a.workers, bench)
            c = {
                k: v
                for k, v in res["s2_concurrent"].items()
                if k not in ("rows", "by_cat")
            }
            print(
                "  ",
                json.dumps(c),
                "by_cat",
                json.dumps(res["s2_concurrent"]["by_cat"]),
                flush=True,
            )
            res["mem_after_s2"] = mem()
    finally:
        smp.stop.set()
        smp.join(timeout=2)
        res["sampler"] = {
            "n": smp.n,
            "min_avail_gib": round(smp.min_avail, 2)
            if smp.min_avail is not None
            else None,
            "max_commit_pct": round(smp.max_commit, 2)
            if smp.max_commit is not None
            else None,
        }
        stamp = datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%SZ")
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, f"service_qual_{a.label}_{stamp}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        print("sampler:", json.dumps(res["sampler"]), "->", path, flush=True)
    return 3 if "abort" in res else 0


if __name__ == "__main__":
    sys.exit(main())
