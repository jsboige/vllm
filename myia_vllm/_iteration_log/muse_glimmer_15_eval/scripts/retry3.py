"""Re-ask the three items truncated by max_tokens on Muse (reasoning_effort=low) with a larger budget."""
import importlib.util
import json
import sys

spec = importlib.util.spec_from_file_location("bench", "D:/vllm/.tmp/cyc1917/muse/bench_capabilities_muse_effort.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

c = b.Client("http://127.0.0.1:5012", "muse-glimmer-15-test", b.load_key("D:/vllm/myia_vllm/.env"))
out = []
for name, cat, prompt, mt, tools, grader in b.ITEMS:
    if name not in ("i_five", "i_french", "l_sum"):
        continue
    for new_mt in (mt * 4, mt * 8):
        r = c.ask(prompt, max_tokens=new_mt, tools=tools, thinking=False)
        ok = bool(grader(r))
        row = {"item": name, "max_tokens": new_mt, "ok": ok, "finish": r["finish"],
               "completion_tokens": r["usage"].get("completion_tokens"), "reasoning_len": len(r["reasoning"]),
               "content": r["content"][:160]}
        print(json.dumps(row, ensure_ascii=False), flush=True)
        out.append(row)
        if ok:
            break
json.dump(out, open("D:/vllm/.tmp/cyc1917/muse/retry3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)