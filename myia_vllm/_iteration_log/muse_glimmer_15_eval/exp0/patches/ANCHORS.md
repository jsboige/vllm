# 0001-admission-filter-newbase.patch — anchors

Target: `vllm/v1/kv_offload/tiering/manager.py` of the test image
`vllm-openai-muse15-test:v1` (upstream `44d15cc43`, vLLM `0.35.0rc1.dev928`).
Pristine sha256[:12] `8d547b9e8417` (= LF normalisation of the `ebf0f0c00` blob
the port plan was written against); patched sha256[:12] `b589a848bdf6`.
Patch produced with `diff -u --label a/... --label b/...` (GNU diff, unified,
3 lines of context): +286 / -2 lines, 9 hunks, 353 lines, sha256[:12] `331d7b235f7c`.
Applied with GNU patch 2.7.6 in `--dry-run` then for real on a scratch copy:
exit 0, no offset/fuzz line, result byte-identical to the patched target
(`exp0/logs/patch_apply_scratch.out`).

Every edit is placed by an anchor string that occurs EXACTLY ONCE in the
pristine file (`exp0/port.py`, checked by `_once`); the script compiles the
result and runs static asserts. The unchanged filter code (module constants,
`__init__` state, method bodies) is read VERBATIM from the `+` lines of hunks
#4, #5, #6 of `kv_patches/0004-nightly-3d7020db-fsadmit__...manager.py.patch`
(`exp0/filter_block_0004.json`); only the crossing cascade was rewritten for
the new base (see R1/R2 in hunk 6).

| # | Patch line | Hunk header | Anchor (pristine, unique) | What the hunk does |
|---|-----------|-------------|---------------------------|--------------------|
| 1 | 3 | `@@ -9,6 +9,12 @@` | `   that accept stores for the request` + `2. Primary tier is the gateway` (anchor stops before the em dash, non-ASCII) | A1 — class docstring, Key Design Principle 1: 6-line note that STORAGE (fs/SSD) cascades are frequency-gated by the overlay (`MYIA_FS_ADMIT_MIN_HITS`, default 2, 0 = write-through); a refused cascade costs a recompute, never wrong output. |
| 2 | 16 | `@@ -20,6 +26,7 @@` | `import functools` / `import threading` / `import time` | A2 — `import os` (used by the two env readers; not imported upstream). |
| 3 | 24 | `@@ -37,6 +44,7 @@` | `    LookupResult,` / `    OffloadingEvent,` (inside the `kv_offload.base` import) | A3 — `Medium` import (`tier.medium is not Medium.STORAGE` checks). |
| 4 | 32 | `@@ -90,6 +98,63 @@` | `_TIER_POLL_JOIN_TIMEOUT_S = 5.0` | A4 — module block: `_FS_ADMIT_ENV_MIN_HITS = "MYIA_FS_ADMIT_MIN_HITS"`, `_FS_ADMIT_ENV_GDN_LATEST`, `_FS_ADMIT_TRACKER_MAX = 250_000`, `_read_fs_admit_min_hits()` (unset/empty -> 2; negative -> 0; 0 disables), `_read_fs_admit_gdn_latest()` (stub switch, default off). |
| 5 | 96 | `@@ -453,6 +518,39 @@` | `self.secondary_tiers = secondary_tiers or []` / `self._job_id_counter: int = 0` | A5 — `__init__` state: `_fs_admit_min_hits`, `_fs_admit_hits: dict[OffloadKey, int]`, `_fs_admitted_keys: set[OffloadKey]`, `_fs_admit_gdn_latest`; boot log line `fs admission: cascades to STORAGE tiers require >= %d primary-tier lookup hit(s) (%s=0 restores write-through)` when enabled; warning when the GDN switch is set. |
| 6 | 136 | `@@ -896,6 +994,179 @@` | `detector.stats,` / `)` / `@override` / `def lookup(` (end of `_update_backpressure`) | A6 — filter methods inserted before `lookup()`: `_record_fs_admit_hit` (counts a primary-tier HIT per key; on reaching the threshold calls the crossing cascade), `_cascade_key_to_storage_tiers` (R1/R2 rewrite, below), `_filter_fs_admitted` (subset admitted to a STORAGE tier), `_check_fs_admit_overflow` (clears both trackers above 250 000 entries), `_gdn_latest_allows` (Phase-1b stub, returns True), `_fs_admit_store_keys` (no-op for `min_hits <= 0` or non-STORAGE media). |
| 7 | 316 | `@@ -949,6 +1220,7 @@` | primary-HIT branch of `lookup()`: `state.on_evictable_primary_hit(key)` / `return LookupResult.HIT` | A7 — one call `self._record_fs_admit_hit(key, req_context, exclude_tier_idx)` before `return LookupResult.HIT`: only a hit in the primary (RAM/host) tier is counted; secondary-tier hits are not. |
| 8 | 324 | `@@ -1445,7 +1717,13 @@` | `if not self._should_store_to_tier(tier, len(ready_keys)):` / `claim = self._claim(ready_keys, req_context, tier_idx, promote=False)` (`_cascade_existing_chunks_to_request_level_tiers`) | A8 — cascade site 1: `ready_keys` are reduced to `tier_keys = self._fs_admit_store_keys(tier, ready_keys, req_context)`; if empty, `continue` (no claim, no store); `_claim` receives `tier_keys`. Non-STORAGE media keep upstream write-through. |
| 9 | 339 | `@@ -1514,7 +1792,13 @@` | `if not self._should_store_to_tier(tier, len(keys)):` / `claim = self._claim(keys, req_context, tier_idx, promote=False)` (`complete_store`, 16-space indent) | A9 — cascade site 2 (write-through cascade of `complete_store`): same gate on `keys`; `_claim` receives `tier_keys`. |

## R1 / R2 — rewrite of the crossing cascade (inside hunk 6)

Old patch 0004 built the crossing job with `create_store_job([key], req_context, tier_idx)` +
`tier.submit_store(job)`. `create_store_job()` no longer exists on the new base;
the shared path is `_claim(keys, req_context, tier_idx, *, promote=False)` which
pins resident chunks with `primary_tier.prepare_read`, registers a
`TieringTransferJob(is_promotion=False, ...)` and returns
`ClaimResult(job, pending_keys, missing_keys, rejected_keys)`.

- R1 (docstring): the paragraph "Same create_store_job() + submit_store() pair ..."
  is rewritten to describe the `_claim()` + `submit_store()` pair, the
  `job is None` (nothing pinned -> nothing submitted, key stays unadmitted) and
  `skip_cascade_tiers` cases.
- R2 (body): after the `_should_store_to_tier(tier, 1)` check,

  ```python
  claim = self._claim([key], req_context, tier_idx, promote=False)
  assert not claim.pending_keys and not claim.missing_keys
  if claim.job is not None:
      tier.submit_store(claim.job)
      submitted = True
  ```

  plus, before the loop, `state = self._req_state.get(req_context.req_id)` /
  `skip_tiers = state.skip_cascade_tiers if state is not None else None` and
  `if skip_tiers is not None and tier_idx in skip_tiers: continue`, matching
  the upstream write-through cascade of `complete_store()` (hunk 9 context).
  `submitted` stays True only when a job was really submitted, so
  `_fs_admitted_keys.add(key)` only happens after an actual submission.

`promote=False`: the key was just found HIT in the primary tier, so `_locate`
returns HIT without touching secondary tiers; `assert not pending_keys and not
missing_keys` mirrors the two upstream cascade sites. Static asserts
(`port.py:_static_asserts`): `create_store_job` absent, CR absent, filter
methods and call sites present exactly once, base markers (`_claim`,
`commit_hits`, `_cascade_existing_chunks_to_request_level_tiers`,
`_should_store_to_tier`, `skip_cascade_tiers`) present.