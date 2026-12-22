#!/usr/bin/env python3
"""How long does a short request wait while a big uncached prompt is being prefilled?

One fresh long prompt is sent (nothing of it can be in the prefix cache), then short requests
at a fixed spacing until it answers. Reports the time to first token of each. This is the
situation of the watchdog's `fail 1/2`: the scheduler serves RUNNING requests first, so a big
prefill may take the whole token budget of every step (`--long-prefill-token-threshold`, off by
default, caps it). A stream opened before the big prompt gives the gap between two tokens.

  python -I probe_prefill_fairness.py --big 30000 --out .tmp/fairness.json

It loads the served engine for about big/2300 seconds: run it once per configuration, never in
a loop. The key is read from the .env file and never printed. Exit 0 measured, 1 a request
failed, 2 the engine is unreachable.
"""
import argparse, json, random, statistics as st, sys, threading, time, urllib.request
from pathlib import Path

ENV = Path(__file__).resolve().parents[2] / ".env"


def api_key(name):
    for line in ENV.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("key %s missing from %s" % (name, ENV))


def stream(url, key, model, prompt, max_tokens, timeout=300):
    """(seconds to the first chunk, gaps between chunks, error, prompt tokens)."""
    body = json.dumps({"model": model, "prompt": prompt, "max_tokens": max_tokens,
                       "temperature": 0, "stream": True, "ignore_eos": True,
                       "stream_options": {"include_usage": True}}).encode()
    req = urllib.request.Request(url + "/v1/completions", body, {
        "Content-Type": "application/json", "Authorization": "Bearer " + key})
    t0 = last = time.perf_counter()
    first, gaps, tokens = None, [], None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            for raw in r:
                if not raw.startswith(b"data:") or b"[DONE]" in raw:
                    continue
                chunk = json.loads(raw[5:])
                if chunk.get("usage"):
                    tokens = chunk["usage"]["prompt_tokens"]
                if not chunk.get("choices"):
                    continue
                now = time.perf_counter()
                if first is None:
                    first = now - t0
                else:
                    gaps.append(now - last)
                last = now
    except Exception as e:                                    # noqa: BLE001
        return first, gaps, "%s: %s" % (type(e).__name__, str(e)[:120]), tokens
    return first, gaps, None if first is not None else "no token", tokens


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://127.0.0.1:5002")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--key-name", default="VLLM_API_KEY_MEDIUM")
    ap.add_argument("--big", type=int, default=30000, help="size of the big prompt, in tokens (a 3-digit number is 2)")
    ap.add_argument("--every", type=float, default=2.0, help="seconds between short requests")
    ap.add_argument("--out")
    a = ap.parse_args()
    key, rng = api_key(a.key_name), random.Random()
    words = lambda n: " ".join(str(rng.randrange(100, 1000)) for _ in range(n))   # noqa: E731
    try:
        urllib.request.urlopen(a.url + "/health", timeout=8).read()
    except Exception as e:                                    # noqa: BLE001
        print("engine unreachable:", e); return 2
    res = {}

    def run(name, prompt, n):
        res[name] = stream(a.url, key, a.model, prompt, n)

    run("short-alone", "Count: " + words(20), 8)
    bg = threading.Thread(target=run, args=("decode", "Tell a long story. " + words(20), 400))
    bg.start(); time.sleep(3)
    big = threading.Thread(target=run, args=("big", words(a.big // 2), 8))
    big.start(); time.sleep(1)
    shorts = []
    while big.is_alive() and len(shorts) < 40:
        t = threading.Thread(target=run, args=("short-%02d" % len(shorts), "Count: " + words(20), 8))
        t.start(); shorts.append(t); time.sleep(a.every)
    for t in [big, bg, *shorts]:
        t.join()
    waits = sorted(v[0] for k, v in res.items() if k.startswith("short-") and k != "short-alone" and v[0])
    gaps = sorted(res["decode"][1])
    out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "big_prompt_tokens": res["big"][3],
           "ttft_short_alone_s": res["short-alone"][0], "ttft_big_s": res["big"][0],
           "short_n": len(waits), "ttft_short_median_s": st.median(waits) if waits else None,
           "ttft_short_max_s": waits[-1] if waits else None,
           "decode_gap_p50_s": gaps[len(gaps) // 2] if gaps else None,
           "decode_gap_max_s": gaps[-1] if gaps else None,
           "errors": {k: v[2] for k, v in res.items() if v[2]}}
    out = {k: round(v, 3) if isinstance(v, float) else v for k, v in out.items()}
    print(json.dumps(out, ensure_ascii=False))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if out["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
