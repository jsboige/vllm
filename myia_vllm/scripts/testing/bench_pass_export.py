#!/usr/bin/env python
"""bench_pass_export.py - export the verdicts of bench passes without the model text.

One JSONL per pass: a header line, the scored item records (id, section, ok, finish,
completion_tokens, prompt_tokens, seconds, reasoning_chars), then the summary line.
Enough for `bench_headroom.py --mode pair` and `--mode self` on another seat;
`--mode gate` reads the final answer text and is not served by this export.

usage: python -I bench_pass_export.py --out DIR LABEL=PASS.jsonl [LABEL=PASS.jsonl ...]
"""

import argparse
import json
from pathlib import Path

SCORED = ("code", "tools", "fr", "qa", "niah")
KEEP = ("id", "section", "ok", "finish", "completion_tokens", "prompt_tokens", "seconds", "reasoning_chars")
META = ("profile", "served", "sampling", "ctk", "seed", "max_tokens", "niah_max_tokens")
SUMMARY = ("profile", "passed", "total", "truncated", "skipped", "minutes", "by_section",
           "completion_tokens", "seconds_sum")


def export_one(src):
    """Header, verdict records and summary of one pass file."""
    meta, items, summary = {}, [], {}
    for line in Path(src).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("id") and rec.get("section") in SCORED:
            items.append({k: rec.get(k) for k in KEEP if k in rec})
        elif rec.get("summary"):
            summary = {k: rec.get(k) for k in SUMMARY if k in rec}
        elif rec.get("meta") and not meta:
            meta = {k: rec.get(k) for k in META if k in rec}
    return meta, items, summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="output directory")
    parser.add_argument("passes", nargs="+", help="LABEL=PASS.jsonl")
    a = parser.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for arg in a.passes:
        label, sep, path = arg.partition("=")
        if not sep:
            parser.error(f"expected LABEL=PASS.jsonl, got {arg}")
        meta, items, summary = export_one(path)
        rows = [dict(export=True, **{"pass": label}, **meta, source=Path(path).name, items=len(items))]
        rows += [dict({"pass": label}, **it) for it in items]
        rows.append(dict(summary=True, **{"pass": label}, **summary))
        target = out / (label + ".jsonl")
        target.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        score = sum(r.get("ok") is True for r in items)
        print(f"EXPORT {label:<24} {len(items):>3} items  {score:>2} ok  -> {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
