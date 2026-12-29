"""Mesure de decodage d'un moteur Muse Glimmer (conteneur de test GPU 2, port 5012).

Quatre mesures, chacune en ``--repeat`` passes (mediane rendue, passes conservees) :
  1. flux unique : 1 requete, 256 jetons de sortie
  2. rafale N=16 : 16 requetes courtes simultanees
  3. contextes moyens : 6 requetes de ~12 K jetons, sans prefixe commun
  4. contexte long : ~32 K jetons, premier jeton a froid puis rejoue

Le plan est identique d'une variante a l'autre : memes prompts, temperature 0,
``ignore_eos`` (memes nombres de jetons), meme ordre.

Deux pieges mesures le 28/12 (ils donnaient des chiffres absurdes) :
  - le flux de Muse Glimmer porte le raisonnement dans ``delta.reasoning``, pas
    dans ``delta.content`` : ne compter que ``content`` donne 0 caractere et un
    TTFT negatif (le premier jeton n'est jamais vu) ;
  - le debit se lit dans ``usage.completion_tokens`` (``stream_options``), pas
    dans une estimation caracteres/jetons.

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


def metrics(port: int = 5012) -> dict:
    out = {}
    with urllib.request.urlopen(METRICS.format(port=port), timeout=30) as resp:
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


def timed_request(url: str, payload: dict) -> tuple[float, float]:
    """Retourne (ttft_s, duree_totale_s)."""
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
    dt = time.time() - t0
    return (first - t0 if first is not None else dt), dt


def timed_request_counted(url: str, payload: dict) -> tuple[float, float, int, int]:
    """Comme timed_request, mais compte les jetons via le flux.

    Le flux de Muse Glimmer porte le raisonnement dans ``delta.reasoning`` (et
    non ``delta.content``) : compter seulement ``content`` donnait 0 caractere
    et un TTFT negatif (le premier jeton n'etait jamais vu). On compte donc
    ``content`` + ``reasoning`` + ``reasoning_content``, et le premier jeton est
    date au premier de ces deltas non vides.

    Retourne (ttft_s, duree_s, caracteres, jetons_completion). Le nombre exact
    de jetons vient de ``usage.completion_tokens`` (``stream_options``), donc
    les debit en tok/s ne dependent pas d'une estimation caracteres/jetons.
    """
    t0 = time.time()
    first = None
    chars = 0
    tokens = 0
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
            usage = obj.get("usage") or {}
            if usage.get("completion_tokens"):
                tokens = int(usage["completion_tokens"])
            delta = obj.get("choices") or [{}]
            d = delta[0].get("delta") or {}
            content = (
                (d.get("content") or "")
                + (d.get("reasoning") or "")
                + (d.get("reasoning_content") or "")
            )
            if content:
                chars += len(content)
                if first is None:
                    first = time.time()
    dt = time.time() - t0
    return (first - t0 if first is not None else dt), dt, chars, tokens


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=5012)
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--out", default="")
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--tokens", type=int, default=256)
    ap.add_argument("--long-tokens", type=int, default=32000)
    ap.add_argument("--mid-tokens", type=int, default=12000)
    ap.add_argument("--mid-n", type=int, default=6)
    ap.add_argument("--repeat", type=int, default=3)
    args = ap.parse_args()

    url = API.format(port=args.port)
    result: dict = {"port": args.port, "model": args.model}

    m = metrics(args.port)
    result["kv_cache_usage_perc"] = m.get("vllm:gpu_cache_usage_perc")
    result["preemption_cumulative"] = m.get("vllm:num_preemptions_total")
    result["prefix_hit_ratio"] = m.get("vllm:prefix_cache_hit_rate")

    import concurrent.futures as cf

    def body(content: str, tokens: int) -> dict:
        return {
            "model": args.model,
            "messages": [{"role": "user", "content": content}],
            "max_tokens": tokens,
            "ignore_eos": True,
            "temperature": 0,
            "stream": True,
            "stream_options": {"include_usage": True},
        }

    def burst(contents: list[str], tokens: int) -> dict:
        t0 = time.time()
        with cf.ThreadPoolExecutor(max_workers=len(contents)) as pool:
            res = list(pool.map(lambda c: timed_request_counted(url, body(c, tokens)), contents))
        wall = time.time() - t0
        total = sum(r[3] for r in res)
        # Decode rate of one request, first token excluded: the part a kernel changes.
        rates = [(r[3] - 1) / (r[1] - r[0]) for r in res if r[3] > 1 and r[1] > r[0]]
        return {
            "mure_s": round(wall, 3),
            "tokens_total": total,
            "tok_s_agrege": round(total / wall, 2),
            "ttft_p50_s": round(statistics.median(r[0] for r in res), 3),
            "ttft_max_s": round(max(r[0] for r in res), 3),
            "decode_tok_s_par_requete": round(statistics.median(rates), 2) if rates else None,
        }

    def repeat(make, tokens: int) -> dict:
        runs = [burst(make(k), tokens) for k in range(args.repeat)]
        keys = ("tok_s_agrege", "ttft_p50_s", "decode_tok_s_par_requete")
        out = {f"{k}_mediane": statistics.median(r[k] for r in runs) for k in keys}
        out["passes"] = runs
        return out

    # The first request pays the lazy initialisations: it is not measured.
    burst(["Reponds : pret."], 32)

    # 1. flux unique
    result["single"] = repeat(
        lambda k: [f"Passe {k}. Compte de 1 a 100, un nombre par ligne."], args.tokens
    )

    # 2. rafale N, prompts courts
    result["rafale"] = repeat(
        lambda k: [
            f"Passe {k}. Compte de 1 a {50 + i}, un nombre par ligne." for i in range(args.n)
        ],
        args.tokens,
    )

    # 3. charge proche de la prod : contextes moyens simultanes, sans prefixe commun.
    #    La fenetre glissante est pleine : c'est la que l'attention pese.
    def context(tag: str, tokens: int) -> str:
        return tag + " " + (LONG_PROMPT * (tokens // 30 + 1))[: tokens * 4]

    result["moyen"] = repeat(
        lambda k: [
            context(f"Dossier {k}-{i}.", args.mid_tokens) + "\n\nCommente chaque phrase."
            for i in range(args.mid_n)
        ],
        args.tokens,
    )

    # 4. contexte long : a froid (prefixe neuf a chaque passe), puis rejoue tel quel.
    longs = [context(f"Archive {k}.", args.long_tokens) for k in range(args.repeat)]
    cold = [burst([c + "\n\nResume en 3 lignes."], 64) for c in longs]
    warm = [burst([c + "\n\nResume en 3 lignes."], 64) for c in longs]
    result["long"] = {
        "ttft_froid_s_mediane": statistics.median(r["ttft_p50_s"] for r in cold),
        "ttft_rejoue_s_mediane": statistics.median(r["ttft_p50_s"] for r in warm),
        "froid": cold,
        "rejoue": warm,
    }

    m2 = metrics(args.port)
    result["preemption_apres"] = m2.get("vllm:num_preemptions_total")
    result["prefix_hit_apres"] = m2.get("vllm:prefix_cache_hit_rate")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
