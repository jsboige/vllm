"""Prefix-cache retention probe on the prod engine (read-only: four tiny chat completions).

Question: does the engine still hold the blocks of a prompt sent a few minutes earlier?
Four requests share one fresh prefix P (a random nonce first, so nothing else can match it);
only the suffix changes:

    R1  (T0)         P + "a"   -> creates the cache entries
    R1b (T0 + 10 s)  P + "b"   -> must reread P (control)
    R2  (T0 + 5 min) P + "c"
    R3  (T0 + 10 min) P + "d"

Prints the usage fields only. The key is read from the env file and never written out.
"""
import datetime
import hashlib
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request
import uuid

ENV_FILE = pathlib.Path("D:/vllm/myia_vllm/.env")
URL = "http://127.0.0.1:5002/v1/chat/completions"
MODEL = "muse-glimmer-15-30b"
LIVE_KEY_FP = "db2738ab1328"          # sha256[:12] of the env file's medium key (read 30/12 02:50Z)
WAVES = ((0, "a"), (10, "b"), (300, "c"), (600, "d"))


def load_key() -> str:
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("VLLM_API_KEY_MEDIUM=") and not s.startswith("#"):
            v = s.split("=", 1)[1].strip().strip('"').strip("'")
            if hashlib.sha256(v.encode("utf-8")).hexdigest()[:12] != LIVE_KEY_FP:
                raise SystemExit("the medium key's fingerprint is not the known live one: stop")
            return v
    raise SystemExit("VLLM_API_KEY_MEDIUM not found in the env file")


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def post(key: str, content: str) -> dict:
    body = json.dumps({"model": MODEL,
                       "messages": [{"role": "user", "content": content}],
                       "max_tokens": 1, "temperature": 0}).encode("utf-8")
    req = urllib.request.Request(URL, data=body, method="POST",
                                 headers={"Authorization": "Bearer " + key,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:200]}


def main() -> int:
    key = load_key()
    nonce = uuid.uuid4().hex
    lines = [f"ligne {i:05d} : le renard brun saute par-dessus le chien paresseux {i * 7919 % 1000003}.\n"
             for i in range(350)]
    prefix = f"notice {nonce}\n" + "".join(lines)
    t0 = time.time()
    print(f"start {now()}  prefix chars={len(prefix)}  nonce={nonce[:8]}", flush=True)
    for offset, suffix in WAVES:
        wait = t0 + offset - time.time()
        if wait > 0:
            time.sleep(wait)
        content = prefix + f"\nQuestion {suffix} : quelle lettre suit ? Reponse : {suffix}"
        t1 = time.time()
        status, resp = post(key, content)
        u = resp.get("usage") or {}
        d = (u.get("prompt_tokens_details") or {})
        print(f"R-{suffix} planned T0+{offset:>4}s  sent {now()}  http={status}  "
              f"elapsed={time.time() - t1:6.1f}s  prompt_tokens={u.get('prompt_tokens')}  "
              f"cached_tokens={d.get('cached_tokens')}  created_cache_tokens={d.get('created_cache_tokens')}"
              + (f"  error={resp.get('error')}" if resp.get("error") else ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
