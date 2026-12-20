#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""exp0 sanity 2/2 -- tiering spec objects, CPU only, throwaway container.

Minimal real construction of the objects the test suites mock around, plus a
functional pass through the REAL TieringOffloadingManager, the REAL
TouchOnHitFsTier (file thread pool), the REAL SharedOffloadRegion (1 MiB in
the container's private /dev/shm) and the production tier JSON taken from the
profile copy (root_dir redirected to a temp dir inside the container):

  1. TieringOffloadingSpec(OffloadingConfig).get_manager() builds; the
     secondary tier is TouchOnHitFsTier from lru_fs_tier; the admission
     filter boots at its default 2 and logs its boot line;
  2. first store of two chunks: refused for the STORAGE tier, no block file;
  3. two primary-tier HITs on k1: crossing cascade writes k1's block file;
  4. partial skip (R1/R2): a claim over [k1 (on disk), k3 (new)] submits a
     job rebuilt via TieringTransferJob(...) (no dataclasses.replace
     TypeError), writes only k3, releases every pin and leaves _jobs empty.

Exit 0 iff every check passed. No GPU, no --gpus, no production container.
"""

import json
import logging
import os
import pathlib
import re
import shutil
import sys
import tempfile

WORK = os.path.realpath(os.environ.get("EXP0_WORK", "/work/exp0/work"))
PROFILE = os.environ.get(
    "EXP0_PROFILE",
    "/work/exp0/tests/deploy/profiles/medium-swift15-27b-fstier.yml",
)


def _sha12(path):
    import hashlib

    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


class _Capture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(record.getMessage())


def main() -> int:
    import vllm
    import vllm.v1.kv_offload.tiering.manager as tm
    from vllm.v1.kv_offload.base import (
        LookupResult,
        ReqContext,
        ScheduleEndContext,
        StoreTrigger,
        make_offload_key,
    )
    from vllm.v1.kv_offload.config import (
        OffloadingCacheConfig,
        OffloadingConfig,
        OffloadingGroupConfig,
        OffloadingModelConfig,
        OffloadingParallelConfig,
    )
    from vllm.v1.kv_offload.tiering.manager import TieringOffloadingManager
    from vllm.v1.kv_offload.tiering.spec import TieringOffloadingSpec
    from vllm.v1.kv_offload.tiering.manager import TieringTransferJob  # noqa: F401
    import lru_fs_tier

    mgr_path = os.path.realpath(tm.__file__)
    print(f"vllm {vllm.__version__} from {vllm.__file__}")
    print(f"manager <- {mgr_path} sha256[:12]={_sha12(mgr_path)}")
    print(f"lru_fs_tier <- {os.path.realpath(lru_fs_tier.__file__)} sha256[:12]={_sha12(lru_fs_tier.__file__)}")
    assert mgr_path.startswith(WORK + os.sep), "shadow not active"

    # Production tier JSON from the profile copy (deploy suite's source).
    text = pathlib.Path(PROFILE).read_text(encoding="utf-8")
    m = re.search(r"--kv-transfer-config\s+'(\{.*?\})'", text)
    assert m, "no --kv-transfer-config in the profile copy"
    extra = json.loads(m.group(1))["kv_connector_extra_config"]
    (tier_config,) = extra["secondary_tiers"]
    assert extra["spec_name"] == "TieringOffloadingSpec"
    tmp_root = tempfile.mkdtemp(prefix="exp0_fs_tier_")
    tier_config = dict(tier_config, root_dir=tmp_root)
    print(f"tier_config={tier_config}")

    cfg = OffloadingConfig(
        groups=(
            OffloadingGroupConfig(
                tokens_per_block=16,
                layer_names=("model.layers.0.self_attn",),
                group_id=0,
                sliding_window_size_in_chunks=None,
            ),
        ),
        worker_kv_bytes_per_block=4096,
        enable_kv_cache_events=False,
        extra_config={
            "spec_name": "TieringOffloadingSpec",
            "cpu_bytes_to_use": 1 << 20,
            "eviction_policy": "lru",
            "secondary_tiers": [tier_config],
        },
        engine_id="exp0-sanity",
        model=OffloadingModelConfig(name="exp0-sanity-tiny", dtype="bfloat16", max_model_len=1024),
        cache=OffloadingCacheConfig(tokens_per_hash=16, blocks_per_chunk=1),
        parallel=OffloadingParallelConfig(
            rank=0, world_size=1, local_world_size=1, tp_size=1, pp_size=1,
            pcp_size=1, dcp_size=1, data_parallel_index=0, data_parallel_size=1,
            data_parallel_rank_local=0, is_parallelism_agnostic=True,
        ),
    )
    cap = _Capture()
    log = tm.logger  # the module's own logger (vllm.logger.init_logger)
    old_level = log.level
    log.setLevel(logging.INFO)  # capture INFO even if vllm left it at WARNING
    log.addHandler(cap)
    print(f"logger name={log.name} level={old_level}->INFO propagate={log.propagate}")

    spec = TieringOffloadingSpec(cfg)
    print(f"spec num_chunks={spec.num_chunks} kv_bytes_per_chunk={spec.kv_bytes_per_chunk} cpu_page_size={spec.cpu_page_size_per_worker}")
    assert spec.num_chunks == 256 and spec.kv_bytes_per_chunk == 4096

    manager = spec.get_manager()
    assert isinstance(manager, TieringOffloadingManager), type(manager)
    (tier,) = manager.secondary_tiers
    print(f"tier class={type(tier).__module__}.{type(tier).__qualname__} tier_type={tier.tier_type} medium={tier.medium}")
    assert type(tier).__name__ == "TouchOnHitFsTier" and type(tier).__module__ == "lru_fs_tier"
    assert manager._fs_admit_min_hits == 2, manager._fs_admit_min_hits
    boot = [line for line in cap.lines if line.startswith("fs admission:")]
    print("boot log:", boot)
    assert any("require >= 2 primary-tier lookup hit(s)" in l for l in boot), cap.lines

    def end_step():
        manager.on_schedule_end(
            ScheduleEndContext(new_req_ids=[], preempted_req_ids=(), live_plan_req_ids=())
        )
        list(manager.take_events())

    def bin_names():
        return sorted(p.name for p in pathlib.Path(tmp_root).rglob("*.bin"))

    ctx = ReqContext(req_id="exp0-sanity")
    manager.on_new_request(ctx)
    k1 = make_offload_key(b"exp0-k1", 0)
    k2 = make_offload_key(b"exp0-k2", 0)
    k3 = make_offload_key(b"exp0-k3", 0)

    # (2) first store: refused for the STORAGE tier -> nothing on disk.
    out = manager.prepare_store([k1, k2], ctx, trigger=StoreTrigger.ON_COMPUTE)
    assert out is not None and list(out.keys_to_store) == [k1, k2], out
    manager.complete_store(out.keys_to_store, ctx, trigger=StoreTrigger.ON_COMPUTE, success=True)
    tier.drain_jobs()
    end_step()
    assert manager._jobs == {}, manager._jobs
    assert bin_names() == [], bin_names()
    assert manager._fs_admit_hits == {} and manager._fs_admitted_keys == set()
    assert tier._skipped_keys == 0 and tier._written_keys == 0
    print("OK  first store refused for fs tier: 0 block files, 0 fs jobs")

    # (3) two primary-tier hits on k1 -> crossing cascade writes k1.
    assert manager.lookup(k1, ctx) is LookupResult.HIT  # count 1
    tier.drain_jobs()
    end_step()
    assert bin_names() == [] and manager._jobs == {}
    assert manager._fs_admit_hits.get(k1) == 1, manager._fs_admit_hits
    assert manager.lookup(k1, ctx) is LookupResult.HIT  # count 2 -> crossing
    assert k1 in manager._fs_admitted_keys
    path1 = pathlib.Path(tier.file_mapper.get_file_name(k1))
    tier.drain_jobs()
    end_step()  # gate flag still set by lookup(): skipped, resets
    end_step()  # processes the finished store job -> complete_read unpins
    assert path1.is_file() and path1.stat().st_size == 4096, (path1, path1.exists())
    assert manager._jobs == {}, manager._jobs
    assert manager.primary_tier.is_evictable(k1) is True
    assert manager.primary_tier.is_evictable(k2) is True
    print(f"OK  crossing cascade wrote {path1.name} ({path1.stat().st_size} B), pins released")

    # (4) partial skip through _claim + tier.submit_store (crossing path).
    out3 = manager.prepare_store([k3], ctx, trigger=StoreTrigger.ON_COMPUTE)
    assert out3 is not None and list(out3.keys_to_store) == [k3], out3
    manager.complete_store(out3.keys_to_store, ctx, trigger=StoreTrigger.ON_COMPUTE, success=True)
    tier.drain_jobs()
    end_step()
    assert bin_names() == [path1.name], bin_names()
    assert manager._jobs == {}
    assert manager.primary_tier.is_evictable(k3) is True
    skipped_before, written_before = tier._skipped_keys, tier._written_keys

    claim = manager._claim([k1, k3], ctx, 0, promote=False)
    assert claim.job is not None and not claim.pending_keys and not claim.missing_keys, claim
    assert len(claim.job.keys) == 2 and len(claim.job.chunk_ids) == 2
    assert manager.primary_tier.is_evictable(k1) is False
    assert manager.primary_tier.is_evictable(k3) is False
    tier.submit_store(claim.job)  # partial: k1 on disk -> rebuilt job for k3 only
    tier.drain_jobs()
    end_step()  # processes the finished job; completes read on BOTH claimed keys
    path3 = pathlib.Path(tier.file_mapper.get_file_name(k3))
    assert path3.is_file() and path3.stat().st_size == 4096, (path3, path3.exists())
    assert sorted(bin_names()) == sorted([path1.name, path3.name]), bin_names()
    # The crossing cascade of step 3 already counted one written key; the
    # partial store adds exactly one skipped (k1 on disk) and one written.
    assert tier._skipped_keys == skipped_before + 1, tier._skipped_keys
    assert tier._written_keys == written_before + 1, tier._written_keys
    assert manager._jobs == {}, manager._jobs
    assert manager.primary_tier.is_evictable(k1) is True
    assert manager.primary_tier.is_evictable(k3) is True
    print(f"OK  partial store rebuilt job: wrote {path3.name}, skipped 1 on-disk key, pins released")

    manager.shutdown()
    log.removeHandler(cap)
    log.setLevel(old_level)
    shutil.rmtree(tmp_root, ignore_errors=True)
    print("SANITY SPEC OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())