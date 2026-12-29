"""Two image requests with a checkable answer (a drawn number, a count of coloured shapes).

usage: python image_probe.py [--url http://127.0.0.1:5012] [--model muse-glimmer-15-test] [--key-env VLLM_API_KEY]
Exit: 0 = both answers right, 1 = one is wrong, 2 = no answer (the server refuses images, or is down).
Needs Pillow. The key, when the server wants one, is read from the environment and never printed.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw, ImageFont


def _font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def number_image() -> Image.Image:
    img = Image.new("RGB", (640, 320), "white")
    ImageDraw.Draw(img).text((120, 90), "48273", fill="black", font=_font(130))
    return img


def shapes_image() -> Image.Image:
    img = Image.new("RGB", (640, 480), "white")
    d = ImageDraw.Draw(img)
    for x, y in ((60, 60), (270, 90), (470, 50)):
        d.ellipse((x, y, x + 90, y + 90), fill="red")
    for x, y in ((120, 300), (380, 310)):
        d.rectangle((x, y, x + 100, y + 100), fill="blue")
    return img


CASES = [
    ("number", number_image, "Which number is written in this image? Reply with the digits only.", r"48273"),
    ("shapes", shapes_image,
     "Count the red circles and the blue squares. Reply exactly as: red=<n> blue=<n>", r"red\s*=\s*3\D+blue\s*=\s*2"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:5012")
    ap.add_argument("--model", default="muse-glimmer-15-test")
    ap.add_argument("--key-env", default="VLLM_API_KEY")
    a = ap.parse_args()
    headers = {"Content-Type": "application/json"}
    if os.environ.get(a.key_env):
        headers["Authorization"] = f"Bearer {os.environ[a.key_env]}"
    answered = wrong = 0
    for label, make, question, expected in CASES:
        buf = io.BytesIO()
        make().save(buf, "PNG")
        url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        body = {"model": a.model, "temperature": 0, "max_tokens": 1500, "messages": [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": question}]}]}
        t0 = time.time()
        try:
            req = urllib.request.Request(f"{a.url}/v1/chat/completions", json.dumps(body).encode(), headers)
            with urllib.request.urlopen(req, timeout=300) as resp:
                data = json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            print(f"refused  {label}: HTTP {e.code} {e.read().decode(errors='replace')[:200]}")
            continue
        except OSError as e:
            print(f"no answer  {label}: {type(e).__name__}")
            continue
        answered += 1
        text = data["choices"][0]["message"].get("content") or ""
        good = bool(re.search(expected, text, re.I))
        wrong += not good
        print(f"{'ok' if good else 'WRONG':8s} {label}: {text.strip()[:120]!r} "
              f"prompt={data['usage']['prompt_tokens']} tokens, {time.time() - t0:.1f} s")
    return 2 if not answered else 1 if wrong or answered < len(CASES) else 0


if __name__ == "__main__":
    sys.exit(main())
