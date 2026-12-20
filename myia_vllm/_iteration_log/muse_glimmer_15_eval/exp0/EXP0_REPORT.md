# Experiment 0 — re-port of the myia KV tiers onto the Muse Glimmer test base: four suites green (CPU only)

Lane myia-ai-01:vllm · 2026-12-20 · image `vllm-openai-muse15-test:v1` (Id 05191c828315, upstream `44d15cc43`,
vLLM `0.35.0rc1.dev928+g44d15cc43`) · throwaway container `muse15-exp0` (`--rm`, no `--gpus`, `CUDA_VISIBLE_DEVICES=""`).
Labels: **V** = verified here (log/hash quoted) · **R** = reported (read from source/patch) · **S** = supposed (not measured).
All deliverables are under `D:/vllm/.tmp/muse_eval_20261220/exp0/` (3.2 MB). Nothing outside `exp0/` was written;
`git -C D:/vllm status --porcelain` shows nothing from exp0 (V; its single untracked line, `…/gguf_plugin_recon/scratch_gguf_evidence_20261204.7z`,
is another actor's concurrent archive, not written by exp0); `myia_vllm/kv_tier/lru_fs_tier.py` raw sha256[:12] is still
`dfca3de3656f` (V). No production container was stopped, exec'd or restarted; no `--gpus` was passed.

## Sources of truth located (step 1, read-only)
- `myia_vllm/configs/docker/overlay_nightly_3d7020db_fsadmit/`: `tests/test_fs_admission.py` (10),
  `test_step_commit_protection.py` (3), `test_profile_tier_config.py` (2), `run_tests.sh`, `port.py`, `README.md`, `PATCH.diff`.
- `myia_vllm/kv_tier/lru_fs_tier.py` (260 lines, CRLF in the worktree), `myia_vllm/kv_tier/test_lru_fs_tier.py` (9).
- `myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml`: fs tier JSON l.208, `PYTHONPATH=/middleware:/opt/kv_tier`,
  `MYIA_FS_ADMIT_MIN_HITS=${MYIA_FS_ADMIT_MIN_HITS:-2}`, bind `kv_tier:/opt/kv_tier:ro`, `ipc: host`, shm purge l.169-172.
- Plan/manifest: `KV_TIERS_PORT_PLAN.md`, `kv_patches/MANIFEST.json`, patches 0004 (manager) and 0005 (lru_fs_tier).

## What was done
1. Base identity (V, `logs/census.out`): `vllm/v1/kv_offload` in the image is byte-identical to `ebf0f0c00`; pristine
   `tiering/manager.py` sha256[:12] `8d547b9e8417`. Only the connector `offloading/scheduler.py` differs from `ebf0f0c00`
   (`ff33f955d509`); the tests emulate its call order rather than importing it.
2. Port by unique anchors (`port.py`, `python -I`): every hunk sits on an anchor occurring exactly once in the pristine file;
   unchanged filter code is read verbatim from hunks #4-#6 of patch 0004 (old 0004 is NOT re-applied: 4 of 9 hunks reject,
   hunk 6 called the removed `create_store_job()`). Result +286 / -2 lines, 9 hunks ->
   `patches/0001-admission-filter-newbase.patch` (GNU diff, labels `a/...` `b/...`). GNU patch 2.7.6 `--dry-run` then apply
   on a scratch copy: exit 0, no offset/fuzz, byte-identical to the patched target (V). 0 CR bytes in patch and target (V).
   Only logic rewritten: the crossing cascade (R1 docstring, R2 body, hunk 6): `create_store_job([key], ...)` +
   `tier.submit_store(job)` -> `claim = self._claim([key], req_context, tier_idx, promote=False)`,
   `assert not claim.pending_keys and not claim.missing_keys`, `if claim.job is not None: tier.submit_store(claim.job);
   submitted = True`, plus `skip_cascade_tiers` (new upstream per-request opt-out) honoured as in `complete_store()`.
   Semantics kept: a block is cascaded to a STORAGE tier only after >= `MYIA_FS_ADMIT_MIN_HITS` primary-tier (RAM) lookup
   HITs (crossing -> cascade from lookup(); later stores re-read the counter); non-STORAGE media write-through; fail-closed
   (refused / overflow / `job is None` -> no admission, never wrong output); `0` restores write-through; GDN latest-state
   rule stays a documented no-op stub; tracker bounded at 250 000 entries.
3. `lru_fs_tier.py` new-base fix (`explore/fix_lru_fs_tier.py`, anchors verified once): drop `import dataclasses`; partial
   store path rebuilds the job with `type(job_metadata)(is_promotion=False, job_id=..., req_context=..., keys=[...],
   chunk_ids=chunk_ids[keep])` (`TieringTransferJob` is a plain class; `dataclasses.replace` raises TypeError - measured in
   the negative control, `logs/tier.orig_module.log`). Saved as `lru_fs_tier/lru_fs_tier.py` + `.orig.py` + `.diff`.
4. Four suites re-scaffolded under `tests/<suite>/` (no test deleted; intent kept; scaffolding changes marked `[exp0]`):
   admission 10, contract 3 (+1 `[exp0 addition]`), deploy 2, tier 9. New-base changes absorbed:
   `TieringOffloadingManager(lock=..., primary_tier=..., secondary_tiers=...)`; `ParentContext(lock, kv_view)` instead of
   `primary_kv_view=`; `ScheduleEndContext` 3 fields (`live_plan_req_ids`); promotions are lazy (`lookup()` queues
   `HIT_PENDING`, eviction happens when `on_schedule_end()` flushes the materializing `TieringTransferJob`); a fake tier's
   `submit_load()` calls `materialize()`; `prepare_store()` is partial (`keys_to_retry`), so the admission helper calls
   `complete_store(out.keys_to_store)` as the connector does (R: `store_triggers/on_compute.py` l.287-299); the tier suite
   builds `TieringTransferJob`, 4-field `FinishedJob`, `_job_errors`.
5. Runs: `logs/<suite>.log` hold the `[exp0]` identity lines (shadow active: manager `b589a848bdf6`, lru_fs_tier
   `9838f15d03fa`), pytest output and `=== pytest exit=N`. `run_tests.sh` sets `CUDA_VISIBLE_DEVICES=""`,
   `PYTHONDONTWRITEBYTECODE=1`, the PYTHONPATH shadow; `-p exp0_where` aborts unless `vllm.v1.kv_offload.*` loads from
   `/work/exp0/work`.
6. Sanity on untouched paths (`logs/import_check.log`, `logs/sanity_spec.log`, both exit 0 - V): 9 shadow modules + 2
   unedited shadow copies import with expected hashes; `vllm.v1.request` and the connector `scheduler.py` still resolve to
   site-packages; installed originals untouched (`8d547b9e8417`). Real `TieringOffloadingSpec(OffloadingConfig).get_manager()`
   (1 group, 16 tok/block, 4096 B/block, 1 MiB region = 256 chunks, private /dev/shm, world_size=1): builds `TouchOnHitFsTier`
   from `lru_fs_tier`, `_fs_admit_min_hits == 2`, boot log `fs admission: cascades to STORAGE tiers require >= 2 primary-tier
   lookup hit(s) (MYIA_FS_ADMIT_MIN_HITS=0 restores write-through)` (V). Functional pass with the real manager + real fs
   thread pool + production tier JSON (root_dir to /tmp): first store refused (0 block files); 2 hits on k1 -> crossing
   writes k1's block file (4096 B), pins released; `_claim([k1, k3])` + `submit_store` partial path -> rebuilt job, k3
   written, k1 skipped, every pin released, `_jobs == {}` (V).

## Suite results — pytest summary lines quoted verbatim from the logs
| suite | log | summary line (verbatim) | exit |
|---|---|---|---|
| admission | `logs/admission.log` | `10 passed in 0.30s` | 0 |
| contract | `logs/contract.log` | `4 passed in 0.29s` | 0 |
| deploy | `logs/deploy.log` | `2 passed in 0.13s` | 0 |
| tier | `logs/tier.log` | `9 passed in 0.18s` | 0 |

Controls (same image, CPU only): pristine (unpatched) manager `EXP0_WORK=/work/exp0/control`: admission `10 failed in 0.56s`
(overlay attributes absent; write-through cascade), contract `4 passed in 0.11s` (`logs/admission.pristine.log`,
`logs/contract.pristine.log`); unfixed `lru_fs_tier.py` (`1258558a4d4c`): tier `1 failed, 8 passed in 1.95s`,
`TypeError: replace() should be called on dataclass instances` (`logs/tier.orig_module.log`); ambient
`MYIA_FS_ADMIT_MIN_HITS=0`: admission `10 passed in 0.34s` (`logs/admission.minhits0.log`; each test sets the variable).

## Files produced (sha256[:12])
| file | sha256[:12] | notes |
|---|---|---|
| `patches/0001-admission-filter-newbase.patch` | `331d7b235f7c` | +286/-2, 9 hunks, 353 lines |
| `patches/ANCHORS.md` | `eb30de07aced` | 9 hunks: anchor, action, R1/R2 |
| `port.py` | `c08f518d8d20` | anchor applier; `--check` `--stats`; `-I` safe |
| `work/vllm/v1/kv_offload/tiering/manager.py` | `b589a848bdf6` | patched copy; pristine `8d547b9e8417` |
| `work/vllm/__init__.py`, `work/vllm/v1/__init__.py` | `5e7f7f85e7b4`, `e8f867c1f75d` | PYTHONPATH shims (not part of the patch) |
| `lru_fs_tier/lru_fs_tier.py` | `9838f15d03fa` | fixed; `lru_fs_tier.orig.py` `1258558a4d4c` (LF) |
| `lru_fs_tier/lru_fs_tier.py.diff` | `5e310fddd992` | unified diff vs original |
| `tests/admission/test_fs_admission.py` | `36cf5d7bea6e` | 10 tests |
| `tests/contract/test_step_commit_protection.py` | `89c2b7297639` | 3 original + 1 `[exp0 addition]` |
| `tests/deploy/test_profile_tier_config.py` | `bbfdf50cf222` | 2 tests |
| `tests/deploy/profiles/medium-swift15-27b-fstier.yml` | `a7912dc0469c` | LF copy of the rollback profile (env refs only) |
| `tests/tier/test_lru_fs_tier.py` | `815523144304` | 9 tests |
| `tests/exp0_where.py` | `ae2569060b3b` | pytest plugin: identity lines + shadow check |
| `run_tests.sh` | `7bfad687459d` | 4 suites or a subset; logs; exit code |
| `sanity/import_check.py`, `sanity/sanity_spec.py` | `1d0b066f1697`, `0f39ee5f0766` | logs `a4a761a5dcc8`, `1ba91cc6e924` |
| `logs/{admission,contract,deploy,tier}.log` | `0d11a10fd61d`, `7ffa8be5433e`, `92426a027fe0`, `41d2be8b4a1b` | final run |
| `logs/run_tests.out` | `b3d49c1c6bf4` | runner stdout, docker exit=0 |
| `logs/{admission.minhits0,admission.pristine,contract.pristine,tier.orig_module}.log` | `cbf84293193b`, `c57e8bbb82e3`, `7cc6de1edef8`, `81382df522a1` | controls |

## Not exercised here — still model-dependent (S until measured)
- Muse Glimmer sliding-window KV spec: `--kv-cache-dtype-skip-layers sliding_window` layers and
  `OffloadingGroupConfig.sliding_window_size_in_chunks`; how SW layers chunk/offload and cascade to STORAGE is model-side
  upstream behaviour; the sanity config used one synthetic full-attention group (16 tok/block, 4096 B/block).
- TP=2 / multi-worker / canonical layout (`create_worker`, `is_parallelism_agnostic`): everything here was world_size=1,
  rank 0, scheduler side only; `SharedOffloadRegion` created without pinning (`VLLM_WSL2_ENABLE_PIN_MEMORY` untested).
- Real GPU<->CPU copies (`batch_load_block`/`batch_store_block` on CUDA memory), O_DIRECT on the real `/kv-tier-fs` mount
  (container /tmp used the buffered fallback - warning path ran, V), KV events, backpressure.
- The connector protocol itself (`offloading/scheduler.py`, hash differs from `ebf0f0c00`): only emulated call order.

## Risks
- S: the crossing cascade's `assert not claim.pending_keys and not claim.missing_keys` relies on the manager lock held across
  `lookup()` (upstream "Manager exclusion"); an upstream change releasing the lock around lookup could trip it.
- S: a fs store job that never reports keeps its primary chunk pinned from the crossing until completion (as upstream cascades).
- V (R: profile l.169-172, memory): with `--ipc host`, `/dev/shm/vllm_offload_*` is the host namespace the prod profile and
  watchdog purge at each prod restart. A tiered Muse test on GPU 2 should NOT use `--ipc host`: use a private `--shm-size`
  sized for `--kv-offloading-size` (TP=1 opens no shm file per the serve_muse.sh comment).
- V (R: docstrings): `MYIA_FS_ADMIT_MIN_HITS`, `MYIA_FS_SKIP_REWRITE`, `MYIA_FS_TOUCH` are read once at process start -> recreate.
- The port is not baked in any image yet: `vllm-openai-muse15-test:v1` is unchanged (V: installed sha `8d547b9e8417`).

## Next experiment recommended (after the GPU 2 slot / announcement rules)
1. First boot, GPU 2, TP=1, text, no KV tier (unmodified launcher, dry by default):
   `MUSE_DRY=0 bash D:/vllm/.tmp/muse_eval_20261220/serve_muse.sh`
   (carries `--gpus '"device=2"'`, `-e CUDA_DEVICE_ORDER=PCI_BUS_ID -e CUDA_VISIBLE_DEVICES=2`, `--tensor-parallel-size 1`,
   `127.0.0.1:5012`, `--limit-mm-per-prompt '{"image":0,"video":0}'`).
2. Tiered variant: derived image `v2` from `v1` (`patch -p1 -d /usr/local/lib/python3.14/dist-packages < 0001-...patch`;
   copy fixed `lru_fs_tier.py` to `/opt/kv_tier/`), same args plus `--kv-offloading-size 24 --kv-offloading-backend native`,
   `--kv-transfer-config '<profile l.208 JSON>'`, `-v <host dir>:/kv-tier-fs`, `-e PYTHONPATH=/opt/kv_tier`,
   `-e MYIA_FS_ADMIT_MIN_HITS=2`, `-e VLLM_WSL2_ENABLE_PIN_MEMORY=0`, private `--shm-size 32g` (drop `--ipc host`).
   Check first: boot log line `fs admission: ... >= 2 ...`, `/metrics` prefix counters, `ls /kv-tier-fs` empty after a
   first request, then two identical requests -> block files appear.

## Deviations from the brief (with reason)
1. "off by default" vs in-house semantics: the overlay default is `MYIA_FS_ADMIT_MIN_HITS=2` (filter ON; `0` = write-through).
   "Semantics unchanged" was kept -> default 2; default 0 would be a one-value change in `_read_fs_admit_min_hits`.
2. Contract suite = 4 tests, not 3: test 2 re-staged under a second request because the new base's promotion budget excludes
   the requesting step's own evictable hits (`RequestState.on_initiate_promotion`); the new refusal is pinned by the added
   4th test `[exp0 addition]`. Plan criterion 3/3 -> 4/4.
3. Admission `_store` helper passes `out.keys_to_store` (not the full offer) to `complete_store`, because `prepare_store()`
   is partial on the new base and the connector does the same. Restock test: one offered key suffices to evict `key` (LRU).
4. The patched copy is exercised through a PYTHONPATH shadow under `exp0/work` (image and repo untouched, as required);
   the patch file is the deliverable for the future image build.
5. Deploy suite reads a LF copy of the profile under `exp0/tests/deploy/profiles/` (paths `/profiles`, `/opt/kv_tier`
   replaced by env-overridable exp0 paths; the container mounts only `muse_eval_20261220` at `/work`).
6. Anchor A1 stops before the em dash of the upstream docstring (keeps `port.py` ASCII-clean).
7. Extra control runs (`EXP0_WORK=/work/exp0/control`, `EXP0_ALLOW_ANYWHERE=1`, `EXP0_LOG_SUFFIX`) added to `run_tests.sh`
   and `exp0_where.py`; default behaviour unchanged.
8. Sanity script used a 1 MiB region and a `/tmp` root inside the throwaway container; nothing persisted outside `exp0/`.