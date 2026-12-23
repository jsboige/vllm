#!/usr/bin/env python3
"""Put a finetune's own projections back, unquantized, into a 4-bit quant of that finetune.

`ukisai/Swift-Qwen4-35B-A3B` changes 130 tensors of Qwen4, the attention and DeltaNet projections, by
0.11 % of their norm. The W4A16 quant of Swift on this seat stores them in 4 bits, with a rounding error
of 15 %. This script writes a copy of the quant whose projections are Swift's own BF16 tensors. The
experts and everything else keep their bytes. No GPU, no calibration. Measurements:
`_iteration_log/muse_glimmer_15_eval/ROUND2_20261221.md`, section of 23/12.

    restore_projections.py plan  --quant <dir> --blob <file>              # default step: reads headers only
    restore_projections.py fetch --quant <dir> --blob <file>              # 2.56 GB, resumable
    restore_projections.py build --quant <dir> --blob <file> --out <dir>  # new directory, quant untouched

`<file>` is a safetensors file, linked into the new model as it is. `build` rewrites the shards that held
a 4-bit projection and hard-links every other file, so `--out` and `--blob` must be on the file system of
the quant. Written pages are handed back as the copy goes (POSIX_FADV_DONTNEED): the page cache of a WSL
VM is host memory. Standard library only. Linux only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

DONOR = "ukisai/Swift-Qwen4-35B-A3B"
DONOR_REVISION = "1b5a2e9eaf9d57d36a89038e9dfcf17cf603e10f"
PROJECTIONS = (
    r"^(model\.language_model\.layers\.\d+\."
    r"(?:linear_attn\.(?:in_proj_qkv|in_proj_z|out_proj)|self_attn\.[qkvo]_proj))\.weight$"
)
EXPECTED = 130
PACKED = ("weight_packed", "weight_scale", "weight_shape", "weight_zero_point")
NEW_SHARD = "model-projections.safetensors"
INDEX = "model.safetensors.index.json"
AGENT = {"User-Agent": "generic-client/1.0"}
CHUNK = 16 * 1024 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


class Donor:
    """Range reads on one pinned revision; one Hub lookup per file, then its storage address."""

    def __init__(self, repo: str, revision: str) -> None:
        self.root = f"https://huggingface.co/{repo}/resolve/{revision}/"
        self.address: dict[str, str] = {}

    def lookup(self, name: str) -> str:
        if name in self.address:
            return self.address[name]
        target = self.root + name
        for _ in range(4):
            try:
                _opener.open(urllib.request.Request(target, headers=AGENT, method="HEAD"), timeout=60)
            except urllib.error.HTTPError as err:
                if err.code == 429:
                    time.sleep(120)
                    continue
                if err.code not in (301, 302, 303, 307, 308):
                    raise
                target = err.headers["Location"]
                if not target.startswith("http"):
                    target = "https://huggingface.co" + target
            self.address[name] = target
            return target
        raise SystemExit(f"{name}: lookup refused by the Hub (429)")

    def read(self, name: str, offset: int, length: int) -> bytes:
        last: Exception | None = None
        for attempt in range(5):
            try:
                span = {"Range": f"bytes={offset}-{offset + length - 1}"}
                request = urllib.request.Request(self.lookup(name), headers={**AGENT, **span})
                with urllib.request.urlopen(request, timeout=120) as answer:
                    data = answer.read(length + 1)
                if len(data) == length:
                    return data
                last = OSError(f"{len(data)} bytes instead of {length}")
            except (OSError, urllib.error.URLError) as err:
                last = err
                self.address.pop(name, None)  # a signed address expires
            time.sleep(3 * (attempt + 1))
        raise SystemExit(f"{name}: {last}")

    def text(self, name: str) -> str:
        request = urllib.request.Request(self.root + name, headers=AGENT)
        with urllib.request.urlopen(request, timeout=60) as answer:
            return answer.read().decode("utf-8")


def local_read(path: str, offset: int, length: int) -> bytes:
    with open(path, "rb") as handle:
        handle.seek(offset)
        return handle.read(length)


def read_header(read, path: str) -> tuple[int, dict]:
    """Offset of the data section and the raw header of a safetensors file."""
    size = struct.unpack("<Q", read(path, 0, 8))[0]
    if not 0 < size < 200_000_000:
        raise SystemExit(f"{path}: implausible header size {size}")
    return 8 + size, json.loads(read(path, 8, size))


def make_header(entries: dict[str, dict], metadata: dict | None = None) -> bytes:
    """Header of a file whose tensors follow each other in the order of `entries`."""
    header: dict[str, dict] = {"__metadata__": metadata} if metadata else {}
    position = 0
    for name, entry in entries.items():
        length = entry["data_offsets"][1] - entry["data_offsets"][0]
        header[name] = {**entry, "data_offsets": [position, position + length]}
        position += length
    text = json.dumps(header, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 8)  # the format wants the data aligned on 8 bytes
    return struct.pack("<Q", len(text)) + text


def load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def make_plan(quant: str, donor: Donor, pattern: str, expected: int) -> dict:
    """What leaves, what enters. Refused unless the quant holds each selected module in packed form."""
    ours = load_json(os.path.join(quant, INDEX))["weight_map"]
    theirs = json.loads(donor.text(INDEX))["weight_map"]
    names = sorted(name for name in theirs if re.search(pattern, name))
    if len(names) != expected:
        raise SystemExit(f"{len(names)} donor tensors selected, {expected} expected")
    modules = [name.removesuffix(".weight") for name in names]
    dropped = {f"{module}.{part}" for module in modules for part in PACKED} & set(ours)
    odd = [m for m in modules if m + ".weight" in ours or not {f"{m}.weight_packed", f"{m}.weight_scale"} <= dropped]
    if odd:
        raise SystemExit(f"{len(odd)} modules are not in packed form in the quant, first: {odd[0]}")
    headers = {name: read_header(donor.read, name) for name in sorted({theirs[n] for n in names})}
    entries, sources = {}, {}
    shapes = {}
    for shard in sorted({ours[f"{m}.weight_packed"] for m in modules}):
        shapes.update(read_header(local_read, os.path.join(quant, shard))[1])
    for module, name in zip(modules, names):
        start, header = headers[theirs[name]]
        entry = header[name]
        packed = shapes[f"{module}.weight_packed"]["shape"]
        if entry["dtype"] != "BF16" or [packed[0], packed[1] * 8] != entry["shape"]:
            raise SystemExit(f"{name}: {entry['dtype']}{entry['shape']} does not match packed {packed}")
        entries[name] = entry
        sources[name] = (theirs[name], start + entry["data_offsets"][0])
    return {
        "modules": modules, "entries": entries, "sources": sources, "dropped": dropped,
        "shards": sorted({ours[name] for name in dropped}), "header": make_header(entries, {"format": "pt"}),
    }


def fetch(plan: dict, donor: Donor, blob: str, workers: int) -> None:
    """Write the donor tensors as one safetensors file; `<blob>.json` keeps their hashes."""
    ledger, done = blob + ".json", {}
    if os.path.exists(ledger):
        done = load_json(ledger)["sha256"]
    places, position = {}, len(plan["header"])
    for name, entry in plan["entries"].items():
        length = entry["data_offsets"][1] - entry["data_offsets"][0]
        places[name] = (position, length)
        position += length
    fd = os.open(blob, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        os.ftruncate(fd, position)
        os.pwrite(fd, plan["header"], 0)
        # A hash in the ledger counts only while the bytes on disk still match it.
        done = {n: h for n, h in done.items() if hashlib.sha256(os.pread(fd, places[n][1], places[n][0])).hexdigest() == h}
        todo = [name for name in places if name not in done]
        print(f"fetch: {len(done)} already here, {len(todo)} to read", flush=True)

        def one(name: str) -> tuple[str, str]:
            shard, offset = plan["sources"][name]
            data = donor.read(shard, offset, places[name][1])
            os.pwrite(fd, data, places[name][0])
            return name, hashlib.sha256(data).hexdigest()

        started = time.time()
        with ThreadPoolExecutor(workers) as pool:
            for number, (name, digest) in enumerate(pool.map(one, todo), 1):
                done[name] = digest
                if number % 20 == 0 or number == len(todo):
                    os.fsync(fd)
                    with open(ledger, "w", encoding="utf-8") as handle:
                        json.dump({"donor": donor.root, "sha256": done}, handle, indent=1)
                    print(f"fetch: {number}/{len(todo)} in {time.time() - started:.0f} s", flush=True)
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(fd)


def digests(path: str, wanted: set[str]) -> dict[str, str]:
    """SHA-256 of each wanted tensor of a safetensors file, read without filling the page cache."""
    start, header = read_header(local_read, path)
    result = {}
    fd = os.open(path, os.O_RDONLY)
    try:
        for name in wanted & set(header):
            begin, end = (start + x for x in header[name]["data_offsets"])
            digest = hashlib.sha256()
            while begin < end:
                data = os.pread(fd, min(CHUNK, end - begin), begin)
                if not data:
                    raise SystemExit(f"{path}: {name} is cut short")
                digest.update(data)
                begin += len(data)
            result[name] = digest.hexdigest()
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(fd)
    return result


def rewrite(source: str, target: str, dropped: set[str]) -> int:
    """Copy a shard without the dropped tensors, then compare every kept tensor with the source."""
    start, header = read_header(local_read, source)
    metadata = header.pop("__metadata__", None)
    kept = dict(sorted(((n, e) for n, e in header.items() if n not in dropped), key=lambda x: x[1]["data_offsets"][0]))
    src = os.open(source, os.O_RDONLY)
    dst = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        head = make_header(kept, metadata)
        written = os.write(dst, head)
        pending = 0
        for entry in kept.values():
            begin, end = (start + x for x in entry["data_offsets"])
            while begin < end:
                data = os.pread(src, min(CHUNK, end - begin), begin)
                if not data or os.write(dst, data) != len(data):
                    raise SystemExit(f"{target}: short read or short write")
                begin += len(data)
                written += len(data)
                pending += len(data)
                if pending >= 16 * CHUNK:
                    os.fdatasync(dst)
                    os.posix_fadvise(src, 0, 0, os.POSIX_FADV_DONTNEED)
                    os.posix_fadvise(dst, 0, 0, os.POSIX_FADV_DONTNEED)
                    pending = 0
        os.fsync(dst)
        os.posix_fadvise(dst, 0, 0, os.POSIX_FADV_DONTNEED)
    finally:
        os.close(src)
        os.close(dst)
    if os.path.getsize(target) != written or digests(source, set(kept)) != digests(target, set(kept)):
        raise SystemExit(f"{target}: kept tensors differ from the source")
    return len(kept)


def build(plan: dict, quant: str, blob: str, out: str, about: dict) -> None:
    ledger = load_json(blob + ".json")
    if ledger["donor"] != about["donor"]:
        raise SystemExit(f"{blob} comes from {ledger['donor']}, not from {about['donor']}")
    if digests(blob, set(plan["entries"])) != ledger["sha256"] or set(ledger["sha256"]) != set(plan["entries"]):
        raise SystemExit(f"{blob} is incomplete or changed: run `fetch` again")
    os.makedirs(out)  # an existing directory is refused: nothing is ever overwritten
    edited = {INDEX, "config.json", "quantization_config.json"}
    for root, _, files in os.walk(quant):
        for name in files:
            relative = os.path.relpath(os.path.join(root, name), quant)
            if relative in edited or relative in plan["shards"]:
                continue
            target = os.path.join(out, relative)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.link(os.path.realpath(os.path.join(root, name)), target)
    os.link(blob, os.path.join(out, NEW_SHARD))
    for shard in plan["shards"]:
        started = time.time()
        kept = rewrite(os.path.join(quant, shard), os.path.join(out, shard), plan["dropped"])
        print(f"build: {shard}: {kept} tensors kept, identical, {time.time() - started:.0f} s", flush=True)

    index = load_json(os.path.join(quant, INDEX))
    index["weight_map"] = {n: f for n, f in index["weight_map"].items() if n not in plan["dropped"]}
    index["weight_map"].update(dict.fromkeys(plan["entries"], NEW_SHARD))
    index.get("metadata", {}).pop("total_size", None)  # was the size of the old set
    config = load_json(os.path.join(quant, "config.json"))
    config["quantization_config"]["ignore"] = [*config["quantization_config"]["ignore"], *plan["modules"]]
    outputs = {INDEX: index, "config.json": config, "BUILD.json": {**about, "sha256": ledger["sha256"]}}
    sidecar = os.path.join(quant, "quantization_config.json")
    if os.path.exists(sidecar):
        outputs["quantization_config.json"] = {**load_json(sidecar), "ignore": config["quantization_config"]["ignore"]}
    for name, content in outputs.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as handle:
            json.dump(content, handle, indent=2, ensure_ascii=False)


def check(out: str) -> None:
    """The index and the files must name exactly the same tensors."""
    listed: dict[str, str] = load_json(os.path.join(out, INDEX))["weight_map"]
    found: dict[str, str] = {}
    for name in sorted(set(listed.values())):
        header = read_header(local_read, os.path.join(out, name))[1]
        header.pop("__metadata__", None)
        found.update(dict.fromkeys(header, name))
    if found != listed:
        raise SystemExit(f"index and files disagree on {len(found.items() ^ listed.items())} entries")
    print(f"check: {len(found)} tensors, index and files agree")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", nargs="?", default="plan", choices=("plan", "fetch", "build"))
    parser.add_argument("--quant", required=True, help="snapshot directory of the 4-bit quant")
    parser.add_argument("--blob", required=True, help="safetensors file that receives the projections")
    parser.add_argument("--out", help="new model directory (build)")
    parser.add_argument("--donor", default=DONOR)
    parser.add_argument("--donor-revision", default=DONOR_REVISION)
    parser.add_argument("--pattern", default=PROJECTIONS)
    parser.add_argument("--expected", type=int, default=EXPECTED, help="number of tensors the pattern must select")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.step == "build" and not args.out:
        parser.error("build needs --out")

    donor = Donor(args.donor, args.donor_revision)
    plan = make_plan(args.quant, donor, args.pattern, args.expected)
    size = sum(e["data_offsets"][1] - e["data_offsets"][0] for e in plan["entries"].values())
    rewritten = sum(os.path.getsize(os.path.join(args.quant, shard)) for shard in plan["shards"])
    print(f"plan: {len(plan['entries'])} projections to fetch, {size / 1e9:.2f} GB")
    print(f"plan: {len(plan['dropped'])} packed tensors leave {len(plan['shards'])} shards, {rewritten / 1e9:.2f} GB to rewrite")
    if args.step == "fetch":
        fetch(plan, donor, args.blob, args.workers)
    elif args.step == "build":
        about = {"quant": os.path.realpath(args.quant), "donor": donor.root}
        build(plan, args.quant, args.blob, args.out, about)
        check(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
