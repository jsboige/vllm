"""Content gate for the Muse test server: 17x23 must return 391 (OpenAI chat, reasoning_effort low).

usage: python content_check.py <base_url> <model>
Prints content, finish reason, usage and the reasoning length. Exit 0 iff the content contains 391.
"""
import json
import sys
import urllib.request

base, model = sys.argv[1], sys.argv[2]
body = {
    "model": model,
    "messages": [{"role": "user", "content": "Combien font 17x23 ? Reponds par le seul nombre."}],
    "max_tokens": 400,
    "temperature": 0,
    "chat_template_kwargs": {"reasoning_effort": "low"},
}
req = urllib.request.Request(
    base + "/v1/chat/completions",
    data=json.dumps(body).encode(),
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=120) as r:
    d = json.load(r)
msg = d["choices"][0]["message"]
content = (msg.get("content") or "").strip()
reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
print("content=%r finish=%s usage=%s reasoning_len=%d" % (content, d["choices"][0]["finish_reason"], d.get("usage"), len(reasoning)))
sys.exit(0 if "391" in content else 1)
