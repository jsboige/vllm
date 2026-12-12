"""Context probe (Window 4): how far the engine really takes a prompt, and whether
it still reads it. stdlib only.

Builds a numbered register (every line distinct: project, budget, owner, date),
puts ONE secret-code line in the middle, asks for the code. One `CTX` JSON line
per attempt: prompt_tokens, cached_tokens, prefill tok/s (prompt tokens over the
time to the first token), seconds, found. The tokens-per-line ratio is measured
once on a small call, so each target needs one attempt -- plus one more only when
the engine rejects the request (a 400 "maximum context length"), at -4 % lines.

    python -I ctx_probe.py --targets 200000,259000
"""

import argparse
import json
import math
import random
import re
import string
import sys
import time
import urllib.error
import urllib.request

PROJECTS = ["Aster", "Boreale", "Cybele", "Datura", "Eole", "Faucon", "Givre", "Helios", "Ibis", "Junon",
            "Kestrel", "Lys", "Mistral", "Nimbus", "Orphee", "Pivot", "Quartz", "Riviera", "Silex",
            "Thalia", "Ulysse", "Vesper", "Wagram", "Zephyr"]
OWNERS = ["Alice Bernard", "Bruno Camps", "Claire Dumont", "Denis Evrard", "Elise Fabre", "Felice Garnier",
          "Gwen Hamon", "Hugo Isaac", "Ines Joubert", "Julien Kaczmar", "Karim Lopez", "Lea Marchand",
          "Mehdi Noel", "Nina Olivier", "Omar Petit", "Pascal Quintard", "Rosa Rivas", "Samir Tanguy",
          "Tania Ulm", "Victor Vasseur"]


def register(rng, n_lines, code=None):
    lines = []
    for i in range(1, n_lines + 1):
        if code and i == n_lines // 2:
            lines.append(f"CODE SECRET DU JOUR : {code}. Conserver cette valeur pour la verification finale.")
        lines.append(
            f"La ligne {i} du registre concerne le projet {rng.choice(PROJECTS)}, "
            f"budget {rng.randint(1200, 98000)} euros, responsable {rng.choice(OWNERS)}, "
            f"echeance {rng.randint(1, 28)}/{rng.randint(1, 12)}/{rng.randint(2026, 2030)}, "
            f"dossier {rng.randint(10000, 999999)}."
        )
    return lines


def ask(base, key, model, lines, max_tokens, timeout):
    text = "Registre des projets :\n" + "\n".join(lines) + (
        "\n\nQuestion : quel est le CODE SECRET DU JOUR indique dans le registre ? "
        "Reponds uniquement par le code, sans autre texte."
    )
    payload = {"model": model, "messages": [{"role": "user", "content": text}], "temperature": 0,
               "max_tokens": max_tokens, "stream": True, "stream_options": {"include_usage": True}}
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(base + "/chat/completions", data=json.dumps(payload).encode(), headers=headers)
    t0, ttft, t_answer, answer, usage, finish = time.time(), None, None, "", None, None
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ev = json.loads(data)
            except json.JSONDecodeError:
                continue
            if ev.get("usage"):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                delta = ch.get("delta") or {}
                piece = delta.get("content") or ""
                if piece or delta.get("reasoning"):
                    if ttft is None:  # first token of any kind: this is the end of the prefill
                        ttft = time.time() - t0
                if piece:
                    answer += piece
                    if t_answer is None:
                        t_answer = time.time() - t0
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    pt = (usage or {}).get("prompt_tokens")
    det = (usage or {}).get("prompt_tokens_details") or {}
    return {"prompt_tokens": pt, "cached_tokens": det.get("cached_tokens"), "finish": finish,
            "reasoning_tokens": ((usage or {}).get("completion_tokens_details") or {}).get("reasoning_tokens"),
            "ttft_s": round(ttft, 2) if ttft else None,
            "t_answer_s": round(t_answer, 2) if t_answer else None,
            "prefill_tok_per_s": round(pt / ttft, 0) if pt and ttft else None,
            "seconds": round(time.time() - t0, 2), "answer": answer.strip()[:80]}


def norm(s):
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:5023/v1")
    ap.add_argument("--model", default="qwen4-35b-a3b")
    ap.add_argument("--key", default=None)
    ap.add_argument("--targets", default="200000,259000")
    ap.add_argument("--max-tokens", type=int, default=1024)  # a reasoning model thinks before it answers
    ap.add_argument("--timeout", type=float, default=420.0)
    a = ap.parse_args()
    base = a.base_url.rstrip("/")
    rng = random.Random(4)
    out = []

    # 400 lines once: the tokens-per-line ratio of THIS tokenizer, not an estimate.
    cal = ask(base, a.key, a.model, register(rng, 400), 16, a.timeout)
    tpl = cal["prompt_tokens"] / 400
    print("CTX " + json.dumps({"calibration": cal, "tokens_per_line": round(tpl, 3)}), flush=True)

    for target in [int(x) for x in a.targets.split(",") if x.strip()]:
        n_lines = math.ceil(target / tpl)
        for attempt in range(1, 4):
            code = "-".join("".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(4)) for _ in range(2))
            row = {"target": target, "attempt": attempt, "n_lines": n_lines}
            try:
                row.update(ask(base, a.key, a.model, register(rng, n_lines, code), a.max_tokens, a.timeout))
                row["found"] = norm(code) in norm(row["answer"])
                row["reached_pct"] = round(100 * row["prompt_tokens"] / target, 1)
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")[:240]
                row.update(http=e.code, rejected=e.code == 400 and "context length" in body, error=body)
            except Exception as e:
                row.update(error=f"{type(e).__name__}: {e}")
            row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            out.append(row)
            print("CTX " + json.dumps(row, ensure_ascii=False), flush=True)
            if row.get("rejected"):
                n_lines = int(n_lines * 0.96)
                continue
            break
    print("SUMMARY " + json.dumps({"model": a.model, "attempts": len(out),
                                   "found": sum(1 for r in out if r.get("found")),
                                   "largest_accepted": max((r.get("prompt_tokens") or 0) for r in out)}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
