#!/usr/bin/env python
"""Oracle routing of the Plan Marshall's trio (H2 and H8), from published passes only.

No model call. R1 = MiniCPM5-15B-A2.5B-JuskoDynamic Q3_K_M (po-2026's four passes of 29/12),
R2 = SenseNova-Loop-9B (this seat's passes, recounted on oracles v2). For every pairing of one
R1 pass and one R2 pass, the score of a routing rule is the number of items the routed producer
passes (the item's verdict in that producer's own pass). Two rules:

- R: code -> R1, the four other sections -> R2 (one class leaves the standing member);
- M: code and fr -> R1, tools, qa and niah -> R2 (the better mean per section, in-sample).

Prints the members alone, the pair ceiling, the gain over the best member of each pairing, the
same readings on the 83 items whose prompts stay under the 8K ceiling of the verifier passes
(`n04`..`n11` excluded), and the items of R1's arm without a verdict — the number of times H8's
fallback would have fired on these passes.

Usage (from any directory)::

    python -I myia_vllm/_iteration_log/mini_bench91_po2025/scripts/trio_oracle.py [--r1-dir DIR] [--r2-dir DIR]

Exit 0 when four R1 passes and four R2 passes per ceiling are read, 1 otherwise.
"""

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R1_DIR = os.path.join(HERE, "..", "..", "minicpm5_eval_po2026", "passes_20261229")
R2_DIR = os.path.join(HERE, "..", "passes_v2_20261231")
OVER_THE_CEILING = [f"n{number:02d}" for number in range(4, 12)]
RULES = [
    ("R  code -> R1, the rest -> R2", lambda section: section == "code"),
    ("M  code and fr -> R1, tools, qa, niah -> R2", lambda section: section in ("code", "fr")),
]


def load(path):
    """One export -> (header, {item id: item}). The format is checked by c1_table.py."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    header = json.loads(lines[0])
    if not header.get("export"):
        raise ValueError(f"{os.path.basename(path)}: not an export written by bench_pass_export.py")
    return header, {item["id"]: item for item in map(json.loads, lines[1:-1])}


def passes(folder, keep):
    found = []
    for path in sorted(glob.glob(os.path.join(folder, "*.jsonl"))):
        header, items = load(path)
        if keep(header):
            found.append((header, items))
    return sorted(found, key=lambda pair: pair[0]["seed"])


def ok(items, item_id):
    return items[item_id]["ok"] is True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--r1-dir", default=R1_DIR, help="folder of R1's exports (po-2026)")
    parser.add_argument("--r2-dir", default=R2_DIR, help="folder of R2's exports (this seat)")
    args = parser.parse_args()
    r1 = passes(args.r1_dir, lambda h: str(h.get("served", "")).startswith("minicpm5"))
    r2_at = {
        ceiling: passes(args.r2_dir, lambda h, c=ceiling: str(h.get("served", "")).startswith("sensenova")
                        and h.get("profile") == profile and int(h.get("max_tokens", 0)) == ceiling
                        and (h.get("ctk") or {}).get("enable_thinking") is True)
        for ceiling, profile in ((2048, "sense_fleet"), (16384, "sense"))
    }
    if len(r1) != 4 or any(len(r2) != 4 for r2 in r2_at.values()):
        print(f"R1 passes: {len(r1)}, R2 passes: " + ", ".join(f"{c}: {len(p)}" for c, p in r2_at.items()),
              file=sys.stderr)
        return 1
    ids = sorted(r1[0][1])
    print("R1: " + ", ".join(f"{h['pass']} (seed {h['seed']})" for h, _ in r1))
    for ceiling, r2 in r2_at.items():
        print(f"R2 at {ceiling}: " + ", ".join(f"{h['pass']} (seed {h['seed']})" for h, _ in r2))
    alone_r1 = [sum(1 for i in ids if ok(items, i)) for _, items in r1]
    print(f"R1 alone: {alone_r1}, mean {sum(alone_r1) / 4:.2f}")
    print(f"R1 alone on the 83: {[sum(1 for i in ids if i not in OVER_THE_CEILING and ok(items, i)) for _, items in r1]}")
    for ceiling, r2 in r2_at.items():
        alone_r2 = [sum(1 for i in ids if ok(items, i)) for _, items in r2]
        print(f"\n== R2 = SenseNova, ceiling {ceiling}: alone {alone_r2}, mean {sum(alone_r2) / 4:.2f}; "
              f"on the 83: {[sum(1 for i in ids if i not in OVER_THE_CEILING and ok(items, i)) for _, items in r2]}")
        ceiling_scores, both = [], []
        for _, items2 in r2:
            for _, items1 in r1:
                ceiling_scores.append(sum(1 for i in ids if ok(items1, i) or ok(items2, i)))
                both.append(sum(1 for i in ids if ok(items1, i) and ok(items2, i)))
        print(f"   pair ceiling (either right): mean {sum(ceiling_scores) / 16:.2f}, min {min(ceiling_scores)}, "
              f"max {max(ceiling_scores)}; both right: mean {sum(both) / 16:.2f}")
        for rule_name, rule in RULES:
            routed, gains, routed83, arm_none = [], [], [], []
            for a, (_, items2) in enumerate(r2):
                for b, (_, items1) in enumerate(r1):
                    routed.append(sum(1 for i in ids if ok(items1 if rule(items1[i]["section"]) else items2, i)))
                    routed83.append(sum(1 for i in ids if i not in OVER_THE_CEILING
                                        and ok(items1 if rule(items1[i]["section"]) else items2, i)))
                    gains.append(routed[-1] - max(alone_r1[b], alone_r2[a]))
                    arm_none += [i for i in ids if rule(items1[i]["section"]) and items1[i]["ok"] is None]
            print(f"   rule {rule_name}")
            print(f"      routed: mean {sum(routed) / 16:.2f}, min {min(routed)}, max {max(routed)}; "
                  f"on the 83: mean {sum(routed83) / 16:.2f}, min {min(routed83)}, max {max(routed83)}")
            print(f"      gain over the best member of the pairing: mean {sum(gains) / 16:+.2f}, "
                  f"min {min(gains):+d}, max {max(gains):+d}; pairings at or under 0: "
                  f"{sum(1 for g in gains if g <= 0)} of 16")
            print(f"      items of R1's arm without a verdict on the 16 pairings: {len(arm_none)} "
                  f"{sorted(set(arm_none))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
