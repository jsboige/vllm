"""Re-ask the items truncated by max_tokens (finish=length) of a bench run with larger budgets.

usage: python retry_truncated.py <bench_result.json> <out.json> [--base URL] [--model NAME]
       [--effort default|low|medium|high|xhigh] [--qwen-thinking]
Budgets tried: max_tokens x4, then x8 (same grading function as the bench module).
"""
import argparse
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bench", str(HERE / "bench_capabilities_muse_effort.py"))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

ap = argparse.ArgumentParser()
ap.add_argument("run_json")
ap.add_argument("out_json")
ap.add_argument("--base", default="http://127.0.0.1:5012")
ap.add_argument("--model", default="muse-glimmer-15-test")
ap.add_argument("--env-file", default="d:/vllm/myia_vllm/.env")
ap.add_argument("--effort", default="default")
ap.add_argument("--qwen-thinking", action="store_true")
args = ap.parse_args()

run = json.loads(pathlib.Path(args.run_json).read_text(encoding="utf-8"))
fails = [r["item"] for r in run["results"] if r.get("finish") == "length" and not r.get("ok")]
items = {name: (name, cat, prompt, mt, tools, grader) for name, cat, prompt, mt, tools, grader in b.ITEMS}
c = b.Client(args.base, args.model, b.load_key(args.env_file), args.effort, args.effort, args.qwen_thinking)
out = []
for name in fails:
    _, cat, prompt, mt, tools, grader = items[name]
    for new_mt in (mt * 4, mt * 8):
        r = c.ask(prompt, max_tokens=new_mt, tools=tools, thinking=False)
        ok = bool(grader(r))
        row = {"item": name, "max_tokens": new_mt, "ok": ok, "finish": r["finish"],
               "completion_tokens": r["usage"].get("completion_tokens"),
               "reasoning_len": len(r["reasoning"]), "dt_s": r["dt"], "head": r["content"][:160]}
        print(json.dumps(row, ensure_ascii=False), flush=True)
        out.append(row)
        if ok:
            break
pathlib.Path(args.out_json).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("wrote", args.out_json, flush=True)