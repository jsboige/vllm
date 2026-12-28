# -*- coding: utf-8 -*-
"""rerank_depth_c199.py -- read-only diagnostic of pre-registration n° 10 : where does the oracle stand when the
vector search is read deeper (600 segments instead of 80), and which files outrank it. No model call.
usage : python -I .tmp/s6/rerank_depth_c199.py"""
import importlib.util
import json
import os

_spec = importlib.util.spec_from_file_location("rb", "D:/Dev/vllm/.tmp/s6/rerank_bench_c199.py")
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)

lot = json.load(open(rb.CANDS, encoding="utf-8"))["needs"]
out = []
for n in lot:
    vec, _ = rb.embed(n["need"])
    hdr = {"api-key": rb.QK}
    body = {"query": vec, "limit": 600, "with_payload": True}
    s, b, dt = rb.v.req("POST", rb.v.QDRANT_LAN + "/collections/" + rb.COLL + "/points/query", hdr,
                        data=json.dumps(body).encode("utf-8"), timeout=120)
    if s != 200:
        print("need", n["id"], "qdrant HTTP", s)
        continue
    pts = json.loads(b)["result"]["points"]
    by = {}
    for p in pts:
        pl = p["payload"]
        path = pl["filePath"].replace("\\", "/")
        d = by.setdefault(path, {"path": path, "score": p["score"]})
        d["score"] = max(d["score"], p["score"])
    files = [d for d in by.values() if os.path.isfile(rb.ROOT + "/" + d["path"])]
    files.sort(key=lambda d: -d["score"])
    fr = next((i for i, d in enumerate(files, 1) if d["path"] == n["oracle"]), None)
    oscore = next((round(d["score"], 4) for d in files if d["path"] == n["oracle"]), None)
    own = sum(1 for d in files[:15] if d["path"].startswith("myia_vllm/"))
    out.append({"id": n["id"], "key": n["key"], "depth_file_rank": fr, "depth_score": oscore, "n_files": len(files),
                "own_in_15": own, "top5": [(d["path"], round(d["score"], 4)) for d in files[:5]]})
json.dump(out, open(rb.S6 + "/rerank-depth-c199.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for lim in (15, 30, 60, 100, 200, 600):
    print("oracle within the first %3d files : %d / %d" % (lim, sum(1 for o in out if o["depth_file_rank"] and o["depth_file_rank"] <= lim), len(out)))
print("in-house files (myia_vllm/) among the first 15 : mean %.1f" % (sum(o["own_in_15"] for o in out) / max(1, len(out))))
for o in out:
    print("%2d %-22s depth_rank=%-4s score=%-7s own15=%2d top: %s" % (
        o["id"], o["key"], o["depth_file_rank"], o["depth_score"], o["own_in_15"],
        " ; ".join("%s (%.3f)" % (p.split("/")[-1][:38], s) for p, s in o["top5"][:3])))
