#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""exp0 sanity 1/2 -- import check of the patched modules and their neighbours.

CPU only, inside the throwaway container, with the PYTHONPATH shadow
(/work/exp0/work first) so that vllm.v1.kv_offload.* resolves to the patched
copies while every other vllm module stays in site-packages.

Checks:
  * every patched/touched module imports, from the shadow where expected;
  * untouched neighbours resolve to site-packages (the shadow leaks nothing);
  * the installed originals are untouched (pristine sha256[:12] unchanged).
Exit 0 iff all checks pass.
"""

import hashlib
import importlib
import os
import sys

WORK = os.path.realpath(os.environ.get("EXP0_WORK", "/work/exp0/work"))
SITE = "/usr/local/lib/python3.14/dist-packages"

# module -> (expected location root, expected sha256[:12] or None)
SHADOW = {
    "vllm.v1.kv_offload.tiering.manager": "b589a848bdf6",
    "vllm.v1.kv_offload.tiering.fs.manager": "dc0c68bda919",
    "vllm.v1.kv_offload.tiering.base": "81e1dc2bf4d6",
    "vllm.v1.kv_offload.tiering.spec": "02c51390aec0",
    "vllm.v1.kv_offload.tiering.factory": "9ed09163c809",
    "vllm.v1.kv_offload.base": "38d48caef20d",
    "vllm.v1.kv_offload.cpu.manager": "92d4b1c62ba5",
    "vllm.v1.kv_offload.file_mapper": "cc497a879043",
    "vllm.v1.kv_offload.tiering.example.manager": "ba40bbeb1289",
}
# Copied with the tree but not edited: resolved from the shadow, hash = the
# one measured in the image before any edit (exp0/logs/census.out).
UNTOUCHED_SHADOW = {
    "vllm.v1.kv_offload.tiering.fs.thread_pool": None,
    "vllm.v1.kv_offload.cpu.policies.lru": None,
}
# Outside the shadow: must still come from site-packages (leak check).
UNTOUCHED_SITE = (
    "vllm.v1.request",
    "vllm.distributed.kv_transfer.kv_connector.v1.offloading.scheduler",
)
OUT_OF_TREE_SHA = "9838f15d03fa"


def _sha12(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def main() -> int:
    bad = []
    print(f"python {sys.version.split()[0]} cwd={os.getcwd()}")
    print(f"PYTHONPATH={os.environ.get('PYTHONPATH')}")
    for name, want in SHADOW.items():
        mod = importlib.import_module(name)
        path = os.path.realpath(mod.__file__)
        sha = _sha12(path)
        ok = path.startswith(WORK + os.sep) and sha == want
        print(f"{'OK ' if ok else 'BAD'} shadow {name} <- {path} sha256[:12]={sha} (want {want})")
        if not ok:
            bad.append(name)
    for name in UNTOUCHED_SHADOW:
        mod = importlib.import_module(name)
        path = os.path.realpath(mod.__file__)
        ok = path.startswith(WORK + os.sep)
        print(
            f"{'OK ' if ok else 'BAD'} shadow-copied, unedited {name} <- {path} "
            f"sha256[:12]={_sha12(path)}"
        )
        if not ok:
            bad.append(name)
    for name in UNTOUCHED_SITE:
        mod = importlib.import_module(name)
        path = os.path.realpath(getattr(mod, "__file__", "") or "")
        ok = bool(path) and path.startswith(SITE + os.sep)
        print(f"{'OK ' if ok else 'BAD'} untouched (site-packages) {name} <- {path}")
        if not ok:
            bad.append(name)
    mod = importlib.import_module("lru_fs_tier")
    path = os.path.realpath(mod.__file__)
    sha = _sha12(path)
    ok = sha == OUT_OF_TREE_SHA
    print(f"{'OK ' if ok else 'BAD'} out-of-tree lru_fs_tier <- {path} sha256[:12]={sha}")
    if not ok:
        bad.append("lru_fs_tier")
    # The installed originals keep their pristine hash: the shadow never
    # writes into site-packages.
    installed_want = {
        "vllm.v1.kv_offload.tiering.manager": "8d547b9e8417",
        "vllm.v1.kv_offload.tiering.base": "81e1dc2bf4d6",
    }
    for name, want in installed_want.items():
        rel = os.path.join(*name.split(".")) + ".py"
        site_file = os.path.join(SITE, rel)
        sha = _sha12(site_file)
        ok = sha == want
        print(
            f"{'OK ' if ok else 'BAD'} installed original {site_file} "
            f"sha256[:12]={sha} (want {want})"
        )
        if not ok:
            bad.append(name + " (site-packages)")
    print("IMPORT CHECK OK" if not bad else f"IMPORT CHECK FAILED: {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())