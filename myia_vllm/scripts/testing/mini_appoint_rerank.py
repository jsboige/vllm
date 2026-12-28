# -*- coding: utf-8 -*-
"""mini_appoint_rerank.py -- the mini tier as an APPOINT (adjunct) of a big model: ONE call decides which files to read first.

Why an appoint and not a reader: a mini alone is too weak for a lane's work, but one narrow judgment holds. Here the mini
never writes an answer : it orders the results of a code search so that the big model (Muse, Haiku, Sonnet) reads the right
file sooner. The saved quantity is the BIG model's tokens ; what the mini spends is its own (local GPU), counted per call.

What is measured on this seat (28/12/2026, three pre-registered benches ; tables, lots and limits in
myia_vllm/_iteration_log/mini_appoint_rerank/RESULTS_20261228.md ; what may run : myia_vllm/configs/mini_appoint_allowance.json) :

  * `search` / `pick` -- LISTWISE, promoted by pre-registration n° 12 on a fresh lot of 55 needs : the 60 best files of the
    search, paths only, numbered ; the mini answers the 5 numbers to read first. Right file among the first 3 for 31/55
    needs (search order 7/55 ; a word-matching control without model 20/55) ; 25 ranks won, 7 lost against that control
    (exact sign test, p = 0.002) ; 0 unreadable answer ; 1 311.5 prompt tokens and 0.77 s per need.
  * `judge` -- POINTWISE (one yes/no token per file) : inconclusive on 15 results (n° 10) ; same quality as the list on 60
    files for 12 times the mini's tokens (n° 11). Kept for reference ; not what the scheduler launches.

Not measured : the saving on real agents (the figures come from a reading policy applied to the bench lots), other models,
other repositories, lists of more than 60 files. When the file is not among the 60 -- 18 needs out of 55 in n° 12 -- the
appoint cannot help : the search itself is the limit.

Standard library only. Keys are read in process and never printed. Read only on every server.
CLI (the default key paths are the seat's) :
    python -I mini_appoint_rerank.py search --need "Where are KV cache blocks handed to a request?" [--top 5] [--json]
    python -I mini_appoint_rerank.py pick   --need "..." --paths paths.txt [--key-file FILE] [--top 5] [--json]
    python -I mini_appoint_rerank.py judge  --need "..." --cands cands.json --key-file FILE [--path-only]
    paths.txt : one repository path per line, best first, 60 at most.
    cands.json : [{"path": "...", "excerpt": "...", "score": 0.71}, ...]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request

# ---- the mini
DEFAULT_BASE = "http://127.0.0.1:5027"
DEFAULT_MODEL = "alpie-seed-q4"
DEFAULT_KEY_FILE = r"C:\Production\vllm-po2026\alpie-seed\api-keys.txt"
# ---- the seat's code search services (same ones as the `codebase_search` tool of the seat)
DEFAULT_EMB_BASE = "http://192.168.0.46:8004"
DEFAULT_EMB_MODEL = "qwen3-4b-awq-embedding"
DEFAULT_QDRANT_BASE = "http://192.168.0.47:6333"
DEFAULT_ENV_EMB = r"C:\Production\Embeddings\.env"        # gives VLLM_API_KEY (embeddings) and QDRANT_API_KEY
DEFAULT_COLLECTION = "ws-fc1a37694049b210"                # the seat's code collection for this checkout
DEFAULT_ROOT = "D:/Dev/vllm"
# ---- the deep list and the pick (the measured values ; do not change without a new pre-registration)
DEEP_LIMIT, DEEP_MIN_SCORE, DEEP_FILES = 600, 0.5, 60
PICK_N, PICK_MAX_TOKENS = 5, 24

NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class ServiceError(RuntimeError):
    """A search service did not answer 200."""


# ---------------------------------------------------------------- keys
def read_key(path: str) -> str:
    """First non-comment token of a key file (llama.cpp --api-key-file format)."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#"):
                return line.split()[0]
    return ""


def read_env(path: str) -> dict:
    out = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


# ---------------------------------------------------------------- HTTP
def _post(base: str, path: str, key: str, body: dict, timeout: float = 120):
    """POST to the mini. (status, JSON) ; status 0 = no answer."""
    hdr = {"Content-Type": "application/json", "Authorization": "Bearer " + (key or "")}
    req = urllib.request.Request(base.rstrip("/") + path, data=json.dumps(body).encode("utf-8"), headers=hdr, method="POST")
    try:
        with NOPROXY.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": repr(e)[:200]}


def _post_url(url: str, headers: dict, body: dict, timeout: float = 90):
    """POST JSON to a search service, no proxy. (status, JSON) ; status 0 = no answer."""
    hdr = dict(headers or {})
    hdr["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=hdr, method="POST")
    try:
        with NOPROXY.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": repr(e)[:200]}


def _usage(r: dict, name: str):
    return (r.get("usage") or {}).get(name)


# ---------------------------------------------------------------- the listwise pick (promoted)
SYSTEM_LIST = ("You are a code search reranker. Given a developer's need and a numbered list of repository files, "
               "answer with the numbers of the files most likely to contain the answer, most likely first. "
               "Answer with numbers only, separated by commas.")


def listwise_user_message(need: str, paths: list, n: int = PICK_N) -> str:
    lines = "\n".join("%d. %s" % (i, p) for i, p in enumerate(paths, 1))
    return ("Need: %s\n\nFiles:\n%s\n\nAnswer with the %d numbers most likely to contain the answer, most likely first, "
            "comma-separated." % (need, lines, n))


def listwise_payload(need: str, paths: list, model: str = DEFAULT_MODEL, n: int = PICK_N,
                     max_tokens: int = PICK_MAX_TOKENS) -> dict:
    return {"model": model, "temperature": 0, "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": SYSTEM_LIST},
                         {"role": "user", "content": listwise_user_message(need, paths, n)}]}


def parse_numbers(text, maxn: int) -> list:
    """The numbers of the answer, 1..maxn, first occurrence kept, order as cited."""
    out = []
    for m in re.finditer(r"\d+", text or ""):
        v = int(m.group())
        if 1 <= v <= maxn and v not in out:
            out.append(v)
    return out


def pick(need: str, cands: list, base: str = DEFAULT_BASE, key: str = "", model: str = DEFAULT_MODEL, n: int = PICK_N,
         timeout: float = 120.0) -> dict:
    """ONE call : the numbers (1-based, order as cited) of the files to read first among `cands` ({"path"}, best first).
    Returns {"picked", "text", "lazy", "http", "prompt_tokens", "completion_tokens", "dt"} ; `picked` is empty when the
    answer could not be read, and the caller then keeps the search order."""
    paths = [c["path"] for c in cands[:DEEP_FILES]]
    t0 = time.perf_counter()
    s, r = _post(base, "/v1/chat/completions", key, listwise_payload(need, paths, model, n), timeout)
    dt = time.perf_counter() - t0
    text = ""
    try:
        text = r["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError, AttributeError):
        pass
    picked = parse_numbers(text, len(paths)) if s == 200 else []
    return {"picked": picked, "text": text[:80], "lazy": picked == [1, 2, 3, 4, 5][:n] and len(paths) >= n, "http": s,
            "prompt_tokens": _usage(r, "prompt_tokens") if s == 200 else None,
            "completion_tokens": _usage(r, "completion_tokens") if s == 200 else None, "dt": round(dt, 3)}


def order_with_pick(cands: list, picked: list) -> list:
    """Indices of `cands` : the cited numbers first (valid ones only, order as cited), then the rest in search order."""
    first, seen = [], set()
    for p in picked or []:
        if isinstance(p, int) and 1 <= p <= len(cands) and p - 1 not in seen:
            seen.add(p - 1)
            first.append(p - 1)
    return first + [i for i in range(len(cands)) if i not in seen]


# ---------------------------------------------------------------- the deep list (the seat's code search)
def embed(text: str, emb_base: str = DEFAULT_EMB_BASE, emb_key: str = "", emb_model: str = DEFAULT_EMB_MODEL,
          timeout: float = 60.0) -> list:
    s, r = _post_url(emb_base.rstrip("/") + "/v1/embeddings", {"Authorization": "Bearer " + (emb_key or "")},
                     {"input": text, "model": emb_model}, timeout)
    if s != 200:
        raise ServiceError("embeddings HTTP %s" % s)
    try:
        vec = r["data"][0]["embedding"]
    except (KeyError, IndexError, TypeError):
        raise ServiceError("embeddings HTTP 200 with no vector in the answer") from None
    if not isinstance(vec, list) or not vec:
        raise ServiceError("embeddings HTTP 200 with no vector in the answer")
    return vec


def query_segments(vec: list, qdrant_base: str = DEFAULT_QDRANT_BASE, qdrant_key: str = "", collection: str = "",
                   limit: int = DEEP_LIMIT, min_score: float = DEEP_MIN_SCORE, timeout: float = 90.0) -> list:
    s, r = _post_url(qdrant_base.rstrip("/") + "/collections/" + collection + "/points/query", {"api-key": qdrant_key or ""},
                     {"query": vec, "limit": limit, "with_payload": True, "score_threshold": min_score}, timeout)
    if s != 200:
        raise ServiceError("qdrant HTTP %s" % s)
    try:
        pts = r["result"]["points"]
    except (KeyError, IndexError, TypeError):
        raise ServiceError("qdrant HTTP 200 with no points in the answer") from None
    if not isinstance(pts, list):
        raise ServiceError("qdrant HTTP 200 with no points in the answer")
    return pts


def deep_files(points: list, root: str, top: int = DEEP_FILES) -> list:
    """The distinct LIVE files of the search segments, best segment score first, ties in the search order.
    [{"path": "a/b.py", "score": 0.71}, ...] (forward slashes, repository-relative)."""
    by = {}
    for p in points:
        path = str(((p or {}).get("payload") or {}).get("filePath") or "").replace("\\", "/")
        if not path or os.path.isabs(path) or ".." in path.split("/"):   # never read outside the root
            continue
        d = by.setdefault(path, {"path": path, "score": p.get("score") or 0.0})
        d["score"] = max(d["score"], p.get("score") or 0.0)
    files = [d for d in by.values() if os.path.isfile(os.path.join(root, d["path"]))]
    files.sort(key=lambda d: -d["score"])
    for d in files:
        d["score"] = round(d["score"], 6)
    return files[:top]


def search(need: str, root: str = DEFAULT_ROOT, collection: str = DEFAULT_COLLECTION, emb_key: str = "", qdrant_key: str = "",
           base: str = DEFAULT_BASE, key: str = "", model: str = DEFAULT_MODEL, top: int = PICK_N,
           emb_base: str = DEFAULT_EMB_BASE, qdrant_base: str = DEFAULT_QDRANT_BASE, timeout: float = 120.0) -> dict:
    """`search` of the allowance table : deep list of the code search, then ONE pick by the mini.
    Returns {"need", "segments", "live_files", "order": [{"rank", "path", "search_rank", "score"}], "mini": {...}}.
    Raises ServiceError when a search service does not answer ; a mini that does not answer leaves the search order."""
    vec = embed(need, emb_base, emb_key, timeout=timeout)
    pts = query_segments(vec, qdrant_base, qdrant_key, collection, timeout=timeout)
    files = deep_files(pts, root, DEEP_FILES)
    res = pick(need, files, base, key, model, top, timeout) if files else {
        "picked": [], "text": "", "lazy": False, "http": 0, "prompt_tokens": None, "completion_tokens": None, "dt": 0.0}
    order = [dict(files[i], rank=r, search_rank=i + 1) for r, i in enumerate(order_with_pick(files, res["picked"]), 1)]
    return {"need": need, "segments": len(pts), "live_files": len(files), "order": order,
            "mini": {k: res[k] for k in ("http", "picked", "text", "lazy", "prompt_tokens", "completion_tokens", "dt")}}


# ---------------------------------------------------------------- the pointwise judgment (reference)
SYSTEM = ("You are a code search reranker. Given a developer's need and one search result from a repository, decide "
          "whether this file is the place in the repository that fulfils the need. Answer with exactly one word: yes or no.")


def user_message(need: str, cand: dict, with_excerpt: bool = True) -> str:
    if with_excerpt and cand.get("excerpt"):
        lines = cand.get("lines")
        where = " (lines %d-%d)" % (lines[0], lines[1]) if lines else ""
        return "Need: %s\n\nResult:\npath: %s%s\n%s" % (need, cand["path"], where, cand["excerpt"])
    return "Need: %s\n\nResult:\npath: %s" % (need, cand["path"])


def payload_for(need: str, cand: dict, model: str = DEFAULT_MODEL, with_excerpt: bool = True,
                top_logprobs: int = 10) -> dict:
    return {"model": model, "temperature": 0, "max_tokens": 1, "logprobs": True, "top_logprobs": top_logprobs,
            "chat_template_kwargs": {"enable_thinking": False},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": user_message(need, cand, with_excerpt)}]}


def norm_token(tok) -> str:
    return (tok or "").strip().strip("`*_.,:()[]\"'").lower()


def yes_no_from_response(resp: dict):
    """(p_yes, p_no) from the top logprobs of the first generated token, or (None, None) when unreadable."""
    try:
        lp = resp["choices"][0]["logprobs"]["content"][0]["top_logprobs"]
    except (KeyError, IndexError, TypeError):
        return None, None
    py = pn = 0.0
    for t in lp or []:
        w = norm_token(t.get("token"))
        if w == "yes":
            py += math.exp(t["logprob"])
        elif w == "no":
            pn += math.exp(t["logprob"])
    return py, pn


def score_of(py, pn) -> float | None:
    """P(yes | yes or no) ; None when neither word came back (the caller keeps the search order)."""
    if py is None or pn is None or py + pn <= 0:
        return None
    return py / (py + pn)


def order_by_score(cands: list, scores: list) -> list:
    """Indices of `cands` by score descending ; a missing score (None) sorts last, ties keep the search order."""
    idx = list(range(len(cands)))
    idx.sort(key=lambda i: (0 if scores[i] is not None else 1, -(scores[i] or 0.0), i))
    return idx


def fuse_rrf(search_ranks: list, mini_ranks: list, k: int = 60) -> list:
    """Reciprocal rank fusion of two orders (1-based ranks). Returns indices by fused score descending."""
    out = []
    for i in range(len(search_ranks)):
        s = (1.0 / (k + search_ranks[i]) if search_ranks[i] else 0.0) + (1.0 / (k + mini_ranks[i]) if mini_ranks[i] else 0.0)
        out.append((i, s))
    out.sort(key=lambda t: (-t[1], t[0]))
    return [i for i, _ in out]


def judge_one(need: str, cand: dict, base: str = DEFAULT_BASE, key: str = "", model: str = DEFAULT_MODEL,
              with_excerpt: bool = True) -> dict:
    """One judgment: {"score": float|None, "p_yes", "p_no", "prompt_tokens", "http"}."""
    s, r = _post(base, "/v1/chat/completions", key, payload_for(need, cand, model, with_excerpt))
    if s != 200:
        return {"score": None, "p_yes": None, "p_no": None, "prompt_tokens": None, "http": s}
    py, pn = yes_no_from_response(r)
    return {"score": score_of(py, pn), "p_yes": py, "p_no": pn, "http": s, "prompt_tokens": _usage(r, "prompt_tokens")}


def rerank(need: str, cands: list, base: str = DEFAULT_BASE, key: str = "", model: str = DEFAULT_MODEL,
           with_excerpt: bool = True, workers: int = 4, timeout: float = 120) -> list:
    """Orders `cands` (list of {"path", "excerpt", "score"} from the search). Returns
    {"order": [indices], "scores": [float|None per candidate], "prompt_tokens": int, "errors": int}."""
    from concurrent.futures import ThreadPoolExecutor
    scores = [None] * len(cands)
    tokens, errors = 0, 0

    def one(i):
        s, r = _post(base, "/v1/chat/completions", key, payload_for(need, cands[i], model, with_excerpt), timeout)
        if s != 200:
            return i, None, 0, 1
        py, pn = yes_no_from_response(r)
        return i, score_of(py, pn), _usage(r, "prompt_tokens") or 0, 0

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        for i, sc, pt, err in ex.map(one, range(len(cands))):
            scores[i], tokens, errors = sc, tokens + pt, errors + err
    return {"order": order_by_score(cands, scores), "scores": scores, "prompt_tokens": tokens, "errors": errors}


# ---------------------------------------------------------------- CLI
def _show_search(out: dict, top: int, as_json: bool) -> None:
    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return
    m = out["mini"]
    print("need: %s" % out["need"])
    print("segments: %d | live files in the deep list: %d | mini: HTTP %s, %s prompt tokens, %s s, %d number(s), lazy=%s" % (
        out["segments"], out["live_files"], m["http"], m["prompt_tokens"], m["dt"], len(m["picked"]), m["lazy"]))
    for row in out["order"][:top]:
        print("%2d  %-62s search %2d  %s" % (row["rank"], row["path"], row["search_rank"], row["score"]))
    rest = [r["path"] for r in out["order"] if r["rank"] > top][:10]
    if rest:
        print("then, in the search order: %s" % ", ".join(rest))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search", help="deep list of the code search + ONE pick by the mini")
    s.add_argument("--need", required=True)
    s.add_argument("--root", default=DEFAULT_ROOT)
    s.add_argument("--collection", default=DEFAULT_COLLECTION)
    s.add_argument("--env-emb", default=DEFAULT_ENV_EMB, help="file giving VLLM_API_KEY and QDRANT_API_KEY")
    s.add_argument("--emb-base", default=DEFAULT_EMB_BASE)
    s.add_argument("--qdrant-base", default=DEFAULT_QDRANT_BASE)
    s.add_argument("--top", type=int, default=PICK_N)
    p = sub.add_parser("pick", help="ONE pick by the mini on a list of paths already in hand")
    p.add_argument("--need", required=True)
    p.add_argument("--paths", required=True, help="one repository path per line, best first")
    p.add_argument("--top", type=int, default=PICK_N)
    j = sub.add_parser("judge", help="pointwise yes/no per file (reference form, not the promoted one)")
    j.add_argument("--need", required=True)
    j.add_argument("--cands", required=True, help="JSON list of {path, excerpt, score}")
    j.add_argument("--path-only", action="store_true")
    j.add_argument("--workers", type=int, default=4)
    for sp in (s, p, j):
        sp.add_argument("--key-file", default=DEFAULT_KEY_FILE)
        sp.add_argument("--base", default=DEFAULT_BASE)
        sp.add_argument("--model", default=DEFAULT_MODEL)
        sp.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    key = read_key(a.key_file)
    if a.cmd == "search":
        env = read_env(a.env_emb)
        try:
            out = search(a.need, a.root, a.collection, env.get("VLLM_API_KEY", ""), env.get("QDRANT_API_KEY", ""),
                         a.base, key, a.model, max(1, a.top), a.emb_base, a.qdrant_base)
        except ServiceError as e:
            print("search service unavailable: %s" % e)
            return 2
        _show_search(out, max(1, a.top), a.json)
        return 0 if out["mini"]["http"] == 200 else 1
    if a.cmd == "pick":
        with open(a.paths, encoding="utf-8") as fh:
            paths = [ln.strip() for ln in fh if ln.strip()]
        res = pick(a.need, [{"path": x} for x in paths], a.base, key, a.model, max(1, a.top))
        order = order_with_pick(paths, res["picked"])
        out = {"need": a.need, "order": [{"rank": r, "path": paths[i], "search_rank": i + 1} for r, i in enumerate(order, 1)],
              "mini": {k: res[k] for k in ("http", "picked", "text", "lazy", "prompt_tokens", "completion_tokens", "dt")}}
        if a.json:
            print(json.dumps(out, ensure_ascii=False, indent=1))
        else:
            for row in out["order"][:max(1, a.top)]:
                print("%2d  %-62s search %2d" % (row["rank"], row["path"], row["search_rank"]))
            print("mini: HTTP %s, %s prompt tokens, %s s, lazy=%s" % (res["http"], res["prompt_tokens"], res["dt"], res["lazy"]))
        return 0 if res["http"] == 200 else 1
    with open(a.cands, encoding="utf-8") as fh:
        cands = json.load(fh)
    out = rerank(a.need, cands, a.base, key, a.model, not a.path_only, a.workers)
    for pos, i in enumerate(out["order"], 1):
        print("%2d  score=%-6s search=%-6s %s" % (pos, "none" if out["scores"][i] is None else "%.3f" % out["scores"][i],
                                                 cands[i].get("score", ""), cands[i]["path"]))
    print("mini prompt tokens: %d, errors: %d" % (out["prompt_tokens"], out["errors"]))
    return 0 if out["errors"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
