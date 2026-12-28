# -*- coding: utf-8 -*-
"""rerank_bench_c199.py -- pre-registration n° 10 : the mini as a re-ranker of code-search results before a big model reads them.
Stages
  retrieve   need -> embedding (po-2023) -> best segments of the seat's code collection -> 15 candidate files (score, excerpt)
  probe      three one-token calls to a big-model endpoint : how its first token answers (reasoning on or off)
  judge      each (need, candidate) judged one token yes/no by an arm ; rows appended to a JSONL, resumable
  analyze    orders, rank of the oracle, tokens of the files read before the oracle, exact paired tests
Keys are read in process and never printed. Read only on every server. Standard library only.
usage : python -I .tmp/s6/rerank_bench_c199.py retrieve
        python -I .tmp/s6/rerank_bench_c199.py probe
        python -I .tmp/s6/rerank_bench_c199.py judge mini_path[,mini_ex[,muse_ex]]
        python -I .tmp/s6/rerank_bench_c199.py analyze"""
import concurrent.futures
import ctypes
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import threading
import time

ROOT = "D:/Dev/vllm"
S6 = ROOT + "/.tmp/s6"
LOT = S6 + "/rerank-needs-c199.json"
LOT_SHA = "c4b426b7c652bef8824aeaa8d086930239b4662cb086b3b4d978a64116e8ed11"
CANDS = S6 + "/rerank-cands-c199.json"
JUDGE = S6 + "/rerank-judge-c199.jsonl"
ANALYSIS = S6 + "/rerank-analysis-c199.json"
COLL = "ws-fc1a37694049b210"
EMB_MODEL = "qwen3-4b-awq-embedding"
MINI, MINI_MODEL = "http://127.0.0.1:5027", "alpie-seed-q4"
MUSE, MUSE_MODEL = "http://127.0.0.1:5002", "qwen4-35b-a3b"
K, RAW, MIN_SCORE, EXCERPT_CHARS = 15, 80, 0.5, 600
TOP_LP = 10
READ_LINES, READ_TOKENS = 2000, 25000
AVAIL_FLOOR_GIB = 1.5          # stop condition of the pre-registration
PROD_RUNNING_MAX = 12          # arm muse_ex waits while the prod engine runs more requests than this
MUSE_KW = {"reasoning_effort": "none"}   # set by the probe stage ; recorded in each muse row
ARMS = {  # name: (endpoint, with_excerpt, in_flight, needs)
    "mini_path": ("mini", False, 4, "all"),
    "mini_ex": ("mini", True, 4, "all"),
    "muse_ex": ("muse", True, 2, "odd"),
}

_spec = importlib.util.spec_from_file_location("vigie", ROOT + "/myia_vllm/scripts/testing/vigie_po2026_probe.py")
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)
_emb = v.load_env(v.DEFAULT_ENV_EMB)
VK, QK = _emb.get("VLLM_API_KEY", ""), _emb.get("QDRANT_API_KEY", "")


def _first_key(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                return line.split()[0]
    return None


def _prod_key():
    with open(ROOT + "/myia_vllm/.env", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("VLLM_API_KEY_MEDIUM=") and not line.startswith("#"):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


MINI_K = _first_key(r"C:\Production\vllm-po2026\alpie-seed\api-keys.txt")
MUSE_K = None   # set by route_muse() : the seat's route to the production engine lives in the sk-agent config, not on this disk
NOPROXY = v.NOPROXY


def route_muse(model_hint="muse"):
    """(base_url, key) of the seat's route to the production model, from the model entries of the sk-agent config.
    Same rule as harness_select_run.resolve_route. Prints and returns nothing when no route is usable."""
    global MUSE, MUSE_K
    cfg = os.environ.get("RERANK_KEY_CONFIG", "")
    if not cfg or not os.path.isfile(cfg):
        return None
    entries = json.load(open(cfg, encoding="utf-8")).get("models", [])
    if isinstance(entries, dict):
        entries = [dict(value, id=key) if isinstance(value, dict) else {"id": key} for key, value in entries.items()]
    for e in entries:
        ident = str(e.get("id", "")) + "|" + str(e.get("model_id", ""))
        if model_hint not in ident.lower():
            continue
        key = e.get("api_key") or os.environ.get(e.get("api_key_env") or "", "")
        if key and "YOUR_" not in key and "<" not in key and e.get("base_url"):
            MUSE, MUSE_K = e["base_url"].rstrip("/"), key
            return MUSE
    return None


def post(base, path, key, payload, timeout=120):
    hdr = {"Content-Type": "application/json", "Authorization": "Bearer " + (key or "")}
    s, b, dt = v.req("POST", base + path, hdr, data=json.dumps(payload).encode("utf-8"), timeout=timeout)
    try:
        return s, json.loads(b), dt
    except ValueError:
        return s, {"error": "non-JSON body"}, dt


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def mem_avail_gib():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


SYSTEM = ("You are a code search reranker. Given a developer's need and one search result from a repository, decide "
          "whether this file is the place in the repository that fulfils the need. Answer with exactly one word: yes or no.")


def user_msg(need, cand, with_excerpt):
    if with_excerpt:
        return "Need: %s\n\nResult:\npath: %s (lines %d-%d)\n%s" % (need, cand["path"], cand["lines"][0], cand["lines"][1], cand["excerpt"])
    return "Need: %s\n\nResult:\npath: %s" % (need, cand["path"])


def norm(tok):
    return (tok or "").strip().strip("`*_.,:()[]\"'").lower()


def yes_no(resp):
    """(p_yes, p_no, first_text) from the top logprobs of the first generated token."""
    try:
        ch = resp["choices"][0]
        lp = ch["logprobs"]["content"][0].get("top_logprobs") or []
        text = (ch["message"].get("content") or "")[:20]
    except (KeyError, IndexError, TypeError):
        return None, None, None
    py = pn = 0.0
    for t in lp:
        w = norm(t.get("token"))
        if w == "yes":
            py += math.exp(t["logprob"])
        elif w == "no":
            pn += math.exp(t["logprob"])
    return py, pn, text


# ---------------------------------------------------------------- retrieve
def embed(text):
    hdr = {"Content-Type": "application/json", "Authorization": "Bearer " + VK}
    s, b, dt = v.req("POST", v.LAN_EMB + "/v1/embeddings", hdr,
                     data=json.dumps({"input": text, "model": EMB_MODEL}).encode("utf-8"), timeout=60)
    if s != 200:
        raise SystemExit("embeddings HTTP %s" % s)
    return json.loads(b)["data"][0]["embedding"], dt


def query(vec, limit=RAW):
    hdr = {"api-key": QK}
    body = {"query": vec, "limit": limit, "with_payload": True, "score_threshold": MIN_SCORE}
    s, b, dt = v.req("POST", v.QDRANT_LAN + "/collections/" + COLL + "/points/query", hdr,
                     data=json.dumps(body).encode("utf-8"), timeout=90)
    if s != 200:
        raise SystemExit("qdrant HTTP %s" % s)
    return json.loads(b)["result"]["points"], dt


def snippet(path, start, end):
    with open(ROOT + "/" + path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().split("\n")
    a = max(1, start - 5)
    b = min(len(lines), max(end, start) + 25, start + 60)
    return a, b, "\n".join(lines[a - 1:b])[:EXCERPT_CHARS]


def retrieve():
    body = open(LOT, "rb").read()
    assert hashlib.sha256(body).hexdigest() == LOT_SHA, "the lot changed"
    lot = json.loads(body)["items"]
    out, te, tq = [], 0.0, 0.0
    for it in lot:
        vec, de = embed(it["need"])
        pts, dq = query(vec)
        te, tq = te + de, tq + dq
        by, raw_rank, raw_score = {}, None, None
        for i, p in enumerate(pts, 1):
            pl = p["payload"]
            path = pl["filePath"].replace("\\", "/")
            if path == it["oracle"] and raw_rank is None:
                raw_rank, raw_score = i, round(p["score"], 6)
            d = by.setdefault(path, {"path": path, "score": p["score"], "segs": []})
            d["segs"].append((pl["startLine"], pl["endLine"]))
        files = [d for d in by.values() if os.path.isfile(ROOT + "/" + d["path"])]
        files.sort(key=lambda d: -d["score"])
        file_rank = next((i for i, d in enumerate(files, 1) if d["path"] == it["oracle"]), None)
        cands = []
        for rank, d in enumerate(files[:K], 1):
            a, b, text = snippet(d["path"], d["segs"][0][0], d["segs"][0][1])
            cands.append({"rank": rank, "path": d["path"], "score": round(d["score"], 6), "lines": [a, b], "excerpt": text})
        out.append({"id": it["id"], "key": it["key"], "need": it["need"], "oracle": it["oracle"], "raw_hits": len(pts),
                    "raw_oracle_rank": raw_rank, "raw_oracle_score": raw_score, "n_files": len(files),
                    "file_oracle_rank": file_rank, "cands": cands})
    with open(CANDS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"_doc": "candidates of pre-registration n° 10 (see .tmp/s6/prereg-n10-rerank-c199.md)",
                   "utc": now(), "collection": COLL, "k": K, "needs": out}, fh, ensure_ascii=False, indent=1)
    in15 = sum(1 for n in out if n["file_oracle_rank"] and n["file_oracle_rank"] <= K)
    print("%s needs=%d embed %.1fs qdrant %.1fs | oracle in the 15: %d | beyond (file list): %d | raw only: %d | absent: %d" % (
        now(), len(out), te, tq, in15,
        sum(1 for n in out if n["file_oracle_rank"] and n["file_oracle_rank"] > K),
        sum(1 for n in out if n["raw_oracle_rank"] and not n["file_oracle_rank"]),
        sum(1 for n in out if not n["raw_oracle_rank"])))
    for n in out:
        print("  %2d %-22s file_rank=%-4s raw_rank=%-4s score=%s hits=%s files=%s" % (
            n["id"], n["key"], n["file_oracle_rank"], n["raw_oracle_rank"], n["raw_oracle_score"], n["raw_hits"], n["n_files"]))


# ---------------------------------------------------------------- probe
def probe():
    need = "A model service crashed while idle last night. Where is the watchdog that detects an idle crash and restarts it?"
    cand = {"path": "myia_vllm/scripts/keepalive_vllm.py", "lines": [1, 30]}
    with open(ROOT + "/" + cand["path"], encoding="utf-8", errors="replace") as fh:
        cand["excerpt"] = "".join(fh.readlines()[:30])[:EXCERPT_CHARS]
    for label, kw in (("plain", None), ("reasoning_effort none", {"reasoning_effort": "none"}),
                      ("reasoning_effort low", {"reasoning_effort": "low"})):
        payload = {"model": MUSE_MODEL, "temperature": 0, "max_tokens": 1, "logprobs": True, "top_logprobs": TOP_LP,
                   "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_msg(need, cand, True)}]}
        if kw:
            payload["chat_template_kwargs"] = kw
        s, r, dt = post(MUSE, "/v1/chat/completions", MUSE_K, payload, timeout=90)
        if s != 200:
            print("%s %-22s HTTP %s %.2fs %s" % (now(), label, s, dt, json.dumps(r)[:300]))
            continue
        ch = r["choices"][0]
        lps = (ch.get("logprobs") or {}).get("content") or []
        top = [{"t": t.get("token"), "p": round(math.exp(t["logprob"]), 4)} for t in (lps[0].get("top_logprobs") or [])[:6]] if lps else []
        py, pn, text = yes_no(r)
        print("%s %-22s HTTP %s %.2fs text=%r p_yes=%s p_no=%s usage=%s top=%s" % (
            now(), label, s, dt, text, None if py is None else round(py, 4), None if pn is None else round(pn, 4),
            json.dumps(r.get("usage"))[:140], json.dumps(top)))


# ---------------------------------------------------------------- judge
def prod_running():
    hdr = {"Authorization": "Bearer " + (MUSE_K or "")}
    s, b, dt = v.req("GET", MUSE + "/metrics", hdr, timeout=20)
    vals = []
    for line in b.decode("utf-8", "replace").split("\n"):
        if line.startswith("vllm:num_running_reqs{"):
            try:
                vals.append(float(line.rsplit(" ", 1)[1]))
            except (IndexError, ValueError):
                pass
    return (s, vals)


def judge(arms):
    cands = json.load(open(CANDS, encoding="utf-8"))["needs"]
    done = set()
    if os.path.exists(JUDGE):
        with open(JUDGE, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                    done.add((r["arm"], r["id"], r["rank"]))
                except ValueError:
                    pass
    abort = threading.Event()
    lock = threading.Lock()
    stats = {}
    stop_min = [None]

    def sampler():
        mn = None
        while not abort.is_set():
            a = mem_avail_gib()
            mn = a if mn is None else min(mn, a)
            stop_min[0] = mn
            if a < AVAIL_FLOOR_GIB:
                abort.set()
            abort.wait(0.5)
    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    wall0 = time.perf_counter()
    for arm in arms:
        ep_, with_x, infl, needs = ARMS[arm]
        base, model, key = (MINI, MINI_MODEL, MINI_K) if ep_ == "mini" else (MUSE, MUSE_MODEL, MUSE_K)
        if ep_ == "muse":
            waited = 0
            while True:
                s, vals = prod_running()
                running = max(vals) if vals else None
                print("%s arm=%s prod running=%s (HTTP %s)" % (now(), arm, running, s))
                if running is not None and running <= PROD_RUNNING_MAX:
                    break
                if waited >= 600:
                    print("%s arm=%s NOT RUN : prod busier than %s for 10 min" % (now(), arm, PROD_RUNNING_MAX))
                    running = None
                    break
                abort.wait(60)
                waited += 60
            if abort.is_set():
                break
        jobs = []
        for n in cands:
            if needs == "odd" and n["id"] % 2 == 0:
                continue
            for c in n["cands"]:
                if (arm, n["id"], c["rank"]) not in done:
                    jobs.append((n, c))
        st = stats[arm] = {"jobs": len(jobs), "ok": 0, "err": 0, "stopped": 0, "prompt_tokens": 0, "completion_tokens": 0,
                           "cached": 0, "dts": [], "t0": now()}
        print("%s arm=%s jobs=%d in_flight=%d" % (now(), arm, len(jobs), infl))
        if not jobs:
            continue
        recent = []      # last 50 outcomes, for the stop condition

        def work(job):
            n, c = job
            if abort.is_set():
                return "stopped"
            payload = {"model": model, "temperature": 0, "max_tokens": 1, "logprobs": True, "top_logprobs": TOP_LP,
                       "messages": [{"role": "system", "content": SYSTEM},
                                    {"role": "user", "content": user_msg(n["need"], c, with_x)}]}
            payload["chat_template_kwargs"] = {"enable_thinking": False} if ep_ == "mini" else MUSE_KW
            try:
                s, r, dt = post(base, "/v1/chat/completions", key, payload, timeout=120)
            except Exception as e:  # noqa: BLE001
                s, r, dt = 0, {"error": repr(e)[:200]}, 0.0
            py, pn, text = yes_no(r) if s == 200 else (None, None, None)
            u = r.get("usage") or {} if s == 200 else {}
            row = {"arm": arm, "id": n["id"], "rank": c["rank"], "path": c["path"], "utc": now(), "http": s,
                   "p_yes": py, "p_no": pn, "text": text, "dt": round(dt, 4),
                   "pt": u.get("prompt_tokens"), "ct": u.get("completion_tokens"),
                   "cached": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                   "kw": payload["chat_template_kwargs"]}
            if s == 200 and "error" in r:
                row["http"], row["err"] = 0, str(r["error"])[:200]
            with lock:
                with open(JUDGE, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                if row["http"] == 200:
                    st["ok"] += 1
                    st["prompt_tokens"] += row["pt"] or 0
                    st["completion_tokens"] += row["ct"] or 0
                    st["cached"] += row["cached"] or 0
                    st["dts"].append(dt)
                    recent.append(True)
                else:
                    st["err"] += 1
                    recent.append(False)
                    if ep_ == "muse" and s >= 500:
                        abort.set()
                del recent[:-50]
                if ep_ == "mini" and len(recent) == 50 and recent.count(False) > 1:
                    abort.set()
            return "ok" if row["http"] == 200 else "err"

        with concurrent.futures.ThreadPoolExecutor(max_workers=infl) as ex:
            for res in ex.map(work, jobs):
                if res == "stopped":
                    st["stopped"] += 1
        st["wall_s"] = round(time.perf_counter() - wall0, 1)
        st["min_avail_gib"] = None if stop_min[0] is None else round(stop_min[0], 2)
        st["aborted"] = abort.is_set()
        dts = sorted(st["dts"])
        st["dt_p50"] = round(dts[len(dts) // 2], 3) if dts else None
        st["dt_p95"] = round(dts[int(len(dts) * 0.95) - (1 if len(dts) >= 20 else 0)], 3) if dts else None
        print("%s arm=%s %s" % (now(), arm, json.dumps({k: st[k] for k in (
            "jobs", "ok", "err", "stopped", "prompt_tokens", "completion_tokens", "cached", "dt_p50", "dt_p95",
            "wall_s", "min_avail_gib", "aborted")})))
        if abort.is_set():
            print("%s STOP condition reached ; arms not run : %s" % (now(), [a for a in arms[arms.index(arm) + 1:]]))
            break
    abort.set()


# ---------------------------------------------------------------- analyze
_TOK = {}


def n_tokens(text):
    s, r, dt = post(MINI, "/tokenize", MINI_K, {"content": text}, timeout=60)
    if s != 200:
        return None
    return len(r.get("tokens") or [])


def read_cost(path):
    if path not in _TOK:
        with open(ROOT + "/" + path, encoding="utf-8", errors="replace") as fh:
            head = "".join(fh.readlines()[:READ_LINES])
        n = n_tokens(head)
        _TOK[path] = {"tokens": (READ_TOKENS if n is None else min(n, READ_TOKENS)), "approx": n is None}
    return _TOK[path]["tokens"]


def fuse_rrf(search_ranks, mini_ranks, k=60):
    out = []
    for i in range(len(search_ranks)):
        s = (1.0 / (k + search_ranks[i]) if search_ranks[i] else 0.0) + \
            (1.0 / (k + mini_ranks[i]) if mini_ranks[i] else 0.0)
        out.append((i, s))
    out.sort(key=lambda t: (-t[1], t[0]))
    return [i for i, _ in out]


def order_of(n, arm, sc):
    """Ranks (search rank of each candidate), in the order the arm proposes."""
    if arm == "search":
        return [c["rank"] for c in n["cands"]]
    if arm.endswith("_rrf"):
        base_arm = arm[:-4]
        mini = order_of(n, base_arm, sc)
        pos = {rk: i for i, rk in enumerate(mini, 1)}
        fused = fuse_rrf([c["rank"] for c in n["cands"]], [pos[c["rank"]] for c in n["cands"]])
        return [n["cands"][i]["rank"] for i in fused]

    def key(c):
        s = sc.get((arm, n["id"], c["rank"]))
        if s is None:
            return (0.5, c["rank"])
        return (-s[0], c["rank"])
    return [c["rank"] for c in sorted(n["cands"], key=key)]


def sign_test(w, l):
    n = w + l
    if n == 0:
        return 1.0
    k = min(w, l)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def analyze():
    cands = json.load(open(CANDS, encoding="utf-8"))["needs"]
    sc = {}
    with open(JUDGE, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("http") != 200:
                continue
            if r["p_yes"] is None:
                continue
            tot = r["p_yes"] + r["p_no"]
            s = 0.5 if tot <= 0 else r["p_yes"] / tot
            sc[(r["arm"], r["id"], r["rank"])] = (s, r["p_yes"], r["p_no"], tot <= 0)
    arms = ["search"] + [a for a in ("mini_path", "mini_ex", "muse_ex") if any(k[0] == a for k in sc)] + ["mini_ex_rrf"]
    cost = {}
    for n in cands:
        for c in n["cands"]:
            if c["path"] not in cost:
                cost[c["path"]] = read_cost(c["path"])
    res, detail = {}, []
    for arm in arms:
        rows = []
        for n in cands:
            if arm != "search" and not any(k[0] == arm.split("_rrf")[0] and k[1] == n["id"] for k in sc):
                continue
            o = order_of(n, arm, sc)
            pos = next((i for i, rk in enumerate(o, 1) if n["cands"][rk - 1]["path"] == n["oracle"]), None)
            before = o if pos is None else o[:pos - 1]
            tok = sum(cost[n["cands"][rk - 1]["path"]] for rk in before)
            rows.append((n["id"], pos, tok))
        m = {"needs": len(rows),
             "r1": sum(1 for _, p, _ in rows if p == 1) / len(rows),
             "r3": sum(1 for _, p, _ in rows if p is not None and p <= 3) / len(rows),
             "mrr": sum(1.0 / p if p else 0.0 for _, p, _ in rows) / len(rows),
             "tok_before_mean": sum(t for _, _, t in rows) / len(rows),
             "found": sum(1 for _, p, _ in rows if p is not None)}
        res[arm] = {k: (round(x, 4) if isinstance(x, float) else x) for k, x in m.items()}
        res[arm]["rows"] = rows
    ref = {i: (p, t) for i, p, t in res["search"]["rows"]}
    for arm in arms[1:]:
        rows = res[arm]["rows"]
        w = sum(1 for i, p, _ in rows if (p or 99) < (ref[i][0] or 99))
        l = sum(1 for i, p, _ in rows if (p or 99) > (ref[i][0] or 99))
        b = sum(1 for i, p, _ in rows if p is not None and p <= 3 and not (ref[i][0] is not None and ref[i][0] <= 3))
        c_ = sum(1 for i, p, _ in rows if ref[i][0] is not None and ref[i][0] <= 3 and not (p is not None and p <= 3))
        s_rows = [ref[i] for i, _, _ in rows]
        res[arm].update({"rank_wins": w, "rank_losses": l, "rank_ties": len(rows) - w - l, "sign_p": round(sign_test(w, l), 4),
                         "r3_gain": b, "r3_loss": c_, "r3_p": round(sign_test(b, c_), 4),
                         "search_mrr_same_needs": round(sum(1.0 / p if p else 0.0 for p, _ in s_rows) / len(rows), 4),
                         "search_r3_same_needs": round(sum(1 for p, _ in s_rows if p is not None and p <= 3) / len(rows), 4),
                         "search_tok_same_needs": round(sum(t for _, t in s_rows) / len(rows), 1)})
        a, s_ = res[arm], res["search"]
        if arm.startswith("mini"):
            if a["mrr"] >= 1.15 * s_["mrr"] and a["r3"] >= s_["r3"] and a["tok_before_mean"] <= 0.8 * s_["tok_before_mean"]:
                verdict = "PROMOTE"
            elif a["mrr"] <= s_["mrr"] or a["r3"] < s_["r3"]:
                verdict = "REJECT"
            else:
                verdict = "INCONCLUSIVE"
            res[arm]["verdict"] = verdict
    ut = {}
    with open(JUDGE, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            u = ut.setdefault(r["arm"], {"calls": 0, "errors": 0, "pt": 0, "ct": 0, "cached": 0, "no_yes_no": 0, "dts": [], "kw": r.get("kw")})
            u["calls"] += 1
            if r.get("http") != 200:
                u["errors"] += 1
                continue
            u["pt"] += r.get("pt") or 0
            u["ct"] += r.get("ct") or 0
            u["cached"] += r.get("cached") or 0
            u["no_yes_no"] += 1 if not (r.get("p_yes") or r.get("p_no")) else 0
            u["dts"].append(r.get("dt") or 0.0)
    for a, u in ut.items():
        d = sorted(u["dts"])
        u["dt_p50"] = round(d[len(d) // 2], 3) if d else None
        u["dt_p95"] = round(d[max(0, int(len(d) * 0.95) - 1)], 3) if d else None
        u["tok_per_need"] = round(u["pt"] / (40 if a != "muse_ex" else 20), 0)
        del u["dts"]
    approx = sum(1 for x in _TOK.values() if x["approx"])
    out = {"utc": now(), "arms": res, "usage": ut, "cost": {"files": len(cost), "approx": approx,
          "mean_read_cost": round(sum(cost.values()) / max(1, len(cost)), 0),
          "median_read_cost": sorted(cost.values())[len(cost) // 2] if cost else None}}
    with open(ANALYSIS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("%s read-cost files=%d (approx %d) mean=%s median=%s" % (now(), len(cost), approx, out["cost"]["mean_read_cost"], out["cost"]["median_read_cost"]))
    print("%-13s %5s %6s %6s %6s %9s %6s %6s %6s %7s %5s %5s %7s %s" % (
        "arm", "needs", "R@1", "R@3", "MRR", "tok bef", "found", "wins", "loss", "sign p", "r3+", "r3-", "r3 p", "verdict"))
    for arm in arms:
        a = res[arm]
        print("%-13s %5d %6.3f %6.3f %6.3f %9.0f %6d %6s %6s %7s %5s %5s %7s %s" % (
            arm, a["needs"], a["r1"], a["r3"], a["mrr"], a["tok_before_mean"], a["found"],
            a.get("rank_wins", "-"), a.get("rank_losses", "-"), a.get("sign_p", "-"), a.get("r3_gain", "-"), a.get("r3_loss", "-"),
            a.get("r3_p", "-"), a.get("verdict", "" if arm == "search" else "reference")))
    for arm, u in ut.items():
        print("usage %-9s %s" % (arm, json.dumps(u)))
    print("detail id key : search | " + " | ".join(arms[1:]))
    byid = {n["id"]: n for n in cands}
    for n in cands:
        cells = []
        for arm in arms:
            p = next((p for i, p, _ in res[arm]["rows"] if i == n["id"]), "na")
            cells.append("-" if p is None else str(p))
        print("  %2d %-22s : %s" % (n["id"], n["key"], " | ".join(cells)))


# ---------------------------------------------------------------- pre-registration n° 11 : deep list
CANDS60 = S6 + "/rerank-cands60-c199.json"
JUDGE60 = S6 + "/rerank-judge60-c199.jsonl"
ANALYSIS60 = S6 + "/rerank-analysis60-c199.json"
K60 = 60
LIST_SYSTEM = ("You are a code search reranker. Given a developer's need and a numbered list of repository files, "
               "answer with the numbers of the files most likely to contain the answer, most likely first. "
               "Answer with numbers only, separated by commas.")


def deep_retrieve():
    needs = json.load(open(CANDS, encoding="utf-8"))["needs"]
    out = []
    for n in needs:
        vec, _ = embed(n["need"])
        pts, _ = query(vec, limit=600)
        by = {}
        for p in pts:
            path = p["payload"]["filePath"].replace("\\", "/")
            d = by.setdefault(path, {"path": path, "score": p["score"]})
            d["score"] = max(d["score"], p["score"])
        files = [d for d in by.values() if os.path.isfile(ROOT + "/" + d["path"])]
        files.sort(key=lambda d: -d["score"])
        fr = next((i for i, d in enumerate(files, 1) if d["path"] == n["oracle"]), None)
        out.append({"id": n["id"], "key": n["key"], "need": n["need"], "oracle": n["oracle"], "oracle_depth_rank": fr,
                    "cands": [{"rank": i, "path": d["path"], "score": round(d["score"], 6)} for i, d in enumerate(files[:K60], 1)]})
    with open(CANDS60, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"_doc": "pre-registration n° 11 candidates (see .tmp/s6/prereg-n11-deep-c199.md)", "utc": now(), "k": K60, "needs": out}, fh, ensure_ascii=False, indent=1)
    print("%s deep needs=%d oracle in 60: %d | in 60 by depth rank: %s" % (
        now(), len(out), sum(1 for n in out if n["oracle_depth_rank"] and n["oracle_depth_rank"] <= K60),
        [n["oracle_depth_rank"] for n in out if n["oracle_depth_rank"] and n["oracle_depth_rank"] <= K60]))


def parse_numbers(text, maxn):
    out = []
    for m in re.finditer(r"\d+", text or ""):
        v = int(m.group())
        if 1 <= v <= maxn and v not in out:
            out.append(v)
    return out


def deep_judge(arms):
    needs = json.load(open(CANDS60, encoding="utf-8"))["needs"]
    done = set()
    if os.path.exists(JUDGE60):
        with open(JUDGE60, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r["arm"] == "deep60_path" and r.get("http") == 200:
                    done.add((r["id"], r["rank"]))
                elif r["arm"] == "listwise5" and r.get("http") == 200:
                    done.add(("listwise5", r["id"]))
    if "deep60_path" in arms:
        jobs = [(n, c) for n in needs for c in n["cands"] if (n["id"], c["rank"]) not in done]
        print("%s arm=deep60_path jobs=%d" % (now(), len(jobs)))
        st = {"ok": 0, "err": 0, "pt": 0, "ct": 0, "cached": 0}
        lock = threading.Lock()
        recent = []

        def work(job):
            n, c = job
            payload = {"model": MINI_MODEL, "temperature": 0, "max_tokens": 1, "logprobs": True, "top_logprobs": TOP_LP,
                       "chat_template_kwargs": {"enable_thinking": False},
                       "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_msg(n["need"], c, False)}]}
            s, r, dt = post(MINI, "/v1/chat/completions", MINI_K, payload, timeout=120)
            py, pn, text = yes_no(r) if s == 200 else (None, None, None)
            u = (r.get("usage") or {}) if s == 200 else {}
            row = {"arm": "deep60_path", "id": n["id"], "rank": c["rank"], "path": c["path"], "utc": now(), "http": s,
                   "p_yes": py, "p_no": pn, "text": text, "dt": round(dt, 4), "pt": u.get("prompt_tokens"), "ct": u.get("completion_tokens"),
                   "cached": (u.get("prompt_tokens_details") or {}).get("cached_tokens"), "score": c["score"]}
            with lock:
                with open(JUDGE60, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                if s == 200:
                    st["ok"] += 1
                    st["pt"] += row["pt"] or 0
                    st["ct"] += row["ct"] or 0
                    st["cached"] += row["cached"] or 0
                    recent.append(True)
                else:
                    st["err"] += 1
                    recent.append(False)
                del recent[:-50]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            list(ex.map(work, jobs))
        print("%s arm=deep60_path %s" % (now(), json.dumps(st)))
    if "listwise5" in arms:
        jobs = [n for n in needs if ("listwise5", n["id"]) not in done]
        print("%s arm=listwise5 jobs=%d" % (now(), len(jobs)))
        for n in jobs:
            lines = "\n".join("%d. %s" % (c["rank"], c["path"]) for c in n["cands"])
            user = "Need: %s\n\nFiles:\n%s\n\nAnswer with the 5 numbers most likely to contain the answer, most likely first, comma-separated." % (n["need"], lines)
            payload = {"model": MINI_MODEL, "temperature": 0, "max_tokens": 24, "chat_template_kwargs": {"enable_thinking": False},
                       "messages": [{"role": "system", "content": LIST_SYSTEM}, {"role": "user", "content": user}]}
            s, r, dt = post(MINI, "/v1/chat/completions", MINI_K, payload, timeout=120)
            text = ""
            try:
                text = r["choices"][0]["message"].get("content") or ""
            except Exception:  # noqa: BLE001
                pass
            parsed = parse_numbers(text, K60) if s == 200 else []
            row = {"arm": "listwise5", "id": n["id"], "utc": now(), "http": s, "text": text[:80], "parsed": parsed,
                   "dt": round(dt, 4), "pt": (r.get("usage") or {}).get("prompt_tokens") if s == 200 else None,
                   "ct": (r.get("usage") or {}).get("completion_tokens") if s == 200 else None}
            with open(JUDGE60, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("  id=%2d http=%s parsed=%s text=%r %.2fs" % (n["id"], s, parsed, text[:60], dt))


LEX_STOP = set("""with that this from into have need where which what when them they their must most than then the and for are
was out get its you your one two all any each every before after while without under over about answer answers file files
script scripts repository tool tools module modules measure measures measured bench benchmark back still also some does
does tell give tells want like made made since whether""".split())


def lex_key(w):
    if w.endswith("ies") and len(w) > 5:
        return w[:-3] + "y"
    if w.endswith("ing") and len(w) > 6:
        return w[:-3]
    if w.endswith("ed") and len(w) > 5:
        return w[:-2]
    if w.endswith("es") and len(w) > 5:
        return w[:-2]
    if w.endswith("s") and len(w) > 4:
        return w[:-1]
    return w


def lex_score(need_keys, path):
    """Number of need words (stemmed, 4 letters at least, stop words removed) met in the path tokens."""
    toks = [lex_key(w) for w in re.split(r"[^a-z0-9]+", path.lower()) if len(w) >= 3]
    n = 0
    for k in need_keys:
        if any(t == k or (len(k) >= 6 and (k in t or t in k)) for t in toks):
            n += 1
    return n


def deep_analyze():
    needs = json.load(open(CANDS60, encoding="utf-8"))["needs"]
    sc, lw = {}, {}
    for line in open(JUDGE60, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r["arm"] == "deep60_path" and r.get("http") == 200 and r.get("p_yes") is not None:
            tot = r["p_yes"] + r["p_no"]
            sc[(r["id"], r["rank"])] = 0.5 if tot <= 0 else r["p_yes"] / tot
        elif r["arm"] == "listwise5" and r.get("http") == 200:
            lw[r["id"]] = r
    cost = {}
    ARMS_D = ("search", "deep60_path", "listwise5", "lex_path")

    def rc(path):
        if path not in cost:
            cost[path] = read_cost(path)
        return cost[path]

    def order(arm, n):
        if arm == "search":
            return [c["rank"] for c in n["cands"][:15]]
        if arm == "deep60_path":
            return [c["rank"] for c in sorted(n["cands"], key=lambda c: (-sc.get((n["id"], c["rank"]), 0.5), c["rank"]))]
        if arm == "lex_path":
            keys = [lex_key(w) for w in re.split(r"[^a-z0-9]+", n["need"].lower()) if len(w) >= 4 and w not in LEX_STOP]
            return [c["rank"] for c in sorted(n["cands"], key=lambda c: (-lex_score(keys, c["path"]), c["rank"]))]
        p = lw.get(n["id"], {}).get("parsed") or []
        return p + [c["rank"] for c in n["cands"] if c["rank"] not in p]

    res = {}
    for arm in ARMS_D:
        rows, t3s = [], []
        for n in needs:
            o = order(arm, n)[:15]
            pos = next((i for i, rk in enumerate(o, 1) if n["cands"][rk - 1]["path"] == n["oracle"]), None)
            tok = sum(rc(n["cands"][rk - 1]["path"]) for rk in (o if pos is None else o[:pos - 1]))
            t3s.append(sum(rc(n["cands"][rk - 1]["path"]) for rk in o[:3]))   # policy "read the first 3, then give up"
            rows.append((n["id"], pos, tok))
        res[arm] = {"needs": len(rows), "recall15": sum(1 for _, p, _ in rows if p) ,
                    "r1": round(sum(1 for _, p, _ in rows if p == 1) / len(rows), 4),
                    "r3": round(sum(1 for _, p, _ in rows if p and p <= 3) / len(rows), 4),
                    "mrr": round(sum(1.0 / p if p else 0.0 for _, p, _ in rows) / len(rows), 4),
                    "tok_before_mean": round(sum(t for _, _, t in rows) / len(rows), 1),
                    "tok_top3_mean": round(sum(t3s) / len(rows), 1), "rows": rows}
        res[arm]["tok_per_success3"] = round(res[arm]["tok_top3_mean"] / res[arm]["r3"]) if res[arm]["r3"] else None
    ref = {i: (p, t) for i, p, t in res["search"]["rows"]}
    for arm in ARMS_D[1:]:
        rows = res[arm]["rows"]
        w = sum(1 for i, p, _ in rows if (p or 99) < (ref[i][0] or 99))
        l = sum(1 for i, p, _ in rows if (p or 99) > (ref[i][0] or 99))
        b = sum(1 for i, p, _ in rows if p and not ref[i][0])
        c_ = sum(1 for i, p, _ in rows if ref[i][0] and not p)
        a, s_ = res[arm], res["search"]
        if arm == "deep60_path" and not sc:
            verdict = "NOT RUN"
        elif arm == "lex_path":
            verdict = "control"
        elif a["recall15"] >= 20 and a["mrr"] >= 1.5 * s_["mrr"] and a["tok_before_mean"] <= 0.5 * s_["tok_before_mean"]:
            verdict = "PROMOTE"
        elif a["recall15"] <= 8 or a["mrr"] <= s_["mrr"]:
            verdict = "REJECT"
        else:
            verdict = "INCONCLUSIVE"
        res[arm].update({"rank_wins": w, "rank_losses": l, "rank_ties": len(rows) - w - l, "sign_p": round(sign_test(w, l), 4),
                         "recall_gain": b, "recall_loss": c_, "recall_p": round(sign_test(b, c_), 4), "verdict": verdict})
    lw_rows = [r for r in lw.values()]
    res["listwise5_parse"] = {"answered": len(lw_rows), "empty": sum(1 for r in lw_rows if not r["parsed"]),
                              "mean_parsed": round(sum(len(r["parsed"]) for r in lw_rows) / max(1, len(lw_rows)), 2),
                              "pt_mean": round(sum((r.get("pt") or 0) for r in lw_rows) / max(1, len(lw_rows)), 0),
                              "ct_mean": round(sum((r.get("ct") or 0) for r in lw_rows) / max(1, len(lw_rows)), 1),
                              "dt_p50": round(sorted(r["dt"] for r in lw_rows)[len(lw_rows) // 2], 3) if lw_rows else None}
    with open(ANALYSIS60, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"utc": now(), "arms": res}, fh, ensure_ascii=False, indent=1)
    print("%s read-cost files=%d" % (now(), len(cost)))
    print("%-12s %5s %8s %6s %6s %6s %9s %9s %9s %6s %5s %5s %6s %5s %5s %6s" % (
        "arm", "needs", "recall15", "R@1", "R@3", "MRR", "tok bef", "tok top3", "tok/succ", "wins", "loss", "signp", "rec+", "rec-", "recp", "verdict"))
    for arm in ARMS_D:
        a = res[arm]
        print("%-12s %5d %8s %6.3f %6.3f %6.3f %9.0f %9.0f %9s %6s %5s %5s %6s %5s %5s %6s" % (
            arm, a["needs"], a["recall15"], a["r1"], a["r3"], a["mrr"], a["tok_before_mean"], a["tok_top3_mean"],
            a["tok_per_success3"], a.get("rank_wins", "-"),
            a.get("rank_losses", "-"), a.get("sign_p", "-"), a.get("recall_gain", "-"), a.get("recall_loss", "-"),
            a.get("recall_p", "-"), a.get("verdict", "")))
    print("listwise5 parse", json.dumps(res["listwise5_parse"]))
    print("detail id key : search | deep60_path | listwise5 | lex_path")
    for n in needs:
        cells = []
        for arm in ARMS_D:
            p = next((p for i, p, _ in res[arm]["rows"] if i == n["id"]), None)
            cells.append("-" if p is None else str(p))
        print("  %2d %-22s : %s" % (n["id"], n["key"], " | ".join(cells)))


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "retrieve":
        retrieve()
    elif stage == "deepretrieve":
        deep_retrieve()
    elif stage == "deepjudge":
        deep_judge(sys.argv[2].split(",") if len(sys.argv) > 2 else ["deep60_path", "listwise5"])
    elif stage == "deepanalyze":
        deep_analyze()
    elif stage == "probe":
        probe()
    elif stage == "judge":
        arms = sys.argv[2].split(",") if len(sys.argv) > 2 else ["mini_path"]
        judge(arms)
    elif stage == "analyze":
        analyze()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
