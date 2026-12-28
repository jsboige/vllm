# -*- coding: utf-8 -*-
"""rerank_n12.py -- pre-registration n° 12 : replication of the "mini as an appoint" usage on a FRESH lot (55 needs, upstream part
of the repository).  Arms : search (reference) · lex_path (no-model control) · listwise5 (mini, ONE call per need, prompt unchanged
from n° 11).  Stages : retrieve -> judge -> analyze.  Read only on every server ; keys stay in process.  Standard library only ;
the I/O helpers come from the n° 10/11 bench module (imported by path, its main() is not run).
usage : python -I .tmp/s6/rerank_n12.py retrieve | judge | analyze"""
import hashlib
import importlib.util
import json
import os
import re
import sys

S6 = "D:/Dev/vllm/.tmp/s6"
LOT = S6 + "/rerank-needs-n12.json"
LOT_SHA = "6b7c9adf7a2f26787f9e9a51226b5920ea607bba506f8d0f68c1b9cb3cc9f397"
CANDS = S6 + "/rerank-cands-n12.json"
JUDGE = S6 + "/rerank-judge-n12.jsonl"
ANALYSIS = S6 + "/rerank-analysis-n12.json"
K60 = 60
ARMS = ("search", "lex_path", "listwise5")

_spec = importlib.util.spec_from_file_location("bench", S6 + "/rerank_bench_c199.py")
b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b)


def retrieve():
    body = open(LOT, "rb").read()
    assert hashlib.sha256(body).hexdigest() == LOT_SHA, "the lot changed"
    out = []
    for it in json.loads(body)["items"]:
        assert os.path.isfile(b.ROOT + "/" + it["oracle"]), "oracle absent: " + it["oracle"]
        vec, _ = b.embed(it["need"])
        pts, _ = b.query(vec, limit=600)
        by = {}
        for p in pts:
            path = p["payload"]["filePath"].replace("\\", "/")
            d = by.setdefault(path, {"path": path, "score": p["score"]})
            d["score"] = max(d["score"], p["score"])
        files = [d for d in by.values() if os.path.isfile(b.ROOT + "/" + d["path"])]
        files.sort(key=lambda d: -d["score"])
        fr = next((i for i, d in enumerate(files, 1) if d["path"] == it["oracle"]), None)
        out.append({"id": it["id"], "key": it["key"], "need": it["need"], "oracle": it["oracle"], "oracle_depth_rank": fr,
                    "cands": [{"rank": i, "path": d["path"], "score": round(d["score"], 6)} for i, d in enumerate(files[:K60], 1)]})
    with open(CANDS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"_doc": "candidates of pre-registration n° 12 (see .tmp/s6/prereg-n12-replication-c199.md)",
                   "utc": b.now(), "k": K60, "needs": out}, fh, ensure_ascii=False, indent=1)
    print("%s needs=%d oracle in the 60: %d | depth ranks of those: %s" % (
        b.now(), len(out), sum(1 for n in out if n["oracle_depth_rank"] and n["oracle_depth_rank"] <= K60),
        [n["oracle_depth_rank"] for n in out if n["oracle_depth_rank"] and n["oracle_depth_rank"] <= K60]))
    print("absent from the 600 segments: %s" % [n["id"] for n in out if not n["oracle_depth_rank"]])
    print("deeper than 60: %s" % [(n["id"], n["oracle_depth_rank"]) for n in out if n["oracle_depth_rank"] and n["oracle_depth_rank"] > K60])


def judge():
    needs = json.load(open(CANDS, encoding="utf-8"))["needs"]
    done = set()
    if os.path.exists(JUDGE):
        with open(JUDGE, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r["arm"] == "listwise5" and r.get("http") == 200:
                    done.add(r["id"])
    jobs = [n for n in needs if n["id"] not in done]
    print("%s arm=listwise5 jobs=%d mem_avail=%.2f GiB" % (b.now(), len(jobs), b.mem_avail_gib()))
    st = {"ok": 0, "err": 0, "pt": 0, "ct": 0}
    recent = []
    for n in jobs:
        if b.mem_avail_gib() < b.AVAIL_FLOOR_GIB:
            print("%s STOP pre-registered condition : available memory %.2f GiB < %.1f" % (b.now(), b.mem_avail_gib(), b.AVAIL_FLOOR_GIB))
            break
        if len(recent) >= 50 and recent[-50:].count(False) > 1:
            print("%s STOP pre-registered condition : more than 2 % HTTP errors on 50 calls" % b.now())
            break
        lines = "\n".join("%d. %s" % (c["rank"], c["path"]) for c in n["cands"])
        user = "Need: %s\n\nFiles:\n%s\n\nAnswer with the 5 numbers most likely to contain the answer, most likely first, comma-separated." % (
            n["need"], lines)
        payload = {"model": b.MINI_MODEL, "temperature": 0, "max_tokens": 24, "chat_template_kwargs": {"enable_thinking": False},
                   "messages": [{"role": "system", "content": b.LIST_SYSTEM}, {"role": "user", "content": user}]}
        s, r, dt = b.post(b.MINI, "/v1/chat/completions", b.MINI_K, payload, timeout=120)
        text = ""
        try:
            text = r["choices"][0]["message"].get("content") or ""
        except Exception:  # noqa: BLE001
            pass
        parsed = b.parse_numbers(text, K60) if s == 200 else []
        row = {"arm": "listwise5", "id": n["id"], "utc": b.now(), "http": s, "text": text[:80], "parsed": parsed, "dt": round(dt, 4),
               "pt": (r.get("usage") or {}).get("prompt_tokens") if s == 200 else None,
               "ct": (r.get("usage") or {}).get("completion_tokens") if s == 200 else None}
        with open(JUDGE, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        recent.append(s == 200)
        del recent[:-50]
        if s == 200:
            st["ok"] += 1
            st["pt"] += row["pt"] or 0
            st["ct"] += row["ct"] or 0
        else:
            st["err"] += 1
        print("  id=%2d http=%s parsed=%s text=%r %.2fs" % (n["id"], s, parsed, text[:60], dt))
    print("%s arm=listwise5 %s" % (b.now(), json.dumps(st)))


def analyze():
    needs = json.load(open(CANDS, encoding="utf-8"))["needs"]
    lw = {}
    if os.path.exists(JUDGE):
        with open(JUDGE, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r["arm"] == "listwise5" and r.get("http") == 200:
                    lw[r["id"]] = r

    def order(arm, n):
        if arm == "search":
            return [c["rank"] for c in n["cands"]]
        if arm == "lex_path":
            keys = [b.lex_key(w) for w in re.split(r"[^a-z0-9]+", n["need"].lower()) if len(w) >= 4 and w not in b.LEX_STOP]
            return [c["rank"] for c in sorted(n["cands"], key=lambda c: (-b.lex_score(keys, c["path"]), c["rank"]))]
        p = lw.get(n["id"], {}).get("parsed") or []
        return p + [c["rank"] for c in n["cands"] if c["rank"] not in p]

    pos_, cost, t3 = {}, {}, {}
    for arm in ARMS:
        for n in needs:
            o = order(arm, n)
            pos_[(arm, n["id"])] = next((i for i, rk in enumerate(o, 1) if n["cands"][rk - 1]["path"] == n["oracle"]), None)
            t3[(arm, n["id"])] = [n["cands"][rk - 1]["path"] for rk in o[:3]]

    def rc(path):
        if path not in cost:
            cost[path] = b.read_cost(path)
        return cost[path]

    ret = [n for n in needs if n["cands"] and any(c["path"] == n["oracle"] for c in n["cands"])]
    res = {"retrievable": len(ret), "needs": len(needs)}
    for arm in ARMS:
        p_all = [pos_[(arm, n["id"])] for n in needs]
        p_ret = [pos_[(arm, n["id"])] for n in ret]
        tok3 = [sum(rc(p) for p in t3[(arm, n["id"])]) for n in needs]
        r3 = sum(1 for p in p_all if p and p <= 3) / len(needs)
        res[arm] = {"r1": sum(1 for p in p_all if p == 1), "r3": sum(1 for p in p_all if p and p <= 3),
                    "recall15": sum(1 for p in p_all if p and p <= 15),
                    "mrr": round(sum(1.0 / p if p else 0.0 for p in p_all) / len(needs), 4),
                    "r1_retr": sum(1 for p in p_ret if p == 1), "r3_retr": sum(1 for p in p_ret if p and p <= 3),
                    "mrr_retr": round(sum(1.0 / p if p else 0.0 for p in p_ret) / max(1, len(p_ret)), 4),
                    "tok_top3_mean": round(sum(tok3) / len(needs), 1)}
        res[arm]["tok_per_success3"] = round(res[arm]["tok_top3_mean"] / r3) if r3 else None
    for arm, ref in (("listwise5", "search"), ("listwise5", "lex_path"), ("lex_path", "search")):
        w = sum(1 for n in needs if (pos_[(arm, n["id"])] or 99) < (pos_[(ref, n["id"])] or 99))
        l = sum(1 for n in needs if (pos_[(arm, n["id"])] or 99) > (pos_[(ref, n["id"])] or 99))
        res["%s_vs_%s" % (arm, ref)] = {"wins": w, "losses": l, "ties": len(needs) - w - l, "sign_p": round(b.sign_test(w, l), 4)}
    rows = list(lw.values())
    fails = len(needs) - sum(1 for r in rows if r["parsed"])
    res["parse"] = {"answered": len(rows), "no_number": sum(1 for r in rows if not r["parsed"]), "fails": fails,
                    "lazy_12345": sum(1 for r in rows if r["parsed"] == [1, 2, 3, 4, 5]),
                    "mean_parsed": round(sum(len(r["parsed"]) for r in rows) / max(1, len(rows)), 2),
                    "pt_mean": round(sum((r.get("pt") or 0) for r in rows) / max(1, len(rows)), 1),
                    "pt_total": sum((r.get("pt") or 0) for r in rows),
                    "ct_mean": round(sum((r.get("ct") or 0) for r in rows) / max(1, len(rows)), 1),
                    "dt_p50": round(sorted(r["dt"] for r in rows)[len(rows) // 2], 3) if rows else None,
                    "dt_total": round(sum(r["dt"] for r in rows), 1)}
    A, L, G, gl, gs = res["search"], res["lex_path"], res["listwise5"], res["listwise5_vs_lex_path"], res["listwise5_vs_search"]
    bars = {"a_fails<=3": fails <= 3, "b_r3retr>=2xA": res["retrievable"] >= 15 and G["r3_retr"] >= 2 * A["r3_retr"],
            "c_beats_lex": gl["wins"] - gl["losses"] > 0 and gl["sign_p"] < 0.05, "d_mrr>=lex": G["mrr"] >= L["mrr"]}
    if res["retrievable"] < 15:
        verdict = "INCONCLUSIVE (unreadable : fewer than 15 retrievable needs)"
    elif all(bars.values()):
        verdict = "PROMOTE"
    elif G["r3_retr"] <= A["r3_retr"] or G["mrr"] < L["mrr"]:
        verdict = "REJECT"
    else:
        verdict = "INCONCLUSIVE"
    res["bars"], res["verdict"] = bars, verdict
    with open(ANALYSIS, "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"utc": b.now(), "lot_sha": LOT_SHA, "res": res,
                   "positions": {"%s/%d" % (a, n["id"]): pos_[(a, n["id"])] for a in ARMS for n in needs}}, fh, ensure_ascii=False, indent=1)
    print("%s read-cost files=%d needs=%d retrievable=%d (oracle among the 60)" % (b.now(), len(cost), len(needs), res["retrievable"]))
    print("%-11s %4s %4s %5s %6s | %-22s | %9s %10s" % ("arm", "R@1", "R@3", "rec15", "MRR", "retrievable R@1 R@3 MRR", "tok top3", "tok/succ"))
    for arm in ARMS:
        a = res[arm]
        print("%-11s %4d %4d %5d %6.3f | %3d/%-3d %3d/%-3d %6.3f  | %9.0f %10s" % (
            arm, a["r1"], a["r3"], a["recall15"], a["mrr"], a["r1_retr"], res["retrievable"], a["r3_retr"], res["retrievable"],
            a["mrr_retr"], a["tok_top3_mean"], a["tok_per_success3"]))
    for k in ("listwise5_vs_search", "lex_path_vs_search", "listwise5_vs_lex_path"):
        print("%-22s %s" % (k, json.dumps(res[k])))
    print("parse", json.dumps(res["parse"]))
    print("bars", json.dumps(bars), "=> verdict:", verdict)
    print("detail id key : search | lex_path | listwise5   (depth rank of the oracle among the live files)")
    for n in needs:
        print("  %2d %-18s : %s   d=%s" % (n["id"], n["key"], " | ".join("-" if pos_[(a, n["id"])] is None else str(pos_[(a, n["id"])]) for a in ARMS),
                                         n["oracle_depth_rank"]))


def main():
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    if stage == "retrieve":
        retrieve()
    elif stage == "judge":
        judge()
    elif stage == "analyze":
        analyze()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
