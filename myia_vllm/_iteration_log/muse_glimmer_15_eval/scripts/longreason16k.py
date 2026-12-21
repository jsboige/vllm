"""Long-reasoning probe at the nb_coder thinking budget (16 384 tokens).

Two prompts, mechanical grading:
  long_rs_eval : Rust expression evaluator (compile + run under WSL rustc, exact stdout)
  long_coin    : coin-change count in euros, exact number (200187)

Modes (--effort / --qwen-thinking):
  --effort default   send NO chat_template_kwargs (exercises the server default)
  --effort low|medium|high|xhigh   explicit Muse reasoning_effort
  --qwen-thinking    Qwen4 template: chat_template_kwargs {"enable_thinking": true}

Usage: python longreason16k.py --base http://127.0.0.1:5012 --model muse-glimmer-15-test \
         --env-file d:/vllm/myia_vllm/.env --effort default --out out.json
"""
import argparse
import json
import pathlib
import re
import subprocess
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RSDIR = HERE.parents[3] / ".tmp" / "cyc2345" / "longreason"

LONG_RS = ("Ecris un programme Rust complet (fn main, aucune crate externe) qui evalue des "
           "expressions arithmetiques entieres avec +, -, *, / et parentheses (priorite standard, "
           "division entiere) ; le programme doit afficher sur des lignes separees le resultat de : "
           "2+3*4 ; (2+3)*4 ; 10-2*3+4 ; 100/(5+5)*3 . Reponds avec le code seul.")
LONG_COIN = ("Combien de facons differentes y a-t-il de faire exactement 2,50 EUR avec des pieces de "
             "1, 2, 5, 10, 20, 50 centimes et de 1 et 2 EUR (autant de pieces de chaque sorte que "
             "l'on veut) ? Reponds uniquement par le nombre.")
RS_EXPECT = "14\n20\n8\n30"
PROMPTS = [
    ("long_rs_eval", LONG_RS),
    ("long_coin", LONG_COIN),
]


def load_key(env_file):
    env = {}
    for line in pathlib.Path(env_file).read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env["VLLM_API_KEY_MEDIUM"]


def wsl_path(p):
    s = str(p)
    return "/mnt/" + s[0].lower() + s[2:].replace("\\", "/")


def strip_fences(text):
    m = re.search(r"```(?:python|rust|json)?\s*\n([\s\S]*?)```", text)
    return m.group(1) if m else text


def run_rust(code, name, timeout=120):
    RSDIR.mkdir(parents=True, exist_ok=True)
    src = strip_fences(code)
    if "fn main" not in src:
        return False, "no fn main"
    (RSDIR / (name + ".rs")).write_text(src, encoding="utf-8")
    d = wsl_path(RSDIR)
    cmd = ("cd %s && rustc --edition 2021 -O %s.rs -o %s 2>&1 && ./%s" % (d, name, name, name))
    try:
        r = subprocess.run(["wsl.exe", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc", cmd],
                           capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-400:]
    except Exception as e:
        return False, repr(e)[:200]


def grade(name, r):
    if name == "long_rs_eval":
        ok, detail = run_rust(r["content"], name)
        got = detail.strip()
        return ok and got.endswith(RS_EXPECT), "got=%r compile_ok=%s" % (got[-120:], ok)
    if name == "long_coin":
        nums = re.findall(r"\d[\d\s.,]*", r["content"])
        norm = [n.replace(" ", "").replace(",", "").replace(".", "") for n in nums]
        return any(n == "200187" for n in norm), "nums=%r" % norm[:6]
    return False, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5012")
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--env-file", default="d:/vllm/myia_vllm/.env")
    ap.add_argument("--effort", default="default", choices=["default", "low", "medium", "high", "xhigh"])
    ap.add_argument("--qwen-thinking", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=str(HERE.parent / "results" / "longreason16k.json"))
    args = ap.parse_args()
    key = load_key(args.env_file)

    rows = []
    for name, prompt in PROMPTS:
        if args.only and name not in args.only.split(","):
            continue
        body = {"model": args.model, "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0, "max_tokens": args.max_tokens}
        if args.qwen_thinking:
            body["chat_template_kwargs"] = {"enable_thinking": True}
        elif args.effort != "default":
            body["chat_template_kwargs"] = {"reasoning_effort": args.effort}
        req = urllib.request.Request(
            args.base + "/v1/chat/completions", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=args.timeout) as resp:
                d = json.load(resp)
            msg = d["choices"][0]["message"]
            r = {"content": (msg.get("content") or "").strip(),
                 "reasoning": msg.get("reasoning") or msg.get("reasoning_content") or ""}
            ok, detail = grade(name, r)
            row = {"item": name, "ok": ok, "dt_s": round(time.time() - t0, 2),
                   "completion_tokens": d.get("usage", {}).get("completion_tokens"),
                   "reasoning_len": len(r["reasoning"]),
                   "finish": d["choices"][0].get("finish_reason"),
                   "detail": detail, "head": r["content"][:200]}
        except Exception as e:
            row = {"item": name, "ok": False, "error": repr(e)[:300],
                   "dt_s": round(time.time() - t0, 2)}
        rows.append(row)
        print(("PASS " if row.get("ok") else "FAIL ") + name + "  " + json.dumps(
            {k: row.get(k) for k in ("dt_s", "completion_tokens", "reasoning_len", "finish")}),
            flush=True)
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(args.out).write_text(json.dumps({"model": args.model, "effort": args.effort,
        "qwen_thinking": args.qwen_thinking, "max_tokens": args.max_tokens, "rows": rows},
        indent=1, ensure_ascii=False), encoding="utf-8")
    print("wrote", args.out, flush=True)


if __name__ == "__main__":
    main()