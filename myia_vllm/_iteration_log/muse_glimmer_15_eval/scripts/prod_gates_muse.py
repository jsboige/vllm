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
  wire     server default reasoning_effort == explicit medium: the RENDERED PROMPT of /tokenize
           (token ids, same renderer as the chat route) is identical without kwargs and with
           reasoning_effort=medium, and differs with low.  Generated text at temperature 0 is
           recorded as information only (not batch-invariant under foreign load: 21/12 first
           prod boot)
  vision   a chat request carrying an image is refused (400): the engine serves text only
  metrics  /metrics exposes the engine counters AND the tiering counters (the KV connector is live)
  log      engine log since the last boot: KV cache size, tiering manager created, no Traceback, no out-of-memory
  sidecars watchdog + telemetry containers running, watchdog banner "Watchdog v6.3 for Muse Glimmer" (v6.4 once the 2026-12-22 fix is deployed)
  shm      private /dev/shm of the engine container (expected 40G)

The API key is read from VLLM_API_KEY_MEDIUM in the env file and never written out
(sha256[:12] only).  Log lines are read with `docker logs --tail N`, N descending from 20000
until something renders (the boot lines sit at the START of the live segment; a tail larger
than the segment can render 0 lines) -- see `engine_log`.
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
        # One pipe for both streams: appended after stdout, an old traceback (stderr) would be read
        # as the newest line of the log and `current_boot` could not leave it out.
        p = subprocess.run(["docker", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        return p.returncode, p.stdout or ""
    except Exception as e:
        return 1, str(e)


BOOT_MARKER = "] non-default args: {"


def current_boot(log):
    """(the log from the last boot on, boots seen before it).  `docker logs` keeps every run of
    the container: on 22/12 two tracebacks of a boot aborted at 13:00:58Z made `log` fail on the
    healthy boot of 13:04:56Z.  Without a marker the text is returned whole: nothing is hidden."""
    at = log.rfind(BOOT_MARKER)
    if at < 0:
        return log, None
    return log[log.rfind("\n", 0, at) + 1:], log.count(BOOT_MARKER) - 1


def engine_log(container):
    """The fullest readable slice of the live log segment, as (text, tail_used).

    The `log` gate reads BOOT lines (KV cache size, tiering manager, startup complete),
    which sit at the START of the segment.  The former ascending list (2000, 1000, ...)
    stopped at the first tail that rendered anything: on 2026-12-21 05:50Z the live
    segment held 5 823 lines (3 h 20 of traffic since the 02:30Z boot), --tail 2000
    rendered 2 000 of them and the gate FAILED on a healthy engine (kv_tokens null,
    startup_complete false).  Measured the same minute: --tail 20000, 16000 and 12000
    each render the whole segment (5 846 lines).  A tail larger than the segment can
    also render 0 lines (measured 2026-10-30: 8 918 live lines, --tail 10000 -> 0),
    hence a DESCENDING scan: the first tail that renders anything is the fullest.
    """
    for n in (20000, 12000, 8000, 6000, 4000, 3000, 2000, 1000, 500, 200, 50):
        rc, txt = docker("logs", "--tail", str(n), container)
        if rc == 0 and txt.strip():
            return txt, n
    return "", 0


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
        # The gate is the RENDERED PROMPT.  The server hands its default chat template kwargs to
        # the renderer shared by every entrypoint (`renderer.set_chat_template_config` in the
        # api_server app_state), so /tokenize without chat_template_kwargs shows exactly what a
        # default request sends.  Generated text at temperature 0 is recorded as information only:
        # the engine is not batch-invariant (21/12 02:4xZ: default 593 vs medium 704 completion
        # tokens on one prompt under 4 foreign requests, the two renderings token-identical).
        rendered = {}
        for vname, eff in (("default", None), ("medium", "medium"), ("low", "low")):
            body = {"model": a.model, "messages": [{"role": "user", "content": WIRE_PROMPTS[0]}],
                    "add_generation_prompt": True, "return_tokens": True}
            if eff is not None:
                body["chat_template_kwargs"] = {"reasoning_effort": eff}
            st, d = cl.post("/tokenize", body, timeout=60)
            toks = d.get("tokens") if isinstance(d, dict) else None
            rendered[vname] = (st, toks if isinstance(toks, list) else None)
        ok = all(s == 200 and t for s, t in rendered.values())
        same = ok and rendered["default"][1] == rendered["medium"][1]
        diff_low = ok and rendered["default"][1] != rendered["low"][1]
        rows = []
        for vname, eff in (("default", None), ("medium", "medium")):
            st, d = chat(cl, a.model, WIRE_PROMPTS[0], effort=eff)
            ch = (d.get("choices") or [{}])[0]
            m = ch.get("message") or {}
            rows.append({"variant": vname, "status": st, "completion_tokens": (d.get("usage") or {}).get("completion_tokens"),
                         "content": (m.get("content") or "").strip()[:200], "finish": ch.get("finish_reason")})
        gen_same = all(r["status"] == 200 for r in rows) and rows[0]["completion_tokens"] == rows[1]["completion_tokens"] and rows[0]["content"] == rows[1]["content"]
        g["wire"] = {"pass": same and diff_low, "default_eq_medium_rendered": same, "low_differs_rendered": diff_low,
                     "render_status": {k: v[0] for k, v in rendered.items()},
                     "rendered_tokens": {k: (len(v[1]) if v[1] else None) for k, v in rendered.items()},
                     "default_eq_medium_generated_info": gen_same, "generated_info": rows}
        print("rendered default==medium:", same, "| rendered default!=low:", diff_low,
              "| generated default==medium (info, not a gate):", gen_same)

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

    log, log_tail = engine_log(a.container)
    log, earlier_boots = current_boot(log)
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
                "log_lines": log.count("\n"), "log_tail": log_tail, "earlier_boots": earlier_boots, "kv_tokens": kv_tokens, "kv_gib": kv_gib, "max_model_len_advertised": mll,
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
    # The banner is printed once, at the start of the watchdog run: a tail of 4000 lines
    # covers about five hours of probes, so it misses it on a container up for more than
    # a day (measured 01/01 16:51Z: 20 672 lines, banner out of the window, gate FAIL
    # while both sidecars were running and the watchdog was probing OK). Search wide.
    rc, wtxt = docker("logs", "--tail", "200000", a.watchdog)
    banner = next((l for l in wtxt.splitlines() if "Watchdog v" in l), "") if rc == 0 else ""
    g["sidecars"] = {"pass": all(v == "running" for v in sides.values()) and any(f"Watchdog v6.{n} for Muse Glimmer" in banner for n in (3, 4)),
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
