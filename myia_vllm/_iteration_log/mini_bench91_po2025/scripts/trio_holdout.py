#!/usr/bin/env python
"""Hold-out reading of the trio's routing rule, from the published passes. No model call.

Rule R (code -> R1, the four other sections -> R2) is one decision, read on seeds 42-43 and scored
on seeds 44-45: on each half, the code mean of each member (does the decision hold there?), and on
each pairing of one R1 pass and one R2 pass of that half, the routed score against the better
member alone. Same exports and same rule as trio_oracle.py, which stays the registered reference.

Usage (from any directory)::

    python -I myia_vllm/_iteration_log/mini_bench91_po2025/scripts/trio_holdout.py [--r1-dir DIR] [--r2-dir DIR]

Exit 0 when four R1 passes and four R2 passes per ceiling are read.
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trio_oracle as oracle  # noqa: E402

HALVES = ((42, 43), (44, 45))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--r1-dir", default=oracle.R1_DIR)
    parser.add_argument("--r2-dir", default=oracle.R2_DIR)
    args = parser.parse_args()
    r1 = oracle.passes(args.r1_dir, lambda h: str(h.get("served", "")).startswith("minicpm5"))
    r2_at = {ceiling: oracle.passes(args.r2_dir, lambda h, c=ceiling: str(h.get("served", "")).startswith("sensenova")
                                    and h.get("profile") == profile and int(h.get("max_tokens", 0)) == ceiling
                                    and (h.get("ctk") or {}).get("enable_thinking") is True)
             for ceiling, profile in ((2048, "sense_fleet"), (16384, "sense"))}
    if len(r1) != 4 or any(len(r2) != 4 for r2 in r2_at.values()):
        print(f"R1 passes: {len(r1)}, R2 passes: " + ", ".join(f"{c}: {len(p)}" for c, p in r2_at.items()),
              file=sys.stderr)
        return 1
    ids = sorted(r1[0][1])
    code = [i for i in ids if r1[0][1][i]["section"] == "code"]
    for ceiling, r2 in r2_at.items():
        print(f"== R2 = SenseNova, ceiling {ceiling}")
        for half in HALVES:
            passes1 = [(h, items) for h, items in r1 if h["seed"] in half]
            passes2 = [(h, items) for h, items in r2 if h["seed"] in half]
            code1 = [sum(1 for i in code if oracle.ok(items, i)) for _, items in passes1]
            code2 = [sum(1 for i in code if oracle.ok(items, i)) for _, items in passes2]
            holds = all(a > b for a in code1 for b in code2)
            gains, routed, best = [], [], []
            for _, items2 in passes2:
                alone2 = sum(1 for i in ids if oracle.ok(items2, i))
                for _, items1 in passes1:
                    alone1 = sum(1 for i in ids if oracle.ok(items1, i))
                    score = sum(1 for i in ids if oracle.ok(items1 if i in code else items2, i))
                    routed.append(score)
                    best.append(max(alone1, alone2))
                    gains.append(score - best[-1])
            print(f"   seeds {half[0]}-{half[1]}: code /30 R1 {code1}, R2 {code2} -> the decision "
                  f"'code -> R1' {'holds' if holds else 'does NOT hold'}; routed {routed}, best member alone {best}, "
                  f"gain {gains} -> mean {sum(gains) / len(gains):+.2f}, pairings at or under 0: "
                  f"{sum(1 for g in gains if g <= 0)} of {len(gains)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
