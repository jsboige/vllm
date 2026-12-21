"""Gates of the Muse Glimmer production engine on :5002 (run after a boot, a switch or a restart).

usage: python -I prod_gates_muse.py [--base http://127.0.0.1:5002] [--model qwen4-35b-a3b]
           [--env-file d:/vllm/myia_vllm/.env] [--container myia_vllm-medium-muse-glimmer-15]
           [--out <json>] [--skip-wire]

Exit 0 = every gate passed; 1 = at least one gate failed; 2 = the engine is unreachable.

Gates:
  health   GET /health == 200
  models   /v1/models lists the 4 served names (the 3 Qwen4 aliases + muse-glimmer-15-30b)
  content  "17x23" -> 391 in the content, finish_reason stop (a completion whose CONTENT is checked:
           /health alone proved nothing on 04/12)
  wire     server default reasoning_effort == explicit medium (same completion tokens and content at
           temperature 0) and explicit low differs -- the wire check of round 2, with the API key
  vision   a chat request carrying an image is refused (400): the engine serves text only
  metrics  /metrics exposes the engine counters AND the tiering counters (the KV connector is live)
  log      engine log: KV cache size, tiering manager created, no Traceback, no out-of-memory
  sidecars watchdog + telemetry containers running, watchdog banner "Watchdog v6.3 for Muse Glimmer"
  shm      private /dev/shm of the engine container (expected 40G)

The API key is read from VLLM_API_KEY_MEDIUM in the env file and never written out
(sha256[:12] only).  Log lines are read with `docker logs --tail N`, N lowered while it returns
nothing (a tail larger than the live segment renders 0 lines).
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

SERVED = ["qwen4-35b-a3b", "qwen3.6-35b-a3b", "swift-1.5-27b", "muse-glimmer-15-30b"]
WIRE_PROMPTS = [
    "Combien font 17x23 ? Reponds par le seul nombre.",
    "Ecris une fonction Python qui retourne la somme des entiers de 1 a n, puis explique-la en deux phrases.",
]
PNG_1PX = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def load_key(env_file):
    if not env_file:
        return ""
    for line in open(env_file, encoding="utf-8", errors="replace"):
        s = line.strip()
        if s.startswith("VLLM_API_KEY_MEDIUM=") and not s.startswith("#"):
            return s.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


class Client:
    def __init__(self, base, key):
        self.base, self.key = base.rstrip("/"), key

    def headers(self, json_body=False):
        h = {}
        if self.key:
            h["Authorization"] = "Bearer " + self.key
        if json_body:
            h["Content-Type"] = "application/json"
        return h

    def get(self, path, timeout=20):
        req = urllib.request.Request(self.base + path, headers=self.headers())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")
        except Exception as e:  # connection refused, timeout
            return 0, str(e)

    def post(self, path, body, timeout=900):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), headers=self.headers(True))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8", "replace"))
            except Exception:
                return e.code, {}
        except Exception as e:
            return 0, {"error": str(e)}


def docker(*args, timeout=60):
    try:
        p = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as e:
        return 1, str(e)


def engine_log(container):
    for n in (2000, 1000, 500, 200, 50):
        rc, txt = docker("logs", "--tail", str(n), container)
        if rc == 0 and txt.strip():
            return txt
    return ""


def chat(cl, model, prompt, effort=None, max_tokens=1500, extra_content=None):
    content = prompt if extra_content is None else [{"type": "text", "text": prompt}] + extra_content
    body = {"model": model, "messages": [{"role": "user", "content": content}], "max_tokens": max_tokens, "temperature": 0}
    if effort is not None:
        body["chat_template_kwargs"] = {"reasoning_effort": effort}
    return cl.post("/v1/chat/completions", body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5002")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--env-file", default="d:/vllm/myia_vllm/.env")
    ap.add_argument("--container", default="myia_vllm-medium-muse-glimmer-15")
    ap.add_argument("--watchdog", default="myia_vllm-watchdog-muse-glimmer-15")
    ap.add_argument("--telemetry", default="myia_vllm-wedge-telemetry-muse15")
    ap.add_argument("--out", default="")
    ap.add_argument("--skip-wire", action="store_true")
    a = ap.parse_args()

    key = load_key(a.env_file)
    cl = Client(a.base, key)
    res = {"started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "base": a.base, "model": a.model,
           "api_key_fp": hashlib.sha256(key.encode()).hexdigest()[:12] if key else None, "gates": {}}
    g = res["gates"]

    st, _ = cl.get("/health")
    g["health"] = {"pass": st == 200, "status": st}
    if st != 200:
        g["_verdict"] = "engine unreachable"
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 2

    st, txt = cl.get("/v1/models")
    ids = []
    try:
        ids = sorted(m["id"] for m in json.loads(txt)["data"])
    except Exception:
        pass
    g["models"] = {"pass": st == 200 and all(n in ids for n in SERVED), "status": st, "ids": ids}

    t0 = time.time()
    st, d = chat(cl, a.model, WIRE_PROMPTS[0], max_tokens=4096)
    ch = (d.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    content = (msg.get("content") or "").strip()
    g["content"] = {"pass": st == 200 and "391" in content and ch.get("finish_reason") == "stop", "status": st,
                    "content": content[:120], "finish": ch.get("finish_reason"), "usage": d.get("usage"),
                    "seconds": round(time.time() - t0, 2)}

    if not a.skip_wire:
        rows = []
        for pi, p in enumerate(WIRE_PROMPTS):
            for vname, eff in (("default", None), ("medium", "medium"), ("low", "low")):
                st, d = chat(cl, a.model, p, effort=eff)
                ch = (d.get("choices") or [{}])[0]
                m = ch.get("message") or {}
                rows.append({"prompt": pi, "variant": vname, "status": st,
                             "completion_tokens": (d.get("usage") or {}).get("completion_tokens"),
                             "content": (m.get("content") or "").strip()[:200], "finish": ch.get("finish_reason")})
                print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
        if all(r["status"] == 200 for r in rows):
            same = all(rows[i]["completion_tokens"] == rows[i + 1]["completion_tokens"] and rows[i]["content"] == rows[i + 1]["content"] for i in (0, 3))
            diff_low = any(rows[i]["completion_tokens"] != rows[i + 2]["completion_tokens"] or rows[i]["content"] != rows[i + 2]["content"] for i in (0, 3))
        else:
            same = diff_low = False
        g["wire"] = {"pass": same and diff_low, "default_eq_medium": same, "low_differs": diff_low, "rows": rows}
        print("default==medium on both prompts:", same, "| low differs:", diff_low)

    st, d = chat(cl, a.model, "Que vois-tu sur cette image ?", extra_content=[{"type": "image_url", "image_url": {"url": PNG_1PX}}], max_tokens=64)
    g["vision"] = {"pass": st == 400, "status": st, "error": str((d.get("error") or {}).get("message", ""))[:160]}

    st, mtxt = cl.get("/metrics")
    def grab(name):
        mm = re.search(r"^vllm:%s\{.*?\} ([0-9.e+-]+)$" % re.escape(name), mtxt, re.M)
        return float(mm.group(1)) if mm else None
    g["metrics"] = {"pass": st == 200 and "vllm:prompt_tokens_total{" in mtxt and "vllm:kv_offload_tiering_" in mtxt,
                    "status": st, "tiering_exposed": "vllm:kv_offload_tiering_" in mtxt,
                    "running": grab("num_requests_running"), "waiting": grab("num_requests_waiting"),
                    "kv_usage": grab("kv_cache_usage_perc"), "preemptions": grab("num_preemptions_total")}

    log = engine_log(a.container)
    def find(pattern, cast=float):
        mm = re.findall(pattern, log)
        return cast(mm[-1].replace(",", "")) if mm else None
    kv_tokens = find(r"GPU KV cache size: ([0-9,]+) tokens")
    kv_gib = find(r"Available KV cache memory: ([0-9.]+) GiB")
    chunks = find(r"Created TieringOffloadingManager with primary tier \(lru, ([0-9,]+) chunks\)", int)
    mll = find(r"Maximum concurrency for ([0-9,]+) tokens per request", int)
    conc = find(r"Maximum concurrency for [0-9,]+ tokens per request: ([0-9.]+)x")
    tb = len(re.findall(r"Traceback \(most recent call last\)", log))
    oom = len(re.findall(r"out of memory|CUDA out of memory", log, re.I))
    started = re.findall(r"Application startup complete", log)
    consumed = re.search(r"Actual usage is ([0-9.]+) GiB for consumed memory \(weights \+ non-torch\), ([0-9.]+) GiB for peak activation, and ([0-9.]+) GiB for CUDAGraph memory", log)
    g["log"] = {"pass": kv_tokens is not None and chunks is not None and tb == 0 and oom == 0 and bool(started),
                "log_lines": log.count("\n"), "kv_tokens": kv_tokens, "kv_gib": kv_gib, "max_model_len_advertised": mll,
                "max_concurrency_x": conc, "tier_chunks": chunks,
                "fs_admission_banner": "fs admission: cascades to STORAGE tiers require" in log,
                "consumed_weights_nontorch_gib": float(consumed.group(1)) if consumed else None,
                "peak_activation_gib": float(consumed.group(2)) if consumed else None,
                "cudagraph_gib": float(consumed.group(3)) if consumed else None,
                "tracebacks": tb, "oom": oom, "startup_complete": bool(started)}

    sides = {}
    for name in (a.watchdog, a.telemetry):
        state = "absent"
        for _ in range(12):  # the sidecars start once the engine is healthy
            rc, out = docker("inspect", "--format", "{{.State.Status}}", name)
            state = out.strip() if rc == 0 else "absent"
            if state == "running":
                break
            time.sleep(10)
        sides[name] = state
    rc, wtxt = docker("logs", "--tail", "4000", a.watchdog)  # the banner is the first line of the run
    banner = next((l for l in wtxt.splitlines() if "Watchdog v" in l), "") if rc == 0 else ""
    g["sidecars"] = {"pass": all(v == "running" for v in sides.values()) and "Watchdog v6.3 for Muse Glimmer" in banner,
                     "states": sides, "watchdog_banner": banner[:110]}

    rc, shm = docker("exec", a.container, "df", "-h", "/dev/shm")
    shml = (shm.splitlines() or ["", ""])[-1].split()
    shm_size = shml[1] if len(shml) > 1 else ""
    g["shm"] = {"pass": rc == 0 and shm_size.endswith("G") and float(shm_size[:-1]) >= 39.0, "size": shm_size, "line": " ".join(shml[:4])}

    failed = [k for k, v in g.items() if isinstance(v, dict) and v.get("pass") is False]
    res["failed"] = failed
    res["ended_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in g.items():
        short = {kk: vv for kk, vv in v.items() if kk not in ("rows",)}
        print(("PASS " if v.get("pass") else "FAIL ") + k + " " + json.dumps(short, ensure_ascii=False)[:420])
    print("VERDICT:", "ALL PASS" if not failed else "FAILED: " + ", ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
