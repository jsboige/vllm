"""Serving benchmark against the live Qwen4 prod (read-only load, no restart).

Measures single-stream TTFT/decode, prefix-cache reuse, cold prefill and
aggregate throughput at N=1/4/8/16. Defaults target ai-01 :5002; every value is
overridable. Writes .tmp/bench_serving_qwen4.json under the repo root.

Usage: python myia_vllm/scripts/testing/bench_qwen4_serving.py [--base URL]
"""
import argparse
import concurrent.futures as cf
import json
import pathlib
import statistics
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[3]
WORDS = ("the quick brown fox jumps over lazy dog while seven wizards quietly "
         "inspect ancient libraries beneath a pale winter sky and count silver "
         "lanterns hanging from iron bridges across the sleeping city").split()


def load_key(env_file):
    env = {}
    for line in pathlib.Path(env_file).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env["VLLM_API_KEY_MEDIUM"]


def filler(n_chars, tag):
    parts = [f"[doc {tag}]"]
    i = 0
    while sum(len(p) + 1 for p in parts) < n_chars:
        parts.append(WORDS[i % len(WORDS)])
        i += 1
    return " ".join(parts)


class Client:
    def __init__(self, base, model, key):
        self.base, self.model, self.key = base, model, key

    def _req(self, body, timeout=600):
        r = urllib.request.Request(
            self.base + "/v1/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        t0 = time.time()
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return json.loads(resp.read()), time.time() - t0

    def stream(self, body, timeout=600):
        body = dict(body, stream=True, stream_options={"include_usage": True})
        r = urllib.request.Request(
            self.base + "/v1/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        t0 = time.time()
        ttft = last = None
        usage = None
        text = []
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                obj = json.loads(data)
                if obj.get("usage"):
                    usage = obj["usage"]
                for ch in obj.get("choices") or []:
                    d = ch.get("delta") or {}
                    if d.get("content") or d.get("reasoning"):
                        now = time.time()
                        if ttft is None:
                            ttft = now - t0
                        last = now
                    if d.get("content"):
                        text.append(d["content"])
        return {"ttft_s": ttft, "last_delta_s": last, "total_s": time.time() - t0,
                "usage": usage, "text": "".join(text)[:80]}

    def metrics(self):
        txt = urllib.request.urlopen(self.base + "/metrics", timeout=30).read().decode()
        out = {}
        for line in txt.splitlines():
            if not line or line.startswith("#"):
                continue
            name = line.split("{")[0].split(" ")[0]
            try:
                out[name] = out.get(name, 0.0) + float(line.rsplit(" ", 1)[1])
            except Exception:
                continue
        return out


def cached_tokens(usage):
    return ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens")


def single(c, prompt, max_tokens, label):
    r = c.stream({"model": c.model, "messages": [{"role": "user", "content": prompt}],
                  "temperature": 0.0, "max_tokens": max_tokens, "min_tokens": max_tokens})
    u = r["usage"] or {}
    comp = u.get("completion_tokens") or 0
    decode = None
    if r["ttft_s"] and r["last_delta_s"] and comp > 1:
        span = max(r["last_delta_s"] - (time.time() - r["total_s"]) - r["ttft_s"], 1e-6)
        decode = (comp - 1) / span
    return {"label": label, "prompt_tokens": u.get("prompt_tokens"),
            "cached_tokens": cached_tokens(u), "completion_tokens": comp,
            "ttft_s": round(r["ttft_s"], 3) if r["ttft_s"] else None,
            "total_s": round(r["total_s"], 3),
            "decode_tok_s": round(decode, 1) if decode else None}


def batch(c, n, chars, max_tokens):
    prompts = [f"{filler(chars, f'c{n}-{i}')}\n\nQuestion {i}: reply with the word OK."
               for i in range(n)]
    lat = []

    def one(p):
        t0 = time.time()
        d, _ = c._req({"model": c.model, "messages": [{"role": "user", "content": p}],
                       "temperature": 0.0, "max_tokens": max_tokens, "min_tokens": max_tokens})
        u = d.get("usage") or {}
        lat.append({"dt": time.time() - t0, "prompt": u.get("prompt_tokens"),
                    "comp": u.get("completion_tokens")})
        return d

    load = c.metrics()
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=n) as ex:
        list(ex.map(one, prompts))
    wall = time.time() - t0
    comp = sum(x["comp"] or 0 for x in lat)
    ptok = sum(x["prompt"] or 0 for x in lat)
    dts = sorted(x["dt"] for x in lat)
    return {"n": n, "wall_s": round(wall, 2), "completion_tokens": comp,
            "prompt_tokens": ptok, "agg_decode_tok_s": round(comp / wall, 1),
            "agg_total_tok_s": round((comp + ptok) / wall, 1),
            "lat_p50_s": round(statistics.median(dts), 2),
            "lat_p95_s": round(dts[max(0, int(0.95 * len(dts)) - 1)], 2),
            "engine_running_before": load.get("vllm:num_requests_running"),
            "engine_kv_before": round(load.get("vllm:kv_cache_usage_perc") or 0, 3)}


def cold_prefill(c, target_tokens, chars):
    import secrets
    W = "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo".split()
    nonce = "nonce-" + secrets.token_hex(8)
    out, n = [nonce], 0
    while n < chars:
        w = W[secrets.randbelow(len(W))]
        out.append(w)
        n += len(w) + 1
    p = " ".join(out) + "\n\nReply with the word READY."
    r = c.stream({"model": c.model, "messages": [{"role": "user", "content": p}],
                  "temperature": 0.0, "max_tokens": 8})
    u = r["usage"] or {}
    return {"target_tokens": target_tokens, "prompt_tokens": u.get("prompt_tokens"),
            "cached_tokens": cached_tokens(u), "ttft_s": r["ttft_s"],
            "total_s": round(r["total_s"], 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5002")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--env-file", default=str(REPO / "myia_vllm/.env"))
    ap.add_argument("--out", default=str(REPO / ".tmp/bench_serving_qwen4.json"))
    args = ap.parse_args()
    c = Client(args.base, args.model, load_key(args.env_file))

    results = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    m0 = c.metrics()
    print("load before: running=%s kv=%s" % (m0.get("vllm:num_requests_running"),
                                             m0.get("vllm:kv_cache_usage_perc")), flush=True)
    c._req({"model": c.model, "messages": [{"role": "user", "content": "Reply OK."}],
            "temperature": 0.0, "max_tokens": 8})
    results["single_1k"] = single(c, filler(4000, "s1k") + "\n\nReply with the word READY.", 256, "1k")
    results["single_8k"] = single(c, filler(47000, "s8k") + "\n\nReply with the word READY.", 256, "8k")
    p8 = filler(32000, "pc8k") + "\n\nReply with the word CACHED."
    prefix = []
    for i in range(3):
        r = c.stream({"model": c.model, "messages": [{"role": "user", "content": p8}],
                      "temperature": 0.0, "max_tokens": 16})
        u = r["usage"] or {}
        prefix.append({"call": i + 1, "prompt_tokens": u.get("prompt_tokens"),
                       "cached_tokens": cached_tokens(u),
                       "ttft_s": round(r["ttft_s"], 3) if r["ttft_s"] else None})
    results["prefix_cache"] = prefix
    results["cold_prefill"] = [cold_prefill(c, 1000, 4600), cold_prefill(c, 8000, 47000)]
    results["concurrency"] = [batch(c, n, 1200, 96) for n in (1, 4, 8, 16)]
    m1 = c.metrics()
    q = m1.get("vllm:prefix_cache_queries_total", 0) - m0.get("vllm:prefix_cache_queries_total", 0)
    cached = m1.get("vllm:prompt_tokens_cached_by_source_total", 0) - m0.get("vllm:prompt_tokens_cached_by_source_total", 0)
    results["prefix_ratio_window"] = round(cached / q, 4) if q else None
    results["ended_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    pathlib.Path(args.out).write_text(json.dumps(results, indent=1), encoding="utf-8")
    for row in results["concurrency"]:
        print("N=%-2d agg_decode=%s tok/s p50=%ss" % (row["n"], row["agg_decode_tok_s"], row["lat_p50_s"]), flush=True)
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()