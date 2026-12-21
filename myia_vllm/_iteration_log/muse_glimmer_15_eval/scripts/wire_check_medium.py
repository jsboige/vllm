"""Wire check of the server-side default reasoning_effort=medium (--default-chat-template-kwargs).

Sends the same prompts at temperature 0 in three variants:
  default : NO chat_template_kwargs in the body (the server default applies)
  medium  : {"reasoning_effort": "medium"} explicit
  low     : {"reasoning_effort": "low"} explicit (control: must differ from default)
PASS iff default and medium give the same completion_tokens and the same content, while low differs
on at least one prompt. usage: python wire_check_medium.py <base_url> <model> <out.json>
"""
import json
import sys
import urllib.request

base, model, out = sys.argv[1], sys.argv[2], sys.argv[3]
PROMPTS = [
    "Combien font 17x23 ? Reponds par le seul nombre.",
    "Ecris une fonction Python qui retourne la somme des entiers de 1 a n, puis explique-la en deux phrases.",
]
VARIANTS = [("default", None), ("medium", "medium"), ("low", "low")]
rows = []
for pi, p in enumerate(PROMPTS):
    for vname, eff in VARIANTS:
        body = {"model": model, "messages": [{"role": "user", "content": p}],
                "max_tokens": 1500, "temperature": 0}
        if eff is not None:
            body["chat_template_kwargs"] = {"reasoning_effort": eff}
        req = urllib.request.Request(base + "/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=600) as r:
            d = json.load(r)
        msg = d["choices"][0]["message"]
        content = (msg.get("content") or "").strip()
        reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
        row = {"prompt": pi, "variant": vname, "completion_tokens": d.get("usage", {}).get("completion_tokens"),
               "prompt_tokens": d.get("usage", {}).get("prompt_tokens"), "finish": d["choices"][0].get("finish_reason"),
               "reasoning_len": len(reasoning), "content": content[:200]}
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
same = all(rows[i]["completion_tokens"] == rows[i + 1]["completion_tokens"] and rows[i]["content"] == rows[i + 1]["content"]
           for i in (0, 3))
diff_low = any(rows[i]["completion_tokens"] != rows[i + 2]["completion_tokens"] or rows[i]["content"] != rows[i + 2]["content"]
               for i in (0, 3))
print("default==medium on both prompts:", same, "| low differs:", diff_low)
json.dump({"same": same, "low_differs": diff_low, "rows": rows}, open(out, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
sys.exit(0 if (same and diff_low) else 1)