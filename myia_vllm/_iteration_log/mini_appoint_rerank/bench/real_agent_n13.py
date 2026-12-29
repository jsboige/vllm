# -*- coding: utf-8 -*-
"""real_agent_n13.py -- pre-registration n° 13 : does the appoint of n° 12 save tokens on a REAL agent ?

Paired design on the frozen lot of n° 12 (55 needs, one oracle file each). For each need, a Haiku sub-agent
(Claude Code Agent tool, read-only agent type) receives the need and 15 repository paths :

  arm A ("search")  : the code search order, top 15 (n° 12 candidates, rank 1..15) ;
  arm B ("appoint") : the five ranks named by the mini in n° 12 (judge_n12_listwise5.jsonl), in the order it
                      named them, then the search order until 15 lines.

The two prompts differ by the ORDER of the 15 lines only. Every measure is read from the sub-agent transcripts
written by the harness (<session>/subagents/agent-*.jsonl) : per-cell answer, success against the oracle,
tool calls, files opened, tokens (usage of each assistant message), duration, model actually used.

Stages : cells | show <first> <last> | analyze.  No network, no key, no model call from this script.
usage : python -I <this> cells | show 1 6 | analyze
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime

REPO = "D:/Dev/vllm"
S6 = REPO + "/.tmp/s6"
PACK = REPO + "/myia_vllm/_iteration_log/mini_appoint_rerank"
LOT = S6 + "/rerank-needs-n12.json"
LOT_SHA = "6b7c9adf7a2f26787f9e9a51226b5920ea607bba506f8d0f68c1b9cb3cc9f397"
CANDS = S6 + "/rerank-cands-n12.json"
CANDS_SHA = "2fba49ce61b704f127979294cf0f31527b368d774c0231b64a3de3bd7f579c63"
JUDGE = PACK + "/judge_n12_listwise5.jsonl"
JUDGE_SHA = "3f4aea4344575c2ab47eb4b31437295a4dff910816edaff50f993a06675e02ed"
CELLS = S6 + "/n13-cells.json"
ANALYSIS = S6 + "/n13-analysis.json"
SUBAGENTS = r"C:\Users\jsboi\.claude\projects\d--Dev-vllm\94059c15-a1e6-45bf-bd29-eea9ac73fcb7\subagents"
MIN_PAIRS = 30
ARMS = ("A", "B")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def norm(path):
    p = (path or "").strip().strip('"').strip("'").replace("\\", "/")
    for pre in ("D:/Dev/vllm/", "d:/dev/vllm/", "./"):
        if p.startswith(pre):
            p = p[len(pre):]
    return p.lower()


def build_cells():
    assert sha(LOT) == LOT_SHA, "the lot changed"
    assert sha(CANDS) == CANDS_SHA, "the candidates changed"
    assert sha(JUDGE) == JUDGE_SHA, "the judge file changed"
    needs = json.load(open(LOT, encoding="utf-8"))["items"]
    cands = {n["id"]: n for n in json.load(open(CANDS, encoding="utf-8"))["needs"]}
    judge = {}
    for line in open(JUDGE, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            judge[r["id"]] = r["parsed"]
    out = []
    for it in needs:
        n = cands[it["id"]]
        paths = [c["path"] for c in n["cands"]]
        app = [paths[k - 1] for k in judge[it["id"]]]
        rest = [p for p in paths if p not in app]
        lists = {"A": paths[:15], "B": (app + rest)[:15]}
        for arm in ARMS:
            lst = lists[arm]
            assert len(lst) == 15 and len(set(lst)) == 15
            prompt = PROMPT.format(cell="n13-%s-%02d" % (arm, it["id"]), need=it["need"],
                                   files="\n".join("%2d. %s" % (i, p) for i, p in enumerate(lst, 1)))
            out.append({"cell": "n13-%s-%02d" % (arm, it["id"]), "id": it["id"], "arm": arm, "key": it["key"],
                        "oracle": it["oracle"], "list": lst, "oracle_in_list": it["oracle"] in lst,
                        "prompt": prompt})
    with open(CELLS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"_doc": "cells of pre-registration n° 13 (real-agent bench) ; prompt = text handed to the sub-agent",
                   "utc": now(), "lot_sha": LOT_SHA, "cands_sha": CANDS_SHA, "judge_sha": JUDGE_SHA,
                   "cells": out}, fh, ensure_ascii=False, indent=1)
    print("%s cells=%d needs=%d | oracle in list: A %d B %d" % (
        now(), len(out), len(needs),
        sum(1 for c in out if c["arm"] == "A" and c["oracle_in_list"]),
        sum(1 for c in out if c["arm"] == "B" and c["oracle_in_list"])))
    return out


PROMPT = """CELL {cell}
Repository: D:\\Dev\\vllm (read-only task: do not create, modify or delete any file; no git command that changes state).
Need: "{need}"

A code search returned these files, best first:
{files}

Task: name the ONE file that contains the implementation answering the need. You may check with Read (use offset/limit) and Grep; keep it short: at most 6 tool calls.
Final answer: on your LAST line, exactly this JSON and nothing after it: {{"path": "<repo-relative path>", "tool_calls": <n>}}"""


def now():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def show(first, last):
    cells = json.load(open(CELLS, encoding="utf-8"))["cells"]
    for c in cells:
        if first <= c["id"] <= last:
            print("=====BEGIN %s=====" % c["cell"])
            print(c["prompt"])
            print("=====END %s=====" % c["cell"])


def _text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def read_transcript(path):
    rows = []
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def cell_of(rows):
    for r in rows:
        if r.get("type") == "user":
            t = _text_of(r.get("message", {}).get("content"))
            m = re.search(r"CELL (n13-[AB]-\d\d)", t)
            if m:
                return m.group(1)
    return None


def measure(rows, cell):
    m = {"model": None, "calls": 0, "by_tool": {}, "reads": [], "in": 0, "cache_read": 0, "cache_create": 0,
         "out": 0, "answer": None, "answer_ok": False, "ts": [], "prompt_exact": None, "user_msgs": 0}
    models = set()
    for r in rows:
        ts = r.get("timestamp")
        if ts:
            m["ts"].append(ts)
        msg = r.get("message") or {}
        if r.get("type") == "assistant":
            if msg.get("model"):
                models.add(msg["model"])
            u = msg.get("usage") or {}
            m["in"] += u.get("input_tokens", 0) or 0
            m["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
            m["cache_create"] += u.get("cache_creation_input_tokens", 0) or 0
            m["out"] += u.get("output_tokens", 0) or 0
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    m["calls"] += 1
                    nm = b.get("name", "?")
                    m["by_tool"][nm] = m["by_tool"].get(nm, 0) + 1
                    if nm == "Read":
                        m["reads"].append(norm((b.get("input") or {}).get("file_path")))
                elif isinstance(b, dict) and b.get("type") == "text":
                    m["last_text"] = b.get("text", "")
        elif r.get("type") == "user":
            m["user_msgs"] += 1
    m["model"] = ",".join(sorted(models)) or None
    txt = (m.get("last_text") or "") if "last_text" in m else ""
    # the sub-agent final report is the last assistant text of the transcript ; the harness may add a closing note
    cand = None
    for line in reversed([x.strip() for x in txt.splitlines() if x.strip()]):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if isinstance(o, dict) and "path" in o:
            cand = o
            break
    if cand is None:
        hits = re.findall(r'\{"path"\s*:\s*"([^"]+)"[^}]*\}', txt)
        if hits:
            cand = {"path": hits[-1]}
    if cand is not None:
        m["answer"] = str(cand.get("path", ""))
        m["answer_tool_calls"] = cand.get("tool_calls")
    m.pop("last_text", None)
    m.pop("ts", None) if not m.get("ts") else None
    if m.get("ts"):
        m["t0"], m["t1"] = min(m["ts"]), max(m["ts"])
        try:
            fmt = "%Y-%m-%dT%H:%M:%S.%fZ"
            m["dt_s"] = round((datetime.strptime(m["t1"], fmt) - datetime.strptime(m["t0"], fmt)).total_seconds(), 1)
        except ValueError:
            m["dt_s"] = None
        m.pop("ts")
    return m


def analyze():
    cells = json.load(open(CELLS, encoding="utf-8"))["cells"]
    by_cell = {}
    names = sorted(n for n in os.listdir(SUBAGENTS) if n.startswith("agent-") and n.endswith(".jsonl")) if os.path.isdir(SUBAGENTS) else []
    for nm in names:
        fp = os.path.join(SUBAGENTS, nm)
        rows = read_transcript(fp)
        cid = cell_of(rows)
        if not cid:
            continue
        by_cell.setdefault(cid, []).append((nm, rows))
    res = []
    for c in cells:
        runs = by_cell.get(c["cell"], [])
        for k, (nm, rows) in enumerate(runs):
            m = measure(rows, c["cell"])
            m.update({"cell": c["cell"], "id": c["id"], "arm": c["arm"], "transcript": nm, "run": k + 1})
            m["ok"] = norm(m["answer"]) == norm(c["oracle"]) if m["answer"] is not None else False
            m["oracle_in_list"] = c["oracle_in_list"]
            res.append(m)
    # keep one row per cell : the first run with a parseable answer, else the first run
    pick = {}
    for r in res:
        cur = pick.get(r["cell"])
        if cur is None or (cur["answer"] is None and r["answer"] is not None):
            pick[r["cell"]] = r
    rows = list(pick.values())
    by_id = {}
    for r in rows:
        by_id.setdefault(r["id"], {})[r["arm"]] = r
    both_ans = sorted(i for i, d in by_id.items() if "A" in d and "B" in d and d["A"]["answer"] is not None
                      and d["B"]["answer"] is not None)
    # addendum 2 : a pair enters the verdict only if both cells carry the SAME read model
    paired = [i for i in both_ans if by_id[i]["A"]["model"] and by_id[i]["A"]["model"] == by_id[i]["B"]["model"]]
    mixed = [i for i in both_ans if i not in paired]

    def toks(r):
        return r["in"] + r["cache_read"] + r["cache_create"] + r["out"]

    def nc(r):  # exploratory (addendum) : tokens outside the cache
        return r["in"] + r["out"]

    def summarize(ids):
        a = [by_id[i]["A"] for i in ids]
        b = [by_id[i]["B"] for i in ids]
        sa, sb = sum(1 for r in a if r["ok"]), sum(1 for r in b if r["ok"])
        ta, tb = sum(toks(r) for r in a), sum(toks(r) for r in b)
        p = {
            "n": len(ids), "ok_A": sa, "ok_B": sb,
            "both": sum(1 for i in ids if by_id[i]["A"]["ok"] and by_id[i]["B"]["ok"]),
            "A_only": sum(1 for i in ids if by_id[i]["A"]["ok"] and not by_id[i]["B"]["ok"]),
            "B_only": sum(1 for i in ids if not by_id[i]["A"]["ok"] and by_id[i]["B"]["ok"]),
            "tok_A": ta, "tok_B": tb, "tok_ratio_B_over_A": round(tb / ta, 3) if ta else None,
            "tok_per_success_A": round(ta / sa) if sa else None, "tok_per_success_B": round(tb / sb) if sb else None,
            "nc_tok_A": sum(nc(r) for r in a), "nc_tok_B": sum(nc(r) for r in b),
            "calls_A": sum(r["calls"] for r in a), "calls_B": sum(r["calls"] for r in b),
            "reads_A": sum(len(r["reads"]) for r in a), "reads_B": sum(len(r["reads"]) for r in b),
            "dt_A": round(sum(r.get("dt_s") or 0 for r in a), 1), "dt_B": round(sum(r.get("dt_s") or 0 for r in b), 1),
            "oracle_in_list_A": sum(1 for i in ids if by_id[i]["A"]["oracle_in_list"]),
            "oracle_in_list_B": sum(1 for i in ids if by_id[i]["B"]["oracle_in_list"]),
            "ids": ids}
        bars = {"a_gain>=4": sb - sa >= 4, "b_tokens<=0.85xA": ta > 0 and tb <= 0.85 * ta}
        if p["n"] < MIN_PAIRS:
            p["verdict"] = "PILOT ONLY (fewer than %d pairs : no verdict)" % MIN_PAIRS
        elif all(bars.values()):
            p["verdict"] = "PROMOTE"
        elif sb <= sa and tb >= 0.95 * ta:
            p["verdict"] = "REJECT"
        else:
            p["verdict"] = "INCONCLUSIVE"
        p["bars"] = bars
        return p

    out = {"utc": now(), "lot_sha": LOT_SHA, "cells_total": len(cells), "runs": len(res), "cells_measured": len(rows),
           "pairs_answered": len(both_ans), "pairs_mixed_model": mixed, "pairs": len(paired),
           "transcripts_dir": SUBAGENTS, "transcripts_seen": len(names),
           "models": sorted({r["model"] for r in rows if r["model"]}), "per_cell": res}
    models = sorted({by_id[i]["A"]["model"] for i in paired}, key=lambda m: -sum(1 for i in paired if by_id[i]["A"]["model"] == m))
    out["strata"] = {m: summarize([i for i in paired if by_id[i]["A"]["model"] == m]) for m in models}
    if models:
        out["verdict_model"] = models[0]
        out["verdict"] = out["strata"][models[0]]["verdict"]
    else:
        out["verdict"] = "NO PAIR MEASURED"
    with open(ANALYSIS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("%s transcripts=%d cells=%d runs=%d pairs_answered=%d mixed_model=%s pairs=%d models=%s" % (
        out["utc"], len(names), len(cells), len(res), len(both_ans), mixed, len(paired), out["models"]))
    for m in models:
        p = dict(out["strata"][m])
        ids = p.pop("ids")
        print("STRATUM %s %s" % (m, json.dumps(p)))
        print("  bars", json.dumps(p["bars"]), "=>", p["verdict"])
    if not models:
        print(out["verdict"])
    for r in rows:
        print("  %-9s %-15s ok=%-5s calls=%d reads=%d in=%d cache=%d out=%d dt=%s ans=%s" % (
            r["cell"], r["model"], r["ok"], r["calls"], len(r["reads"]), r["in"], r["cache_read"] + r["cache_create"],
            r["out"], r.get("dt_s"), r["answer"]))


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "cells":
        build_cells()
    elif stage == "show":
        show(int(sys.argv[2]), int(sys.argv[3]))
    elif stage == "analyze":
        analyze()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
