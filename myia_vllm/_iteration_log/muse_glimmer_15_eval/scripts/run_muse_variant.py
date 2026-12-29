"""Enchaine : attente de sante -> mesure -> arret du conteneur de variante (GPU 2).

usage: python run_muse_variant.py --tag v0 [--container vllm-muse15-var] [--port 5012]
                                  [--timeout 2400] [--stop]

Mesure : TTFT du flux unique, rafale N=16 (tok/s agrege, p50/p95), contexte long,
plus les compteurs lus dans /metrics et la ligne "GPU KV cache size" du journal
(le pool de tokens n'est pas expose en metrique).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.join(HERE, "bench_muse_decode.py")


def sh(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return out.stdout + out.stderr
    except Exception as exc:  # pragma: no cover
        return f"ERREUR {exc}"


def wait_health(port: int, timeout_s: int, container: str) -> float:
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        code = sh(
            [
                "curl",
                "-s",
                "-o",
                "/dev/null",
                "-w",
                "%{http_code}",
                "--max-time",
                "5",
                f"http://127.0.0.1:{port}/health",
            ]
        ).strip()
        if code.endswith("200"):
            return time.time() - t0
        # A dead container never answers: say so now instead of after the timeout.
        state = sh(["docker", "inspect", "--format", "{{.State.Status}}", container]).strip()
        if state in ("exited", "dead"):
            print(sh(["docker", "logs", "--tail", "60", container])[-6000:], flush=True)
            raise SystemExit(f"conteneur {container} {state} apres {time.time() - t0:.0f}s")
        time.sleep(10)
    raise SystemExit(f"moteur non pret apres {timeout_s}s")


def kv_pool(container: str) -> dict:
    log = sh(["docker", "logs", "--tail", "4000", container])
    out = {}
    m = re.findall(r"GPU KV cache size: ([\d,]+) tokens", log)
    if m:
        out["gpu_kv_cache_tokens"] = int(m[-1].replace(",", ""))
    m = re.findall(r"Maximum concurrency for ([\d,]+) tokens per request: ([\d.]+)x", log)
    if m:
        out["max_concurrency_tokens"] = int(m[-1][0].replace(",", ""))
        out["max_concurrency_x"] = float(m[-1][1])
    m = re.findall(r"Available KV cache memory: ([\d.]+) GiB", log)
    if m:
        out["kv_cache_gib"] = float(m[-1])
    m = re.findall(r"model weights take ([\d.]+) GiB", log)
    if m:
        out["model_weights_gib"] = float(m[-1])
    m = re.findall(r"Available KV cache memory.*", log)
    if m:
        out["kv_line"] = m[-1][:400]
    m = re.findall(r"(gqa_attn|muse_gqa_attn).{0,200}", log)
    if m:
        out["gqa_log"] = m[-1][:300]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--container", default="vllm-muse15-var")
    ap.add_argument("--port", type=int, default=5012)
    ap.add_argument("--timeout", type=int, default=2400)
    ap.add_argument("--n", type=int, default=16)
    ap.add_argument("--tokens", type=int, default=256)
    ap.add_argument("--outdir", default="")
    ap.add_argument("--stop", action="store_true")
    args = ap.parse_args()

    outdir = args.outdir or os.path.join("D:/vllm/.tmp/cyc20261228e", f"bench_{args.tag}.json")
    boot = wait_health(args.port, args.timeout, args.container)
    print(f"[{args.tag}] pret en {boot:.0f}s", flush=True)
    pool = kv_pool(args.container)
    print(f"[{args.tag}] pool {pool}", flush=True)

    cmd = [
        sys.executable,
        BENCH,
        "--port",
        str(args.port),
        "--out",
        outdir,
        "--n",
        str(args.n),
        "--tokens",
        str(args.tokens),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=2400)
    print(proc.stdout[-4000:], flush=True)
    if proc.returncode != 0:
        print("BENCH EN ECHEC", proc.stderr[-2000:], flush=True)

    try:
        with open(outdir, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        data = {}
    data["tag"] = args.tag
    data["boot_s"] = round(boot, 1)
    data.update(pool)
    with open(outdir, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
    print(f"[{args.tag}] ecrit {outdir}", flush=True)

    if args.stop:
        sh(["docker", "stop", "-t", "20", args.container])
        print(f"[{args.tag}] conteneur arrete", flush=True)


if __name__ == "__main__":
    main()
