"""Long-context probe for the Muse Glimmer test server (127.0.0.1:5012).

Three needles at 10 / 50 / 90 % depth of a filler prompt sized to ~N words, one question
per needle. Prints prompt_tokens, cached_tokens, TTFT-ish wall time and decode speed.
Usage: python longctx.py [--base URL] [--model NAME] [--words 25000] [--effort low|medium|high|xhigh]
                    [--env-file d:/vllm/myia_vllm/.env] [--out results/<name>.json]
The env file supplies VLLM_API_KEY_MEDIUM for a server that requires a key (the production
engine on :5002); the key is sent and never printed.
"""
import argparse
import json
import time
import urllib.request

WORDS = ("the quick brown fox jumps over lazy dog while seven wizards quietly inspect ancient "
         "libraries beneath a pale winter sky and count silver lanterns hanging from iron bridges "
         "across the sleeping city").split()

CODES = [("10", "ZEBRA-4417"), ("50", "FALCON-9026"), ("90", "MANGO-3358")]


def build(n_words):
    parts = [WORDS[i % len(WORDS)] for i in range(n_words)]
    out = []
    last = 0
    for pct, code in CODES:
        at = int(n_words * int(pct) / 100)
        out.append(" ".join(parts[last:at]))
        out.append(" MEMO: the secret access code for section %s is %s. " % (pct, code))
        last = at
    out.append(" ".join(parts[last:]))
    return "".join(out)


def load_key(env_file):
    for line in open(env_file, encoding="utf-8", errors="replace"):
        s = line.strip()
        if s.startswith("VLLM_API_KEY_MEDIUM=") and not s.startswith("#"):
            return s.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def ask(base, model, messages, max_tokens, effort, timeout=900, key=""):
    body = {"model": model, "messages": messages, "temperature": 0.0, "max_tokens": max_tokens,
            "chat_template_kwargs": {"reasoning_effort": effort}}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    r = urllib.request.Request(base + "/v1/chat/completions", data=json.dumps(body).encode(), headers=headers)
    t0 = time.time()
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        d = json.loads(resp.read())
    dt = time.time() - t0
    m = d["choices"][0]["message"]
    u = d.get("usage", {})
    return {"content": (m.get("content") or "").strip(),
            "reasoning": (m.get("reasoning") or m.get("reasoning_content") or ""),
            "finish": d["choices"][0].get("finish_reason"), "dt": dt, "usage": u}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5012")
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--words", type=int, default=22000)
    ap.add_argument("--effort", default="low")
    ap.add_argument("--env-file", default="")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    key = load_key(a.env_file) if a.env_file else ""
    doc = build(a.words)
    res = {"doc_chars": len(doc), "runs": []}
    for pct, code in CODES:
        q = ("The document above contains three memos of the form 'MEMO: the secret access code for "
             "section X is WORD-NNNN'. What is the secret access code for section %s? Answer with the "
             "code only." % pct)
        msgs = [{"role": "user", "content": doc + "\n\n" + q}]
        r = ask(a.base, a.model, msgs, 2000, a.effort, key=key)
        ok = code in r["content"]
        u = r["usage"]
        cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
        line = {"section": pct, "expected": code, "ok": ok, "content": r["content"][:80],
                "finish": r["finish"], "prompt_tokens": u.get("prompt_tokens"), "cached_tokens": cached,
                "completion_tokens": u.get("completion_tokens"), "dt_s": round(r["dt"], 2)}
        print(json.dumps(line, ensure_ascii=False), flush=True)
        res["runs"].append(line)
    print("RESULT", sum(1 for x in res["runs"] if x["ok"]), "/", len(res["runs"]))
    out = a.out or __file__.replace(".py", ".json")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("written", out)


if __name__ == "__main__":
    main()