"""One line per variant from the bench_<tag>.json files of run_muse_variants.sh (medians of the repeats).

usage: python variants_table.py <folder> [reference tag, default v0]
"""
from __future__ import annotations

import glob
import json
import os
import statistics
import sys

PHASES = [("single", "single"), ("burst16", "rafale"), ("6x12K", "moyen"), ("32K cold", "froid"), ("32K replay", "rejoue")]


def runs(data, key):
    """The list of repeats stored under `key`, at any depth."""
    if isinstance(data, dict):
        for k, v in data.items():
            if k == key and isinstance(v, (list, dict)):
                if isinstance(v, list):
                    return v
                inner = [x for x in v.values() if isinstance(x, list)]
                return inner[0] if len(inner) == 1 else [v]
            found = runs(v, key)
            if found:
                return found
    return None


def med(rows, field):
    values = [r[field] for r in rows or [] if isinstance(r, dict) and isinstance(r.get(field), (int, float))]
    return statistics.median(values) if values else None


def main() -> int:
    folder, ref = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "v0"
    data = {}
    for path in sorted(glob.glob(os.path.join(folder, "bench_*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        data[d.get("tag", os.path.basename(path))] = d
    if not data:
        print("no bench_*.json in", folder)
        return 2
    print(f"{'variant':10s} {'boot s':>7s} {'KV tokens':>10s} " + " ".join(f"{n + ' tok/s':>17s} {'TTFT s':>7s}" for n, _ in PHASES))
    base = data.get(ref)
    for tag, d in sorted(data.items(), key=lambda kv: (kv[0] != ref, kv[0])):
        cells = []
        for _, key in PHASES:
            rows = runs(d, key)
            rate, ttft = med(rows, "tok_s_agrege"), med(rows, "ttft_p50_s")
            b = med(runs(base, key), "tok_s_agrege") if base and tag != ref else None
            delta = f" ({(rate / b - 1) * 100:+.0f}%)" if rate and b else ""
            cells.append(f"{(f'{rate:.1f}' if rate else '-') + delta:>17s} {(f'{ttft:.2f}' if ttft else '-'):>7s}")
        print(f"{tag:10s} {d.get('boot_s') or 0:7.0f} {d.get('gpu_kv_cache_tokens') or 0:10d} " + " ".join(cells))
    return 0


if __name__ == "__main__":
    sys.exit(main())
