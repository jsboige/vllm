#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""exp0 -- re-port of the myia fs-admission filter onto the NEW base, by anchors.

Re-ports the fs-tier write-admission filter (jsboige/vllm#198 Phase 1a, last
carried by ``kv_patches/0004`` on nightly ``3d7020db``) onto the upstream
``vllm/v1/kv_offload/tiering/manager.py`` installed in the test image
``vllm-openai-muse15-test:v1`` (upstream ``44d15cc43``, byte-identical to
``ebf0f0c00`` for this file: sha256 ``8d547b9e8417...``).

The old patch is NOT re-applied: on this base 4 of its 9 hunks are rejected
and hunk #6 would land with a call to the removed ``create_store_job()``.
Instead every edit is located by an anchor that must occur EXACTLY ONCE in
the pristine file, the result is compiled, and static asserts pin the shape.

The unchanged filter code (constants, ``__init__`` state, method bodies) is
read verbatim from ``filter_block_0004.json`` (the ``+`` lines of hunks #4,
#5 and #6 of the old patch). Only the crossing cascade is rewritten:
``create_store_job()`` + ``submit_store()`` becomes the base's shared claim
path ``_claim([key], ..., promote=False)`` + ``submit_store(claim.job)``, and
the per-request cascade opt-out (``skip_cascade_tiers``, new upstream) is
honoured there like the write-through cascade of ``complete_store()`` does.

Usage (stdlib only, safe under ``python -I``):
    python -I port.py            # write work/vllm/v1/kv_offload/tiering/manager.py
    python -I port.py --check    # exit 1 if the written file differs
    python -I port.py --stats    # print +/- line counts against the pristine file
The unified diff is produced separately with GNU diff (see patches/).
"""

import difflib
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
PRISTINE = HERE / "pristine" / "vllm/v1/kv_offload/tiering/manager.py"
TARGET = HERE / "work" / "vllm/v1/kv_offload/tiering/manager.py"
LEGACY = HERE / "filter_block_0004.json"
REL = "vllm/v1/kv_offload/tiering/manager.py"

# Measured in the test image (V, exp0/logs/census.out) and equal to the LF
# normalisation of the ebf0f0c00 blob the port plan was written against.
PRISTINE_SHA256 = "8d547b9e84171c16195dafbc712a6817f91bbbb86849d0a1fa50663bdbb8dc99"


class PortError(Exception):
    pass


def _once(text: str, anchor: str, what: str) -> None:
    n = text.count(anchor)
    if n != 1:
        raise PortError(f"anchor {what} occurs {n} times (expected exactly 1): {anchor!r}")


def _replace_once(text: str, before: str, after: str, what: str) -> str:
    _once(text, before, what)
    return text.replace(before, after)


# ---------------------------------------------------------------------------
# Rewrite of the crossing cascade inside the legacy methods block (R1, R2)
# ---------------------------------------------------------------------------

_R1_BEFORE = '''\
        Same create_store_job() + submit_store() pair as the write-through
        cascade in complete_store(), under the same manager lock. A crossing
        reached from the tier-poll thread (ParentManager fan-out, P2P tiers
        only -- none in our deployment) is covered by the SecondaryTierManager
        contract: any tier can be reached from that thread.
'''
_R1_AFTER = '''\
        Same _claim() + submit_store() pair as the write-through cascades in
        complete_store() and _cascade_existing_chunks_to_request_level_tiers(),
        under the same manager lock: the claim pins the resident chunk in the
        primary tier and registers the job, then the tier starts the transfer.
        A claim that pinned nothing (job is None) submits nothing and leaves
        the key unadmitted, to be re-evaluated from its counter by the next
        store. A tier the request opted out of (skip_cascade_tiers) is
        skipped, as the write-through cascade does. A crossing reached from
        the tier-poll thread (ParentManager fan-out, P2P tiers only -- none in
        our deployment) is covered by the SecondaryTierManager contract: any
        tier can be reached from that thread.
'''

_R2_BEFORE = '''\
        submitted = False
        for tier_idx, tier in enumerate(self.secondary_tiers):
            if tier_idx == exclude_tier_idx:
                continue
            if tier.medium is not Medium.STORAGE:
                continue
            if not self._should_store_to_tier(tier, 1):
                continue
            job_metadata = self.create_store_job([key], req_context, tier_idx)
            tier.submit_store(job_metadata)
            submitted = True
'''
_R2_AFTER = '''\
        state = self._req_state.get(req_context.req_id)
        skip_tiers = state.skip_cascade_tiers if state is not None else None
        submitted = False
        for tier_idx, tier in enumerate(self.secondary_tiers):
            if tier_idx == exclude_tier_idx:
                continue
            if tier.medium is not Medium.STORAGE:
                continue
            if skip_tiers is not None and tier_idx in skip_tiers:
                continue
            if not self._should_store_to_tier(tier, 1):
                continue
            claim = self._claim([key], req_context, tier_idx, promote=False)
            assert not claim.pending_keys and not claim.missing_keys
            if claim.job is not None:
                tier.submit_store(claim.job)
                submitted = True
'''


def _legacy_blocks() -> dict:
    raw = LEGACY.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if "\r" in doc["methods"] + doc["init"] + doc["module"]:
        raise PortError("legacy blocks contain CR bytes")
    return doc


def _methods(doc: dict) -> str:
    """Legacy filter methods with the crossing cascade rewritten for the base."""
    methods = doc["methods"]
    methods = _replace_once(methods, _R1_BEFORE, _R1_AFTER, "R1 (cascade docstring)")
    methods = _replace_once(methods, _R2_BEFORE, _R2_AFTER, "R2 (cascade body)")
    if "create_store_job" in methods:
        raise PortError("create_store_job still referenced in the filter methods")
    return methods


def build() -> str:
    pristine = PRISTINE.read_bytes()
    if hashlib.sha256(pristine).hexdigest() != PRISTINE_SHA256:
        raise PortError(
            f"{PRISTINE} is not the base this port was written against "
            f"(expected sha256 {PRISTINE_SHA256[:12]}...)"
        )
    text = pristine.decode("utf-8")
    doc = _legacy_blocks()

    module_block = doc["module"].rstrip("\n") + "\n"
    init_block = doc["init"].rstrip("\n") + "\n"
    methods_block = _methods(doc)

    # A1 -- class docstring: principle 1 gets the overlay exception.
    # The line after the anchor starts with an em dash (non-ASCII): the
    # anchor stops right before it so the source stays pure ASCII.
    text = _replace_once(
        text,
        "   that accept stores for the request\n"
        "2. Primary tier is the gateway",
        "   that accept stores for the request\n"
        "   [myia fs-admit overlay, issue #198] ...except chunks refused by\n"
        "   the frequency admission filter for STORAGE (fs/SSD) tiers: a\n"
        "   chunk is cascaded there only once it has been found in the\n"
        "   primary tier at least MYIA_FS_ADMIT_MIN_HITS times (default 2,\n"
        "   0 = upstream write-through). A refused cascade only costs a\n"
        "   recompute later, never wrong output.\n"
        "2. Primary tier is the gateway",
        "A1 (docstring)",
    )
    # A2 -- import block: os is not imported upstream.
    text = _replace_once(
        text,
        "import functools\nimport threading\nimport time\n",
        "import functools\nimport os\nimport threading\nimport time\n",
        "A2 (import os)",
    )
    # A3 -- base import block: Medium is not imported upstream.
    text = _replace_once(
        text,
        "    LookupResult,\n    OffloadingEvent,\n",
        "    LookupResult,\n    Medium,\n    OffloadingEvent,\n",
        "A3 (import Medium)",
    )
    # A4 -- module constants: env names, default 2, tracker bound, readers.
    text = _replace_once(
        text,
        "_TIER_POLL_JOIN_TIMEOUT_S = 5.0\n",
        "_TIER_POLL_JOIN_TIMEOUT_S = 5.0\n\n" + module_block + "\n",
        "A4 (module constants)",
    )
    # A5 -- __init__: filter state, before the tier-poll thread can start.
    text = _replace_once(
        text,
        "        self.secondary_tiers = secondary_tiers or []\n"
        "\n"
        "        self._job_id_counter: int = 0\n",
        "        self.secondary_tiers = secondary_tiers or []\n"
        "\n" + init_block + "\n"
        "        self._job_id_counter: int = 0\n",
        "A5 (__init__ state)",
    )
    # A6 -- the filter methods, inserted before lookup().
    text = _replace_once(
        text,
        "                detector.stats,\n"
        "            )\n"
        "\n"
        "    @override\n"
        "    def lookup(\n",
        "                detector.stats,\n"
        "            )\n"
        "\n" + methods_block +
        "    @override\n"
        "    def lookup(\n",
        "A6 (filter methods)",
    )
    # A7 -- lookup(): count the primary-tier (RAM) HIT.
    text = _replace_once(
        text,
        "        if primary_hit is LookupResult.HIT:\n"
        "            if self.primary_tier.is_evictable(key):\n"
        "                assert state is not None\n"
        "                state.on_evictable_primary_hit(key)\n"
        "            return LookupResult.HIT\n",
        "        if primary_hit is LookupResult.HIT:\n"
        "            if self.primary_tier.is_evictable(key):\n"
        "                assert state is not None\n"
        "                state.on_evictable_primary_hit(key)\n"
        "            self._record_fs_admit_hit(key, req_context, exclude_tier_idx)\n"
        "            return LookupResult.HIT\n",
        "A7 (primary-HIT hook)",
    )
    # A8 -- cascade site 1: request-level tiers, chunks already in the primary.
    text = _replace_once(
        text,
        "            if not self._should_store_to_tier(tier, len(ready_keys)):\n"
        "                continue\n"
        "            claim = self._claim(ready_keys, req_context, tier_idx, promote=False)\n",
        "            if not self._should_store_to_tier(tier, len(ready_keys)):\n"
        "                continue\n"
        "            # [myia fs-admit overlay, issue #198] STORAGE tiers receive\n"
        "            # only the admitted subset; other media keep upstream\n"
        "            # write-through.\n"
        "            tier_keys = self._fs_admit_store_keys(tier, ready_keys, req_context)\n"
        "            if not tier_keys:\n"
        "                continue\n"
        "            claim = self._claim(tier_keys, req_context, tier_idx, promote=False)\n",
        "A8 (cascade site 1)",
    )
    # A9 -- cascade site 2: the write-through cascade of complete_store().
    text = _replace_once(
        text,
        "                if not self._should_store_to_tier(tier, len(keys)):\n"
        "                    continue\n"
        "                claim = self._claim(keys, req_context, tier_idx, promote=False)\n",
        "                if not self._should_store_to_tier(tier, len(keys)):\n"
        "                    continue\n"
        "                # [myia fs-admit overlay, issue #198] STORAGE tiers\n"
        "                # receive only the admitted subset; other media keep\n"
        "                # upstream write-through.\n"
        "                tier_keys = self._fs_admit_store_keys(tier, keys, req_context)\n"
        "                if not tier_keys:\n"
        "                    continue\n"
        "                claim = self._claim(tier_keys, req_context, tier_idx, promote=False)\n",
        "A9 (cascade site 2)",
    )

    compile(text, REL, "exec")
    _static_asserts(text)
    return text


def _static_asserts(patched: str) -> None:
    """Shape of the patched file: filter present, dead API absent, base intact."""
    for needle in (
        "def _record_fs_admit_hit(",
        "def _cascade_key_to_storage_tiers(",
        "def _filter_fs_admitted(",
        "def _check_fs_admit_overflow(",
        "def _gdn_latest_allows(",
        "def _fs_admit_store_keys(",
        "self._record_fs_admit_hit(key, req_context, exclude_tier_idx)",
        "self._fs_admit_store_keys(tier, ready_keys, req_context)",
        "self._fs_admit_store_keys(tier, keys, req_context)",
        "self._claim([key], req_context, tier_idx, promote=False)",
    ):
        _once(patched, needle, "static assert")
    # upstream markers of the base the port relies on (may occur several
    # times upstream: presence only)
    for needle in (
        "def _claim(",
        "def commit_hits(",
        "def _cascade_existing_chunks_to_request_level_tiers(",
        "def _should_store_to_tier(",
        "skip_cascade_tiers",
    ):
        if needle not in patched:
            raise PortError(f"static assert: base marker missing: {needle!r}")
    if "create_store_job" in patched:
        raise PortError("create_store_job must be absent from the patched file")
    if "\r" in patched:
        raise PortError("CR byte in the patched file")


def _stats(pristine: str, patched: str) -> tuple[int, int]:
    plus = minus = 0
    for line in difflib.unified_diff(
        pristine.splitlines(), patched.splitlines(), lineterm="", n=0
    ):
        if line.startswith("+") and not line.startswith("+++"):
            plus += 1
        elif line.startswith("-") and not line.startswith("---"):
            minus += 1
    return plus, minus


def main() -> int:
    check = "--check" in sys.argv[1:]
    stats = "--stats" in sys.argv[1:]
    try:
        patched = build()
    except PortError as exc:
        print(f"PORT FAILED: {exc}")
        return 2
    sha = hashlib.sha256(patched.encode("utf-8")).hexdigest()
    if stats:
        plus, minus = _stats(PRISTINE.read_text(encoding="utf-8"), patched)
        print(f"{REL}: +{plus} / -{minus} lines, patched sha256[:12]={sha[:12]}")
    current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else None
    if current == patched:
        print(f"OK {TARGET.relative_to(HERE)} sha256[:12]={sha[:12]}")
        return 0
    if check:
        print(f"STALE {TARGET.relative_to(HERE)}: differs from port.py")
        return 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(patched)
    print(f"wrote {TARGET.relative_to(HERE)} sha256[:12]={sha[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
