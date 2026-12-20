# SPDX-License-Identifier: Apache-2.0
"""On this base, upstream itself carries the tiering-race guarantee that the
fork's ``tierpin`` overlay used to add (PR #176, upstream #63551).

Re-scaffold of ``overlay_nightly_3d7020db_fsadmit/tests/
test_step_commit_protection.py`` to the base of ``vllm-openai-muse15-test:v1``
(upstream ``44d15cc43``, vLLM ``0.35.0rc1.dev928``). The production scenario
and the contract pinned by the 3 original tests are unchanged; the new base
moves WHERE things happen inside a step, so the setup and the stepping
changed (each change is marked ``[exp0]``):

* the manager is built with a lock and the tier with a ``ParentContext``;
* promotions are LAZY: ``lookup()`` only queues a promotion
  (``HIT_PENDING``); the eviction happens at ``on_schedule_end()`` when the
  queued promotion is flushed and its ``TieringTransferJob`` materializes
  (``primary_tier.prepare_write`` evicts). The old base evicted inside the
  second ``lookup()``. The tests therefore end the step (``_end_step``) after
  the two lookups, inside the same ``with manager.lock`` step region;
* a request's promotion budget now excludes the evictable chunks that the
  SAME request hit in the same step (``RequestState.on_initiate_promotion``):
  ``lookup()`` returns MISS instead of ``HIT_PENDING`` when the promotion
  would evict the request's own hits. Test 2 therefore stages the promotion
  under a SECOND request (``ctx_b``), which keeps its original intent
  (all-or-nothing ``commit_hits`` on a set of 5 hit chunks); a 4th test,
  marked ``[exp0 addition]``, pins the new same-request refusal.

Production crash (v0.32.0/v0.34.0, TieringOffloadingSpec with an fs tier):
within one scheduler step, lookup(A) reports HIT in the RAM tier, a later
lookup(B) promotes B from the fs tier, and the promotion's allocation evicts
A (unpinned, and a lookup does not refresh recency). The load that followed
raised ``AssertionError: Chunk ... not found in cache`` from prepare_load()
(five engine crashes on 2026-10-24).

Upstream since rewrote the package around a different contract, stated in the
connector (offloading/scheduler.py, "Manager exclusion"): schedule() holds
the manager's lock for the whole step, because get_num_new_matched_tokens
establishes lookup() HITs that update_state_after_alloc later pins with
prepare_load(); and before any load the scheduler calls commit_hits(), which
re-checks every key and refuses the whole set if one was evicted
(refuse-and-recompute instead of a crash).

These tests pin that contract at the manager level:

* the eviction still happens inside the step (a lookup does not pin);
* commit_hits() turns it into a refusal, where v0.34.0 crashed;
* the manager ALONE is still unsafe -- the guarantee lives in the
  connector's protocol (step region + commit_hits), which is why the
  third test asserts the very error production used to hit.
"""

import threading
from unittest.mock import MagicMock

import pytest
import torch

from vllm.v1.kv_offload.base import (
    LookupResult,
    ReqContext,
    ScheduleEndContext,
    StoreTrigger,
    make_offload_key,
)
from vllm.v1.kv_offload.tiering.base import ParentContext
from vllm.v1.kv_offload.tiering.example.manager import ExampleSecondaryTierManager
from vllm.v1.kv_offload.tiering.manager import (
    CPUPrimaryTierOffloadingManager,
    TieringOffloadingManager,
)

_CTX = ReqContext(req_id="test")
_NUM_PRIMARY = 5


def _keys(ids):
    return [make_offload_key(str(i).encode(), 0) for i in ids]


def _end_step(manager):
    # [exp0] ScheduleEndContext gained live_plan_req_ids (third field).
    manager.on_schedule_end(
        ScheduleEndContext(new_req_ids=[], preempted_req_ids=(), live_plan_req_ids=())
    )
    list(manager.take_events())


@pytest.fixture
def setup():
    region = MagicMock()
    view = memoryview(torch.zeros((_NUM_PRIMARY, 16), dtype=torch.int8).numpy())
    region.create_kv_memoryview.return_value = view
    primary = CPUPrimaryTierOffloadingManager(
        num_chunks=_NUM_PRIMARY, mmap_region=region
    )
    # [exp0] lock + ParentContext replace the old primary_kv_view= kwarg.
    lock = threading.Lock()
    tier = ExampleSecondaryTierManager(
        offloading_spec=MagicMock(),
        parent_ctx=ParentContext(lock=lock, kv_view=view),
        tier_type="example",
    )
    manager = TieringOffloadingManager(
        lock=lock, primary_tier=primary, secondary_tiers=[tier]
    )
    manager.on_new_request(_CTX)

    # Fill the primary tier, then let the cascades finish so every primary
    # chunk is idle (ref_cnt 0) and evictable.
    resident = _keys(range(_NUM_PRIMARY))
    out = manager.prepare_store(resident, _CTX, trigger=StoreTrigger.ON_COMPUTE)
    assert out is not None and list(out.keys_to_store) == resident
    manager.complete_store(
        out.keys_to_store, _CTX, trigger=StoreTrigger.ON_COMPUTE, success=True
    )
    _end_step(manager)
    _end_step(manager)
    assert primary._num_evictable_cache_chunks == _NUM_PRIMARY

    # A chunk that only lives in the secondary tier.
    secondary_only = _keys([100])[0]
    tier.chunks[secondary_only] = True
    return manager, resident, secondary_only


def test_commit_hits_refuses_a_hit_evicted_by_a_same_step_promotion(setup):
    """The 2026-10-24 scenario, through the connector's protocol."""
    manager, resident, secondary_only = setup
    oldest = resident[0]  # first LRU eviction candidate

    with manager.lock:  # the connector's step region
        # Same step: a lookup counts `oldest` as HIT, then a later lookup
        # hits the secondary tier and queues a promotion that needs one
        # primary slot.
        assert manager.lookup(oldest, _CTX) is LookupResult.HIT
        assert manager.lookup(secondary_only, _CTX) is LookupResult.HIT_PENDING

        # [exp0] On the new base the promotion is queued by lookup(): nothing
        # is pinned and nothing is evicted yet.
        assert manager.primary_tier.lookup(oldest, _CTX) is LookupResult.HIT

        # [exp0] End of step: on_schedule_end() flushes the queued promotion;
        # its lazy materialization allocates the slot and evicts `oldest`.
        _end_step(manager)

        # The promotion evicted it: nothing is pinned at lookup time...
        assert manager.primary_tier.lookup(oldest, _CTX) is LookupResult.MISS
        # ...and the scheduler's commit refuses the set instead of loading
        # it (v0.34.0 loaded it and crashed).
        assert manager.commit_hits([oldest], _CTX) is None


def test_commit_hits_refuses_the_whole_set_when_one_key_was_evicted(setup):
    """Difference against the tierpin overlay, recorded on purpose.

    tierpin protected the HITs, so the promotion could not allocate and the
    request kept its RAM-resident prefix (only the promoted tail was
    recomputed). Here every resident chunk was hit in this step, the
    promotion still evicts one of them, and commit_hits() is all-or-nothing:
    the request is recomputed from scratch for this step.

    [exp0] Re-staged on the new base: a request's promotion budget now
    excludes the evictable chunks THAT request hit in the same step
    (RequestState.on_initiate_promotion), so the same request would get MISS.
    The promotion is therefore issued under a second request ``ctx_b``: the
    eviction, the all-or-nothing refusal and the intent are unchanged.
    """
    manager, resident, secondary_only = setup
    ctx_b = ReqContext(req_id="other")
    manager.on_new_request(ctx_b)

    with manager.lock:
        for key in resident:
            assert manager.lookup(key, _CTX) is LookupResult.HIT
        assert manager.lookup(secondary_only, ctx_b) is LookupResult.HIT_PENDING
        _end_step(manager)  # flush: materialization evicts one resident chunk

        evicted = [
            k
            for k in resident
            if manager.primary_tier.lookup(k, _CTX) is LookupResult.MISS
        ]
        assert len(evicted) == 1
        assert manager.commit_hits(resident, _CTX) is None


def test_manager_alone_does_not_guard_the_load(setup):
    """Where the guarantee lives: the connector, not the manager.

    Calling prepare_load() on a key that was evicted after its lookup raises
    the production assertion. The connector never does: it commits first.
    If this test starts failing, upstream moved the guard into the manager
    and the contract note above is out of date.
    """
    manager, resident, secondary_only = setup
    oldest = resident[0]

    with manager.lock:
        assert manager.lookup(oldest, _CTX) is LookupResult.HIT
        assert manager.lookup(secondary_only, _CTX) is LookupResult.HIT_PENDING
        _end_step(manager)  # [exp0] flush: the queued promotion evicts `oldest`
        with pytest.raises(AssertionError, match="not found in cache"):
            manager.prepare_load([oldest], _CTX)


def test_same_request_hits_shield_a_promotion_of_that_request(setup):
    """[exp0 addition] New-base guard that forced the re-staging of test 2.

    A request whose own promotion would evict chunks it hit earlier in the
    same step is refused at lookup() time (MISS, no promotion queued): the
    hits stay resident and committable. This is new upstream behaviour on
    the test base, not part of the old contract.
    """
    manager, resident, secondary_only = setup

    with manager.lock:
        for key in resident:
            assert manager.lookup(key, _CTX) is LookupResult.HIT
        # Same request: 5 of 5 available slots are its own evictable hits,
        # so a promotion (−1) would leave the budget negative -> refused.
        assert manager.lookup(secondary_only, _CTX) is LookupResult.MISS
        _end_step(manager)
        assert all(
            manager.primary_tier.lookup(k, _CTX) is LookupResult.HIT for k in resident
        )
        committed = manager.commit_hits(resident, _CTX)
        assert committed is not None and set(committed) == set(resident)