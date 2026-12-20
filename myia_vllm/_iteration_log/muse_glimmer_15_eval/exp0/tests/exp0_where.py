# SPDX-License-Identifier: Apache-2.0
"""exp0 pytest plugin: prove which code is under test.

Loaded with ``-p exp0_where`` (PYTHONPATH includes /work/exp0/tests).
At configure time it prints one ``[exp0]`` line per identity fact and aborts
the session (pytest UsageError, exit 4) if a kv_offload module was NOT loaded
from the patched shadow (/work/exp0/work, see exp0/port.py and
exp0/work/vllm/__init__.py). CPU only: nothing here touches a GPU.
"""

import hashlib
import os

import pytest

EXPECTED = (
    "vllm.v1.kv_offload.tiering.manager",
    "vllm.v1.kv_offload.tiering.fs.manager",
    "vllm.v1.kv_offload.tiering.spec",
    "vllm.v1.kv_offload.base",
)


def _sha12(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def _facts():
    import vllm
    import vllm.v1.kv_offload.tiering.manager as tm  # noqa: F401  (early load)

    work = os.path.realpath(os.environ.get("EXP0_WORK", "/work/exp0/work"))
    out = [
        f"[exp0] python {os.sys.version.split()[0]} vllm "
        f"{getattr(vllm, '__version__', '?')} from {vllm.__file__}"
    ]
    bad = []
    for name in EXPECTED:
        mod = __import__(name, fromlist=["__name__"])
        path = os.path.realpath(mod.__file__)
        ok = path.startswith(work + os.sep)
        out.append(
            f"[exp0] {'OK ' if ok else 'BAD'} {name} <- {path} "
            f"sha256[:12]={_sha12(path)}"
        )
        if not ok:
            bad.append(path)
    try:
        import lru_fs_tier

        p = os.path.realpath(lru_fs_tier.__file__)
        out.append(f"[exp0] lru_fs_tier <- {p} sha256[:12]={_sha12(p)}")
    except Exception as exc:  # deploy/tier suites import it themselves
        out.append(f"[exp0] lru_fs_tier not importable yet: {exc!r}")
    out.append(
        "[exp0] env MYIA_FS_ADMIT_MIN_HITS={!r} MYIA_FS_ADMIT_GDN_LATEST={!r} "
        "MYIA_FS_SKIP_REWRITE={!r} MYIA_FS_TOUCH={!r} "
        "CUDA_VISIBLE_DEVICES={!r}".format(
            os.environ.get("MYIA_FS_ADMIT_MIN_HITS"),
            os.environ.get("MYIA_FS_ADMIT_GDN_LATEST"),
            os.environ.get("MYIA_FS_SKIP_REWRITE"),
            os.environ.get("MYIA_FS_TOUCH"),
            os.environ.get("CUDA_VISIBLE_DEVICES"),
        )
    )
    tm_file = os.path.realpath(tm.__file__)
    out.append(f"[exp0] manager sha256[:12]={_sha12(tm_file)} (expect b589a848bdf6)")
    return out, bad


def pytest_configure(config):
    try:
        facts, bad = _facts()
    except Exception as exc:  # pragma: no cover - a broken shadow is a red run
        raise pytest.UsageError(f"[exp0] cannot import the shadowed vllm: {exc!r}")
    for line in facts:
        print(line, flush=True)
    if bad and os.environ.get("EXP0_ALLOW_ANYWHERE") != "1":
        work = os.environ.get("EXP0_WORK", "/work/exp0/work")
        raise pytest.UsageError(
            f"[exp0] shadow NOT active: {len(bad)} module(s) loaded outside {work}: "
            f"{bad}"
        )
    if bad:
        print(
            "[exp0] CONTROL RUN: shadow NOT active on purpose, tests run against "
            f"{bad[0]} (EXP0_ALLOW_ANYWHERE=1)",
            flush=True,
        )