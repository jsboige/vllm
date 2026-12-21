"""KV tier replay probe for the Muse tiers test image (RAM primary tier + TouchOnHitFsTier + admission filter).

Stages (one process per stage; the restart resets the /metrics counters):
  stage1 : send P (cold), send F1..F5 (evict P from the GPU KV cache), replay P twice
           (RAM hits: source="host"; after >= MYIA_FS_ADMIT_MIN_HITS=2 hits the cascade writes the
           blocks to the fs tier: write_bytes must stay 0 before and rise after).
  stage1b: replay2 above came from the DEVICE (P re-promoted), so no second primary-tier lookup
           happened and the remaining chunks were not cascaded. Send G1..G5 (new fillers) to evict P
           from the GPU again, replay P: primary hits -> per-key hit count reaches 2 -> async
           cascade writes the whole prefix to the fs tier (write_bytes must rise by ~931 chunks).
  stage2 : run AFTER `docker restart vllm-muse15-test` (RAM tier lost, fs tier kept): replay P
           (expect source="disk" cached tokens) + negative control P' (first words changed, expect 0).

Prints, per call: usage.prompt_tokens, usage.prompt_tokens_details.cached_tokens, and the deltas of
vllm:prompt_tokens_cached_by_source_total{source=*} and vllm:kv_offload_tiering_write_bytes.
"""
import argparse
import json
import re
import time
import urllib.request

WORDS = ("river stone copper window garden silent yellow mountain circle letter winter planet "
         "silver engine market forest bridge candle square number travel orange button pocket "
         "shadow ribbon cactus").split()


def filler(n_chars, seed):
    out = [f"[document {seed}]"]
    n = 0
    i = 0
    while n < n_chars:
        w = WORDS[(i * 7 + seed) % len(WORDS)]
        out.append(w)
        n += len(w) + 1
        i += 1
    return " ".join(out)


def make_P(chars):
    body = filler(chars, 3)
    needle = "\nIMPORTANT: le code de validation est ZX-4471.\n"
    mid = len(body) // 2
    return body[:mid] + needle + body[mid:] + "\n\nQuel est le code de validation ? Reponds uniquement par le code."


def make_F(seed, chars):
    return filler(chars, seed) + "\n\nResume ce document en un seul mot."


def make_neg(P):
    # change the first words (the first chunk) so the prefix hashes differ
    return "ZEBRA " + P.replace("[document 3]", "[document 99]", 1)


KEY = ""  # VLLM_API_KEY_MEDIUM of --env-file; empty on the test server (no --api-key there)


def load_key(env_file):
    if not env_file:
        return ""
    for line in open(env_file, encoding="utf-8", errors="replace"):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            if k.strip() == "VLLM_API_KEY_MEDIUM":
                return v.strip().strip('"').strip("'")
    return ""


def auth_headers(json_body=False):
    h = {}
    if json_body:
        h["Content-Type"] = "application/json"
    if KEY:
        h["Authorization"] = "Bearer " + KEY
    return h


def get(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers=auth_headers()), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def chat(base, model, prompt, max_tokens=16, timeout=1200):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0, "max_tokens": max_tokens}
    req = urllib.request.Request(base + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers=auth_headers(True))
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    u = d.get("usage", {})
    return {"dt_s": round(time.time() - t0, 2), "prompt_tokens": u.get("prompt_tokens"),
            "completion_tokens": u.get("completion_tokens"),
            "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "finish": d["choices"][0].get("finish_reason"),
            "head": ((d["choices"][0].get("message") or {}).get("content") or "").strip()[:80],
            "usage": u}


def metrics(base):
    t = get(base + "/metrics", timeout=30)
    out = {"by_source": {}, "tiering": {}, "config_info": []}
    for m in re.finditer(r"^(vllm:[a-zA-Z0-9_]+)(\{[^}]*\})?\s+([0-9.eE+-]+)$", t, re.M):
        name, labels, val = m.group(1), m.group(2) or "", float(m.group(3))
        if name == "vllm:prompt_tokens_cached_by_source_total":
            s = re.search(r'source="([^"]+)"', labels)
            k = s.group(1) if s else "?"
            out["by_source"][k] = out["by_source"].get(k, 0.0) + val
        elif name.startswith("vllm:kv_offload_tiering_") or name == "vllm:kv_offload_config_info":
            if name == "vllm:kv_offload_config_info":
                out["config_info"].append(labels[:400] + " = " + str(val))
            else:
                out["tiering"][name] = out["tiering"].get(name, 0.0) + val
    # the exposition suffixes the counter: vllm:kv_offload_tiering_write_bytes_total
    out["tiering"]["vllm:kv_offload_tiering_write_bytes"] = (
        out["tiering"].get("vllm:kv_offload_tiering_write_bytes_total", 0.0)
        or out["tiering"].get("vllm:kv_offload_tiering_write_bytes", 0.0))
    return out


def delta(a, b):
    ds = {k: round(b["by_source"].get(k, 0.0) - a["by_source"].get(k, 0.0), 1)
          for k in set(a["by_source"]) | set(b["by_source"])}
    dt = {k: round(b["tiering"].get(k, 0.0) - a["tiering"].get(k, 0.0), 1)
          for k in sorted(set(a["tiering"]) | set(b["tiering"])) if b["tiering"].get(k, 0.0) != a["tiering"].get(k, 0.0)}
    return {"cached_by_source_delta": {k: v for k, v in ds.items() if v}, "tiering_delta": dt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["stage1", "stage1b", "stage2"])
    ap.add_argument("--base", default="http://127.0.0.1:5012")
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--chars", type=int, default=320000)
    ap.add_argument("--fillers", type=int, default=5)
    ap.add_argument("--out", default="")
    ap.add_argument("--env-file", default="", help="reads VLLM_API_KEY_MEDIUM there (production :5002); empty = no key")
    args = ap.parse_args()
    global KEY
    KEY = load_key(args.env_file)
    log = []

    def rec(step, **kw):
        row = {"step": step, **kw}
        log.append(row)
        print("STEP " + step + " " + json.dumps(kw, ensure_ascii=False), flush=True)

    P = make_P(args.chars)
    if args.stage == "stage1":
        m0 = metrics(args.base)
        rec("config_info", n=len(m0["config_info"]), sample=m0["config_info"][:6],
            tiering=m0["tiering"])
        m = metrics(args.base)
        r = chat(args.base, args.model, P, 16)
        m2 = metrics(args.base)
        rec("P_cold", **r, **delta(m, m2))
        for i in range(1, args.fillers + 1):
            r = chat(args.base, args.model, make_F(40 + i, args.chars), 8)
            rec("F%d" % i, dt_s=r["dt_s"], prompt_tokens=r["prompt_tokens"], cached=r["cached_tokens"], finish=r["finish"])
        time.sleep(2)
        for k in (1, 2):
            m = metrics(args.base)
            r = chat(args.base, args.model, P, 16)
            m2 = metrics(args.base)
            rec("P_replay%d" % k, **r, **delta(m, m2))
            if k == 2:
                # the crossing cascade is asynchronous: poll write_bytes for up to 60 s
                t0 = time.time()
                while time.time() - t0 < 60:
                    time.sleep(5)
                    m3 = metrics(args.base)
                    d = delta(m2, m3)
                    if d["tiering_delta"].get("vllm:kv_offload_tiering_write_bytes", 0) > 0:
                        rec("cascade_after_replay2", waited_s=round(time.time() - t0), **d)
                        break
                else:
                    rec("cascade_after_replay2", waited_s=60, note="write_bytes did not rise in 60 s")
        rec("final_metrics", tiering=metrics(args.base)["tiering"])
    elif args.stage == "stage1b":
        m_pre = metrics(args.base)
        rec("pre", write_bytes_total=m_pre["tiering"].get("vllm:kv_offload_tiering_write_bytes", 0.0),
            hits=m_pre["tiering"].get("vllm:kv_offload_tiering_chunk_hits_total", 0.0))
        for i in range(1, args.fillers + 1):
            r = chat(args.base, args.model, make_F(80 + i, args.chars), 8)
            rec("G%d" % i, dt_s=r["dt_s"], prompt_tokens=r["prompt_tokens"], cached=r["cached_tokens"], finish=r["finish"])
        time.sleep(2)
        m = metrics(args.base)
        r = chat(args.base, args.model, P, 16)
        m2 = metrics(args.base)
        rec("P_replay3", **r, **delta(m, m2))
        # the crossing cascade is asynchronous: poll write_bytes for up to 180 s
        t0 = time.time()
        while time.time() - t0 < 180:
            time.sleep(5)
            m3 = metrics(args.base)
            if m3["tiering"].get("vllm:kv_offload_tiering_write_bytes", 0.0) > m2["tiering"].get("vllm:kv_offload_tiering_write_bytes", 0.0):
                rec("cascade_after_replay3", waited_s=round(time.time() - t0), **delta(m2, m3))
                break
        else:
            rec("cascade_after_replay3", waited_s=180, note="write_bytes did not rise in 180 s")
        rec("final_metrics", tiering=metrics(args.base)["tiering"])
    else:
        m0 = metrics(args.base)
        rec("config_info", n=len(m0["config_info"]), sample=m0["config_info"][:6], tiering=m0["tiering"])
        m = metrics(args.base)
        r = chat(args.base, args.model, P, 16)
        m2 = metrics(args.base)
        rec("P_after_restart", **r, **delta(m, m2))
        time.sleep(3)
        m3 = metrics(args.base)
        r = chat(args.base, args.model, make_neg(P), 16)
        m4 = metrics(args.base)
        rec("neg_control", **r, **delta(m3, m4))
        rec("final_metrics", tiering=metrics(args.base)["tiering"])

    if args.out:
        open(args.out, "w", encoding="utf-8").write(json.dumps(log, indent=1, ensure_ascii=False))
        print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()