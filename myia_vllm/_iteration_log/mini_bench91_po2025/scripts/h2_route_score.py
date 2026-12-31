#!/usr/bin/env python
"""Score a router result of H2 against the published passes of the two producers. No model call.

The router result is a JSON list with one record per bench item: `id`, `section` (the bench's own
section, checked against the exports), `gated` (the facade's `ok`), `predicted` (the gated class,
or null), `stage`, and optionally `draft` (the class read in the ungated answer). Rule R is
replayed: `code` -> R1 (MiniCPM5-JuskoDynamic, po-2026's four passes), any other class -> R2
(SenseNova, this seat's passes). An item without a usable class goes to R2 and is `defaulted`.

The readings are those fixed in ../preregistrations/PREREGISTRATION-H2-routeur-trio.md, on the 16
pairings of one R1 pass and one R2 pass:

- class: classes equal to the bench's section; the misses that change a route; `defaulted`;
- L = sum over the pairings of (oracle routing by true section - routed score): 0 « holds »,
  1..16 « within noise », 17 and more « costs »;
- G = mean over the pairings of (routed score - the better member alone of that pairing): +1.0 and
  more, with more pairings above 0 than at or under it, « gain »; -1.0 and under « loss »; else
  « no gain ».

With a router file, two lines: `primary` (the gated class only) and `draft` (the ungated answer
where the gate refused).

Usage (from any directory)::

    python -I myia_vllm/_iteration_log/mini_bench91_po2025/scripts/h2_route_score.py --router FILE
    python -I ... --perfect   (control: route by the true section, no file)
    python -I ... --blank     (control: no class at all, every item defaulted)
    python -I ... --mirror    (control: code -> R2, the rest -> R1)

Exit 0 when four R1 passes and four R2 passes per ceiling are read and the 91 items are seen once.
"""

import argparse
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trio_oracle as oracle  # noqa: E402

CLASSES = ["code", "tools", "fr", "qa", "niah"]


def takes_r1(section):
    """Rule R: code, and only code, leaves the standing member."""
    return section == "code"


def routed_ok(section_of, items1, items2, item_id):
    """Verdict of the producer rule R sends this item to; R2 when there is no usable class."""
    section = section_of.get(item_id)
    return oracle.ok(items1 if section in CLASSES and takes_r1(section) else items2, item_id)


def readings(label, section_of, true_section, r1, r2, ids, alone_r1, alone_r2, out):
    misses = [i for i in ids if section_of.get(i) != true_section[i]]
    changes = sorted(i for i in misses if section_of.get(i) in CLASSES
                     and takes_r1(section_of[i]) != takes_r1(true_section[i]))
    defaulted = sorted(i for i in ids if section_of.get(i) not in CLASSES)
    confusions = dict(sorted(Counter((true_section[i], str(section_of.get(i))) for i in misses).items()))
    losses, gains, routed, routed83 = [], [], [], []
    for a, (_, items2) in enumerate(r2):
        for b, (_, items1) in enumerate(r1):
            route = sum(1 for i in ids if routed_ok(section_of, items1, items2, i))
            best = sum(1 for i in ids if routed_ok(true_section, items1, items2, i))
            losses.append(best - route)
            gains.append(route - max(alone_r1[b], alone_r2[a]))
            routed.append(route)
            routed83.append(sum(1 for i in ids if i not in oracle.OVER_THE_CEILING
                                and routed_ok(section_of, items1, items2, i)))
    loss = sum(losses)
    word1 = "holds" if loss == 0 else "within noise" if loss <= 16 else "costs"
    gain = sum(gains) / len(gains)
    above = sum(1 for g in gains if g > 0)
    word2 = "gain" if gain >= 1.0 and above > len(gains) - above else "loss" if gain <= -1.0 else "no gain"
    print(f"   [{label}] class equal to the bench's section: {len(ids) - len(misses)}/{len(ids)}; "
          f"misses that change a route: {len(changes)} {changes}; defaulted: {len(defaulted)}")
    print(f"       confusions (true section, router): {confusions}")
    print(f"       routed: mean {sum(routed) / len(routed):.2f}, min {min(routed)}, max {max(routed)}; "
          f"on the 83: mean {sum(routed83) / len(routed83):.2f}")
    print(f"       L = {loss:+d} {losses} -> {word1}")
    print(f"       G = {gain:+.2f} (min {min(gains):+d}, max {max(gains):+d}); pairings above 0: {above}, "
          f"at or under 0: {len(gains) - above} -> {word2}")
    out[label] = {"class_equal": len(ids) - len(misses), "route_changes": changes, "defaulted": len(defaulted),
                  "L": loss, "word1": word1, "G": round(gain, 3), "word2": word2,
                  "routed_mean": round(sum(routed) / len(routed), 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--router", help="JSON list of the router's records")
    parser.add_argument("--perfect", action="store_true", help="control: route by the true section")
    parser.add_argument("--blank", action="store_true", help="control: no class at all")
    parser.add_argument("--mirror", action="store_true", help="control: code -> R2, the rest -> R1")
    parser.add_argument("--r1-dir", default=oracle.R1_DIR)
    parser.add_argument("--r2-dir", default=oracle.R2_DIR)
    parser.add_argument("--calls", type=int, help="router calls of the run, printed beside the readings")
    parser.add_argument("--wall", type=float, help="wall seconds of the run")
    parser.add_argument("--json", help="write the readings to this file")
    args = parser.parse_args()
    if sum(1 for flag in (args.router, args.perfect, args.blank, args.mirror) if flag) != 1:
        parser.error("give exactly one of --router, --perfect, --blank, --mirror")
    r1 = oracle.passes(args.r1_dir, lambda h: str(h.get("served", "")).startswith("minicpm5"))

    def is_r2(header, ceiling, profile):
        return (str(header.get("served", "")).startswith("sensenova") and header.get("profile") == profile
                and int(header.get("max_tokens", 0)) == ceiling and (header.get("ctk") or {}).get("enable_thinking") is True)

    r2_at = {ceiling: oracle.passes(args.r2_dir, lambda h, c=ceiling, p=profile: is_r2(h, c, p))
             for ceiling, profile in ((2048, "sense_fleet"), (16384, "sense"))}
    if len(r1) != 4 or any(len(r2) != 4 for r2 in r2_at.values()):
        print(f"R1 passes: {len(r1)}, R2 passes: " + ", ".join(f"{c}: {len(p)}" for c, p in r2_at.items()),
              file=sys.stderr)
        return 1
    ids = sorted(r1[0][1])
    true_section = {i: r1[0][1][i]["section"] for i in ids}
    if args.router:
        with open(args.router, encoding="utf-8") as handle:
            records = json.load(handle)
        seen = set()
        for record in records:
            if record["id"] in seen:
                print(f"id read twice: {record['id']}", file=sys.stderr)
                return 1
            seen.add(record["id"])
        if seen != set(ids):
            print(f"items missing: {sorted(set(ids) - seen)}; unknown: {sorted(seen - set(ids))}", file=sys.stderr)
            return 1
        for record in records:
            if record.get("section") != true_section[record["id"]]:
                print(f"section differs from the export on {record['id']}", file=sys.stderr)
                return 1
        stages = dict(sorted(Counter(str(r.get("stage")) for r in records).items()))
        print(f"router file: {os.path.basename(args.router)}; stages: {stages}; "
              f"gated: {sum(1 for r in records if r.get('gated') is True)}/{len(records)}")
        gated = {r["id"]: r.get("predicted") if r.get("gated") is True else None for r in records}
        draft = {r["id"]: r.get("draft") or gated[r["id"]] for r in records}
        lines = [("primary", gated), ("draft", draft)]
    elif args.perfect:
        lines = [("perfect control", true_section)]
    elif args.blank:
        lines = [("blank control", {})]
    else:
        lines = [("mirror control", {i: "tools" if s == "code" else "code" for i, s in true_section.items()})]
    if args.calls is not None or args.wall is not None:
        print(f"router calls: {args.calls}; wall seconds: {args.wall}")
    alone_r1 = [sum(1 for i in ids if oracle.ok(items, i)) for _, items in r1]
    out = {}
    for ceiling, r2 in r2_at.items():
        alone_r2 = [sum(1 for i in ids if oracle.ok(items, i)) for _, items in r2]
        print(f"== R2 = SenseNova, ceiling {ceiling}: alone {alone_r2}; R1 alone {alone_r1}")
        out[str(ceiling)] = {}
        for label, section_of in lines:
            readings(label, section_of, true_section, r1, r2, ids, alone_r1, alone_r2, out[str(ceiling)])
    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(out, handle, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
