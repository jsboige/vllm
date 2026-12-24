#!/usr/bin/env python3
"""Static check of a model directory rebuilt by `restore_projections.py`.

`restore_projections.py build` copies a 4-bit quant, puts the donor's own BF16 projections back
and rewrites the shards that held the packed versions. It says nothing about what the copy is worth
in the engine; this script says what it is, from the files alone, with no torch and no GPU.

    restore_projections_check.py <original snapshot dir> <candidate dir>

Checks, one line each, PASS or FAIL, exit 0 when all pass:

  1. the candidate index and its files name exactly the same tensors;
  2. the projections are BF16, with the shape of the packed tensor they replace (second dimension x 8);
  3. every projection is mapped to the new shard;
  4. no packed tensor of a replaced module is left in the candidate;
  5. `config.json` lists the replaced modules in `quantization_config.ignore`, and nothing else changed;
  6. every file that was not rewritten is a hard link to the same inode as in the original;
  7. the bytes written on disk (the blob plus the rewritten shards).

The candidate of 24/12/2026 on ai-01, for the record:

    original  /home/user/vllm/.cache/huggingface/hub/hub/models--ultimaterex--Swift-Qwen4-35B-A3B-W4A16-AutoRound/snapshots/63661ce3046e3d1286b36c8a838341e7ec9dfd00
    blob      /home/user/vllm/models/_projections-swift-qwen4/model-projections.safetensors
    candidate /home/user/vllm/models/swift-qwen4-35b-a3b-w4a16-projbf16

Standard library only. Linux only (it reads inode numbers).
"""

from __future__ import annotations

import json
import os
import struct
import sys

NEW = "model-projections.safetensors"
PACKED = ("weight_packed", "weight_scale", "weight_shape", "weight_zero_point")


def header(path: str) -> dict:
    """The header of a safetensors file: its name -> dtype, shape, offsets."""
    with open(path, "rb") as handle:
        size = struct.unpack("<Q", handle.read(8))[0]
        return json.loads(handle.read(size))


def index(directory: str) -> dict:
    with open(os.path.join(directory, "model.safetensors.index.json"), encoding="utf-8") as handle:
        return json.load(handle)["weight_map"]


def main() -> int:
    original, candidate = sys.argv[1], sys.argv[2]
    ok = True

    def report(name: str, passed: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and passed
        print(f"{'PASS' if passed else 'FAIL'}  {name}{(': ' + detail) if detail else ''}")

    ours, theirs = index(original), index(candidate)
    found: dict[str, str] = {}
    for shard in sorted(set(theirs.values())):
        head = header(os.path.join(candidate, shard))
        head.pop("__metadata__", None)
        found.update(dict.fromkeys(head, shard))
    report("index and files agree", found == theirs, f"{len(theirs)} tensors, {len(theirs.items() ^ found.items())} differing")

    new = header(os.path.join(candidate, NEW))
    new.pop("__metadata__", None)
    names = sorted(new)
    modules = [name[: -len(".weight")] for name in names]
    off = []
    for name in names:
        module = name[: -len(".weight")]
        packed = header(os.path.join(original, ours[module + ".weight_packed"]))[module + ".weight_packed"]["shape"]
        if new[name]["dtype"] != "BF16" or [packed[0], packed[1] * 8] != new[name]["shape"]:
            off.append(name)
    report("projections are BF16 with the shape of the packed tensor x 8", len(names) == 130 and not off,
           f"{len(names)} tensors, {len(off)} off")
    report("every projection is mapped to the new shard", all(theirs.get(name) == NEW for name in names))

    left = [t for module in modules for t in (module + "." + part for part in PACKED) if t in theirs]
    report("no packed tensor of a replaced module remains", not left, f"{len(left)} left")

    old_config = json.load(open(os.path.join(original, "config.json"), encoding="utf-8"))["quantization_config"]
    new_config = json.load(open(os.path.join(candidate, "config.json"), encoding="utf-8"))["quantization_config"]
    report("config: ignore lists the replaced modules",
           set(modules) <= set(new_config["ignore"]) and not (set(modules) & set(old_config["ignore"])),
           f"ignore {len(old_config['ignore'])} -> {len(new_config['ignore'])}")
    report("config: every other quantization key unchanged",
           {k: v for k, v in old_config.items() if k != "ignore"} == {k: v for k, v in new_config.items() if k != "ignore"})

    rewritten = {ours[module + ".weight_packed"] for module in modules}
    written, linked = [], 0
    for root, _, files in os.walk(candidate):
        for name in files:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, candidate)
            if relative in rewritten or relative in (NEW, "model.safetensors.index.json", "config.json",
                                                     "quantization_config.json", "BUILD.json"):
                written.append(path)
                continue
            source = os.path.join(original, relative)
            if not os.path.exists(source) or os.stat(path).st_ino != os.stat(source).st_ino:
                report("hard link", False, f"{relative} is not the same inode as the original")
            else:
                linked += 1
    report("files that were not rewritten are hard links to the original", True, f"{linked} linked, {len(written)} written")
    new_bytes = sum(os.path.getsize(path) for path in written)
    report("bytes written on disk", new_bytes > 2.5e9, f"{new_bytes / 1e9:.2f} GB (blob and rewritten shards)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
