#!/usr/bin/env python
"""Table of po-2025's passes on the 91-item bench, recomputed from the exports.

Reads the ``*.jsonl`` files of ``../passes_v2_20261231/`` (written by
``bench_pass_export.py``: a header line, 91 item records, a summary line) and
prints one row per arm. An arm groups the passes that share the served name, the
bench profile and the token ceiling — the three fields the export header carries.
An export whose triple is not one of the known arms (another seat's folder, for
instance) is placed in a generic arm labelled from its own header: the script
never guesses the model behind a pass.

Definitions are those of ``myia_vllm/docs/mini-models-leaderboard.md``:

- score: number of items whose ``ok`` is true, out of 91;
- a section: mean of the per-pass counts of that section;
- union: items passed by at least one pass of the arm;
- never passed: items passed by no pass of the arm;
- tokens per passed item: for each pass, its completion tokens divided by its number
  of passed items, then the mean over the passes (the convention of the leaderboard);
- wall: smallest and largest of the passes' minutes;
- no verdict: items whose ``ok`` is null over the arm — cut at the token ceiling
  (finish reason ``length``) or failed with an error; the bench's summary line calls
  this count « truncated ». They count as not passed.

The counts come from the item records. The summary line of each export is compared
with them, and a mismatch stops the script.

Usage (from any directory)::

    python -I myia_vllm/_iteration_log/mini_bench91_po2025/scripts/c1_table.py [--dir DIR]

Exit 0 when every export of the folder is read and placed in an arm, 1 otherwise.
"""

import argparse
import glob
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.join(HERE, "..", "passes_v2_20261231")
SIZES = {"tools": 15, "code": 30, "fr": 15, "qa": 20, "niah": 11}  # column order of the leaderboard
PREFIX = {"code": "c", "tools": "t", "fr": "f", "qa": "q", "niah": "n"}
EXPECTED_IDS = sorted(
    f"{PREFIX[section]}{number:02d}" for section, size in SIZES.items() for number in range(1, size + 1)
)

# Arms in reading order: (served name, profile, max_tokens) -> (thinking switch read in the
# header, label). The served name is the service or container the pass ran against, as the
# export header records it. ``None``: the profile does not pass ``enable_thinking``.
ARMS = [
    (("sensenova-9b", "sense_fleet", 2048), True, "SenseNova-Loop-9B AWQ, reasoning on, ceiling 2 048 (the profile served since 03/12)"),
    (("sensenova-test", "sense", 16384), True, "SenseNova-Loop-9B AWQ, reasoning on, ceiling 16 384"),
    (("sensenova-9b", "sense_fleet", 8192), True, "SenseNova-Loop-9B AWQ, reasoning on, ceiling 8 192 (05/12)"),
    (("sensenova-9b", "sense_prod", 16384), False, "SenseNova-Loop-9B AWQ, reasoning off, ceiling 16 384"),
    (("frognano-4b", "frog", 16384), False, "FrogNano-4B, no reasoning, ceiling 16 384 (the model served before SenseNova)"),
    (("mimo-test", "mimo", 16384), True, "MiMo-V2.6-Distill-Qwen-9B, reasoning on, ceiling 16 384"),
    (("mimo-test", "mimo_nothink", 16384), False, "MiMo-V2.6-Distill-Qwen-9B, reasoning off, ceiling 16 384"),
    (("bielik-test", "bielik", 16384), None, "Bielik-11B-v3.2-Instruct-AWQ, reasoning off, ceiling 16 384"),
]


def load(path):
    """Read one export and compare its summary line with its item records."""
    name = os.path.basename(path)
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    if len(lines) < 3:
        raise ValueError(f"{name}: {len(lines)} lines")
    header, summary = json.loads(lines[0]), json.loads(lines[-1])
    items = [json.loads(line) for line in lines[1:-1]]
    if not header.get("export") or not summary.get("summary"):
        raise ValueError(f"{name}: not an export written by bench_pass_export.py")
    if not (header.get("pass") == summary.get("pass") and all(item["pass"] == header["pass"] for item in items)):
        raise ValueError(f"{name}: the lines do not carry one pass name")
    if Counter(item["section"] for item in items) != Counter(SIZES):
        raise ValueError(f"{name}: the sections are not 30 code, 15 tools, 15 fr, 20 qa, 11 niah")
    if sorted(item["id"] for item in items) != EXPECTED_IDS:
        raise ValueError(f"{name}: the item ids are not c01..c30, t01..t15, f01..f15, q01..q20, n01..n11")
    if any(item["ok"] not in (True, False, None) for item in items):
        raise ValueError(f"{name}: an item verdict is neither true, false nor null")
    passed = sum(1 for item in items if item["ok"] is True)
    if passed != summary["passed"]:
        raise ValueError(f"{name}: {passed} items passed in the records, {summary['passed']} in the summary")
    tokens = sum(item["completion_tokens"] for item in items)
    if tokens != summary.get("completion_tokens"):
        raise ValueError(f"{name}: {tokens} completion tokens in the records, "
                         f"{summary.get('completion_tokens')} in the summary")
    for section, size in SIZES.items():
        count = sum(1 for item in items if item["section"] == section and item["ok"] is True)
        if summary["by_section"][section] != [count, size]:
            raise ValueError(f"{name}: {section} {count}/{size} in the records, "
                             f"{summary['by_section'][section]} in the summary")
    # The bench's « truncated » counts the items without a verdict: cut at the ceiling or failed.
    if sum(1 for item in items if item["ok"] is None) != summary["truncated"]:
        raise ValueError(f"{name}: {sum(1 for item in items if item['ok'] is None)} items without a verdict "
                         f"in the records, {summary['truncated']} in the summary")
    if summary["skipped"]:
        raise ValueError(f"{name}: {summary['skipped']} skipped item(s), the pass is not readable in full")
    return header, items, summary


def thinking_of(header):
    chat = header.get("ctk") or {}
    return bool(chat["enable_thinking"]) if "enable_thinking" in chat else None


def fmt(value):
    """12 -> '12', 13.5 -> '13.5', 13.75 -> '13.75'."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def arm_row(label, passes):
    passes = sorted(passes, key=lambda triple: triple[0]["seed"])
    scores = [summary["passed"] for _, _, summary in passes]
    passed_sets = [set(item["id"] for item in items if item["ok"] is True) for _, items, _ in passes]
    union = set().union(*passed_sets)
    never = sorted(set(EXPECTED_IDS) - union)
    tokens = sum(item["completion_tokens"] for _, items, _ in passes for item in items)
    # Per-pass quotient, then mean over the passes: the convention of the leaderboard.
    per_pass_tokens = [sum(item["completion_tokens"] for item in items) / summary["passed"]
                       for _, items, summary in passes]
    section_scores = [
        sum(summary["by_section"][section][0] for _, _, summary in passes) / len(passes)
        for section in SIZES
    ]
    seeds = [header["seed"] for header, _, _ in passes]
    minutes = [summary["minutes"] for _, _, summary in passes]
    cut = sum(1 for _, items, _ in passes for item in items if item["finish"] == "length")
    failed = sum(1 for _, items, _ in passes for item in items
                 if item["ok"] is None and item["finish"] != "length")
    no_verdict = f"{cut + failed}" + (f" ({cut} cut, {failed} failed)" if failed else f" ({cut} cut)")
    cells = [
        label,
        f"{len(passes)} ({', '.join(str(seed) for seed in seeds)})",
        ", ".join(str(score) for score in scores),
        fmt(sum(scores) / len(scores)),
    ]
    cells += [fmt(value) for value in section_scores]
    cells += [
        str(len(union)),
        ", ".join(f"`{item}`" for item in never) or "none",
        f"{sum(per_pass_tokens) / len(per_pass_tokens):.0f}",
        (f"{min(minutes):.1f} to {max(minutes):.1f}" if len(passes) > 1 else f"{minutes[0]:.1f}") + " min",
        no_verdict,
        ", ".join(f"`{header['pass']}`" for header, _, _ in passes),
    ]
    return cells


def generic_label(key, passes):
    """Label of an arm this table does not know: read from the headers, nothing guessed."""
    served, profile, ceiling = key
    switches = {thinking_of(header) for header, _, _ in passes}
    if switches == {True}:
        reasoning = "reasoning on"
    elif switches == {False}:
        reasoning = "reasoning off"
    elif switches == {None}:
        reasoning = "no reasoning switch passed"
    else:
        reasoning = "reasoning switch varies"
    ceiling_text = f"{ceiling:,}".replace(",", " ")
    return f"{served} (profile `{profile}`), {reasoning}, ceiling {ceiling_text}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default=DEFAULT_DIR, help="folder holding the exports")
    args = parser.parse_args()
    paths = sorted(glob.glob(os.path.join(args.dir, "*.jsonl")))
    if not paths:
        print(f"no export under {args.dir}", file=sys.stderr)
        return 1
    arms = {key: [] for key, _, _ in ARMS}
    known = {key: (switch, label) for key, switch, label in ARMS}
    others = {}  # a (served, profile, max_tokens) the table does not know -> its passes
    problems = []
    for path in paths:
        name = os.path.basename(path)
        try:
            header, items, summary = load(path)
            served = header.get("served")
            if not served:
                raise ValueError("the header carries no served name")
            key = (served, header["profile"], int(header["max_tokens"]))
            if key in known and thinking_of(header) != known[key][0]:
                raise ValueError(f"thinking switch {thinking_of(header)}, the arm says {known[key][0]}")
        except (ValueError, KeyError, TypeError) as exc:
            problems.append(f"{name}: {exc}")
        else:
            (arms if key in known else others).setdefault(key, []).append((header, items, summary))
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print("| Arm (served name, profile, token ceiling) | passes (seeds) | score per seed | mean /91 | "
          + " | ".join(f"{section} /{SIZES[section]}" for section in SIZES)
          + " | union | never passed | tokens per passed item | wall | no verdict | exports |")
    print("| --- | --- | --- | ---: | " + " | ".join("---:" for _ in SIZES)
          + " | ---: | --- | ---: | --- | ---: | --- |")
    for key, _, label in ARMS:
        if arms[key]:
            print("| " + " | ".join(arm_row(label, arms[key])) + " |")
    for key in sorted(others, key=lambda triple: (str(triple[0]), str(triple[1]), triple[2])):
        print("| " + " | ".join(arm_row(generic_label(key, others[key]), others[key])) + " |")
    placed = sum(len(passes) for passes in arms.values()) + sum(len(passes) for passes in others.values())
    print(f"{len(paths)} export(s) read, {placed} placed in an arm", file=sys.stderr)
    return 0 if placed == len(paths) else 1


if __name__ == "__main__":
    sys.exit(main())
