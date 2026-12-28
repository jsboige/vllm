"""Mesure de decodage d'un moteur Muse Glimmer (conteneur de test GPU 2, port 5012).

Trois mesures, dans l'ordre :
  1. flux unique : 1 requete, 256 jetons de sortie -> tok/s
  2. rafale N=16 : 16 requetes simultanees -> tok/s agrege + TTFT p50/p95
  3. contexte long : un prompt de ~32 K jetons -> TTFT

Le plan de mesure est identique d'une variante a l'autre : meme prompt, meme
temperature (0), meme nombre de jetons, meme ordre. Les valeurs p50/p95 sont
calculees sur les echantillons de premier jeton.

usage: python bench_muse_decode.py [--port 5012] [--model muse-glimmer-15-test]
                                   [--out resultat.json] [--n 16] [--tokens 256]
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request

API = "http://127.0.0.1:{port}/v1/chat/completions"
METRICS = "http://127.0.0.1:{port}/metrics"

LONG_PROMPT = (
    "Resume en francais, en une phrase par paragraphe, le mecanisme du "
    "transformer : attention, couches, normalisation, residus. "
)


def post(url: str, payload: dict, timeout: int = 600) -> dict:
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def metrics() -> dict:
    out = {}
    with urllib.request.urlopen(METRICS, timeout=30) as resp:
        for line in resp.read().decode().splitlines():
            if line.startswith("#"):
                continue
            if " " not in line:
                continue
            key, value = line.rsplit(" ", 1)
            name = key.split("{")[0]
            try:
                out[name] = float(value)
            except ValueError:
                pass
    return out


def wait_health(port: int, timeout_s: int = 1800) -> float:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/health", timeout=5
            ) as resp:
                if resp.status == 200:
                    return time.time() - t0
        except Exception:
            time.sleep(5)
    raise SystemExit(f"moteur non pret apres {timeout_s}s")


def timed_request(url: str, payload: dict) -> tuple[float, float, int]:
    """Retourne (ttft_s, duree_totale_s, jetons_emis)."""
    t0 = time.time()
    first = None
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=900) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line or not line.startswith("data:"):
                continue
            chunk = line[5:].strip()
            if chunk == "[DONE]":
                break
            if first is None:
                first = time.time()
    return (first or time.time()) - t0, time.time() - t0, 0


def timed_request_counted(url: str, payload: dict) -> tuple[float, float, int]:
    """Comme timed_request, mais compte les jetons via le flux (delta de contenu)."""
    t0 = time.time()
    first = None
    chars = 0
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=900) as resp:
        for raw in resp:
            line = raw.decode().strip()
            if not line.startswith("data:"):
                continue
            chunk = line[5:].strip()
            if chunk == "[DONE]":
                break
            try:
                obj = json.loads(chunk)
            except json.JSONDecodeError:
                continue
            delta = obj.get("choices") or [{}]
            content = (delta[0].get("delta") or {}).get("content") or ""
            if content:
                chars += len(content)
                if first is None:
                    first = time.time()
    dt = time.time() - t0
    return (first or dt) - t0, dt, chars


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5012)
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--out", default="")
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--tokens", type=int, default=256)
    ap.add_argument("--long-tokens", type=int, default=32000)
    args = ap.parse_args()

    url = API.format(port=args.port)
    result: dict = {"port": args.port, "model": args.model}

    m = metrics()
    result["kv_pool_tokens"] = m.get("vllm:gpu_cache_usage_perc")
    result["preemption_cumulative"] = m.get("vllm:num_preemptions_total")
    result["prefix_hit_ratio"] = m.get("vllm:prefix_cache_hit_rate")

    # 1. flux unique
    payload = {
        "model": args.model,
        "messages": [{"role": "user", "content": "Compte de 1 a 100, un nombre par ligne."}],
        "max_tokens": args.tokens,
        "temperature": 0,
        "stream": True,
    }
    ttft, dt, chars = timed_request_counted(url, payload)
    result["single"] = {
        "ttft_s": round(ttft, 3),
        "duree_s": round(dt, 3),
        "chars": chars,
        "tok_s_estime": round(chars / dt, 2) if dt else None,
    }

    # 2. rafale N
    import concurrent.futures as cf

    def one(i: int):
        p = dict(payload)
        p["messages"] = [
            {"role": "user", "content": f"Compte de 1 a {50 + i}, un nombre par ligne."}
        ]
        return timed_request_counted(url, p)

    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=args.n) as pool:
        res = list(pool.map(one, range(args.n)))
    wall = time.time() - t0
    ttfts = sorted(r[0] for r in res)
    chars_total = sum(r[2] for r in res)
    result["rafale"] = {
        "n": args.n,
        "mure_s": round(wall, 3),
        "chars_total": chars_total,
        "tok_s_agrege_estime": round(chars_total / wall, 2),
        "ttft_p50_s": round(statistics.median(ttfts), 3),
        "ttft_p95_s": round(ttistics.quantiles(ttfts, n=20)[-1], 3)
        if len(ttfts) >= 20
        else round(max(ttfts), 3),
        "ttft_max_s": round(max(ttfts), 3),
    }

    # 3. contexte long : un prompt repete (les tokens du prefixe sont caches,
    #    c'est le temps du premier jeton qui compte).
    long_prompt = (LONG_PROMPT * ((args.long_tokens // 40) + 1))[: args.long_tokens * 4]
    p = {
        "model": args.model,
        "messages": [{"role": "user", "content": long_prompt + "\n\nResume en 3 lignes."}],
        "max_tokens": 64,
        "temperature": 0,
        "stream": True,
    }
    ttft, dt, _ = timed_request_counted(url, p)
    result["long"] = {"ttft_s": round(ttft, 3), "duree_s": round(dt, 3)}

    m2 = metrics()
    result["preemption_apres"] = m2.get("vllm:num_preemptions_total")
    result["prefix_hit_apres"] = m2.get("vllm:prefix_cache_hit_rate")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
