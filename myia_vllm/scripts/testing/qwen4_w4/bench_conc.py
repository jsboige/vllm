"""Concurrency bench of an OpenAI-compatible engine (Window 4: Qwen4 against Swift).

stdlib only. For each N: N streams started together by a barrier, each ONE chat
completion of exactly `--max-tokens` tokens (`ignore_eos`, so every stream decodes
the same count whatever it says), a distinct prompt per stream -- no shared prefix
between streams, none with the gates' prompts. Two passes: N ascending, then N
descending; a gap between the two readings of one N is drift (thermal, other
traffic), not the engine's concurrency curve.

Per (pass, N) it prints a `ROW` line to read and a `BENCH` JSON line to keep, then
one `SUMMARY` line. Exit 0 when every stream of every step completed, else 2.

    python -I bench_conc.py --base-url http://127.0.0.1:5023/v1 --model qwen4-35b-a3b
    python -I bench_conc.py --base-url http://127.0.0.1:5002/v1 --model swift-1.5-27b --key $KEY
"""

import argparse
import json
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

TOPICS = [
    "le fonctionnement d'un moteur electrique",
    "le cycle de l'eau dans la nature",
    "le role des abeilles dans la pollinisation",
    "la fabrication du verre",
    "le fonctionnement d'un refrigerateur",
    "la formation des montagnes",
    "le principe d'un panneau solaire",
    "la navigation des oiseaux migrateurs",
    "le processus de fabrication du pain",
    "le fonctionnement d'un sous-marin",
    "la croissance des arbres",
    "le principe d'une eolienne",
    "le cycle du carbone",
    "la communication chez les dauphins",
    "le fonctionnement d'un verin hydraulique",
    "la formation des arcs-en-ciel",
    "le role des champignons dans les sols",
    "le principe d'un four a micro-ondes",
    "la migration des papillons monarques",
    "le dessalement de l'eau de mer",
]


def engine_load(base):
    """What else the engine was carrying at that step. On the paired reference the
    engine is the live prod, so its readings are only comparable next to this."""
    try:
        with urllib.request.urlopen(base[: -len("/v1")] + "/metrics", timeout=10) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception:
        return {}
    out = {}
    for line in text.splitlines():
        for name, short in (("num_requests_running", "running"), ("num_requests_waiting", "waiting"),
                            ("kv_cache_usage_perc", "kv_usage")):
            if line.startswith(f"vllm:{name}{{"):
                out[short] = float(line.rsplit(" ", 1)[1])
    return out


def stream_call(base, key, model, prompt, max_tokens, timeout):
    """One streamed chat completion. Returns a dict; `tokens` comes from the
    final usage chunk when the engine sends one, else from the chunk count."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": max_tokens,
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(
        base + "/chat/completions", data=json.dumps(payload).encode(), headers=headers
    )
    t0 = time.time()
    ttft, chunks, usage, finish = None, 0, None, None
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ev = json.loads(data)
            except json.JSONDecodeError:
                continue
            if ev.get("usage"):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                delta = ch.get("delta") or {}
                # `reasoning`: the field of this image (v0.34.0) -- `reasoning_content` is the older name
                if delta.get("content") or delta.get("reasoning") or delta.get("tool_calls"):
                    chunks += 1
                    if ttft is None:
                        ttft = time.time() - t0
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    tokens = (usage or {}).get("completion_tokens") or chunks
    return {"t_send": t0, "t_done": time.time(), "seconds": time.time() - t0,
            "ttft": ttft, "tokens": tokens, "finish": finish}


def one_step(base, key, model, n, max_tokens, timeout):
    barrier, out, lock = threading.Barrier(n), [None] * n, threading.Lock()

    def worker(i):
        prompt = (
            f"Ecris un paragraphe factuel de 200 mots sur {TOPICS[(n * 7 + i) % len(TOPICS)]} "
            f"(texte numero {n}-{i}, sans titre)."
        )
        try:
            barrier.wait(timeout=60)
            res = stream_call(base, key, model, prompt, max_tokens, timeout)
        except Exception as e:  # recorded, never raised: one dead stream is a reading
            body = ""
            if isinstance(e, urllib.error.HTTPError):
                body = e.read().decode("utf-8", "replace")[:200]
            res = {"error": f"{type(e).__name__}: {e} {body}".strip()}
        with lock:
            out[i] = res

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    ok = [r for r in out if r and "error" not in r]
    errs = [r["error"] for r in out if r and "error" in r]
    row = {"n": n, "ok": len(ok), "errors": len(errs), "first_error": errs[0] if errs else None,
           "engine": engine_load(base)}
    if ok:
        wall = max(r["t_done"] for r in ok) - min(r["t_send"] for r in ok)
        sps = [r["tokens"] / r["seconds"] for r in ok]
        ttfts = [r["ttft"] for r in ok if r["ttft"] is not None]
        row.update(
            wall_s=round(wall, 2),
            tokens=sum(r["tokens"] for r in ok),
            agg_tok_per_s=round(sum(r["tokens"] for r in ok) / wall, 1),
            stream_tok_per_s_mean=round(statistics.fmean(sps), 1),
            stream_tok_per_s_min=round(min(sps), 1),
            ttft_s_mean=round(statistics.fmean(ttfts), 2) if ttfts else None,
            ttft_s_max=round(max(ttfts), 2) if ttfts else None,
        )
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:5023/v1")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--key", default=None)
    ap.add_argument("--ns", default="1,2,4,8,16")
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--gap", type=float, default=3.0, help="seconds between two steps")
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    ns = [int(x) for x in a.ns.split(",") if x.strip()]
    steps, clean = [], True
    for p in range(1, a.passes + 1):
        order = list(ns) if p % 2 else list(reversed(ns))
        for n in order:
            row = one_step(a.base_url.rstrip("/"), a.key, a.model, n, a.max_tokens, a.timeout)
            row.update(label=a.label, model=a.model, pass_=p, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            clean = clean and row["errors"] == 0
            steps.append(row)
            print(
                f"ROW N={n:<3} pass {p}  agg {row.get('agg_tok_per_s', '-'):>6} tok/s  "
                f"stream mean/min {row.get('stream_tok_per_s_mean', '-')}/{row.get('stream_tok_per_s_min', '-')}  "
                f"ttft mean/max {row.get('ttft_s_mean', '-')}/{row.get('ttft_s_max', '-')} s  "
                f"wall {row.get('wall_s', '-')} s  toks {row.get('tokens', '-')}  "
                f"ok {row['ok']}/{n}  {row['first_error'] or ''}",
                flush=True,
            )
            print("BENCH " + json.dumps(row, ensure_ascii=False), flush=True)
            time.sleep(a.gap)
    print("SUMMARY " + json.dumps({"model": a.model, "base": a.base_url, "max_tokens": a.max_tokens,
                                   "all_ok": clean, "steps": len(steps)}, ensure_ascii=False), flush=True)
    return 0 if clean else 2


if __name__ == "__main__":
    sys.exit(main())
