# KV-cache offload tiers — inventory and port plan to upstream vLLM `ebf0f0c00` (Muse Glimmer 1.5 30B)

**Date** 2026-12-20 (UTC) · **Scope** the in-house GPU → RAM → filesystem KV-cache offload stack as deployed by the armed rollback
profile `myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml`, and how it lands on upstream vLLM
`ebf0f0c00ceaf` (v0.35.0rc0-909, 2026-12-13) for Muse Glimmer 1.5 30B.

**Companion artefacts** `kv_patches/` (5 `.patch` + `MANIFEST.json`) and the evidence trees
`upstream_probe/files/{5a571ad7f,ebf0f0c00,3d7020db2}/` (extracted with `git archive`, read-only).

**Labels** — **VÉRIFIÉ**: measured in this session, the command or file:line is given · **RAPPORTÉ**: taken from the repo's profile,
docs or memory fiches, not re-measured · **SUPPOSÉ**: inferred, to check at first run.

**Commits**

| Role | Commit | Note |
|---|---|---|
| Prod image (Qwen4) | `5a571ad7f7cb` | `vllm/vllm-openai:nightly-5a571ad7`, v0.35.0rc1.dev892, **stock** (VÉRIFIÉ: 38 254 entries hashed, no in-house file) |
| Target base | `ebf0f0c00ceaf` | 17 commits after prod (66 files, +3531/−485) |
| Base of the last fs-admit port | `3d7020db2ea8` | 798 commits before the target (50 files differ under `vllm/v1/kv_offload`, +3791/−1272) |
| Base of the rollback overlay | `62d4bc3c7e33` (v0.34.0) | `vllm/vllm-openai:latest` = `20fdb089454a` at census time |

---

## 0. Summary

1. **VÉRIFIÉ** — The in-house tier code is small and exactly located: two patched upstream files
   (`vllm/v1/kv_offload/tiering/manager.py` in every overlay; `cpu/manager.py` only in the v0.34.0 ones), one out-of-tree
   module (`myia_vllm/kv_tier/lru_fs_tier.py`), one compose profile, one host pruner. The RAM tier, the tiering orchestrator,
   the filesystem tier and the on-disk layout are **upstream code**. Image census by sha256: exactly 1 file differs between a
   nightly overlay and its base (37 387 entries), 2 for v0.34.0 (35 176 entries).
2. **VÉRIFIÉ** — At both `5a571ad7` and `ebf0f0c00`, upstream provides the RAM tier (`--kv-offloading-size`,
   `--kv-offloading-backend native`), a filesystem secondary tier (`TieringOffloadingSpec` + `type: fs`) and officially supports
   out-of-tree secondary tiers (`module_path`). Tierpin is superseded upstream (vLLM #71363 and #71362 are ancestors of both).
3. **VÉRIFIÉ** — Upstream has **no equivalent of the fs admission filter**. `store_threshold` is refused by
   `TieringOffloadingSpec` (`tiering/spec.py:441-443`) and gates GPU→RAM stores, not the RAM→files cascade;
   `max_offload_tokens` is client-driven. The filter is the one piece that must be re-ported.
4. **VÉRIFIÉ** — Drift of the existing filter patch on the target: **5/9 hunks apply textually** (1 clean, 4 with offsets 1–176),
   **4/9 are rejected** (the `import os`; the primary-HIT hook in `lookup()`; both cascade sites, because `create_store_job()`
   no longer exists). Forced on, it compiles and raises `AttributeError` at the first threshold crossing. A re-port by
   anchors is feasible: 9 anchors, each unique in the target file.
5. **VÉRIFIÉ on code** — The out-of-tree module's partial-skip path (`dataclasses.replace` on the cascade job,
   `lru_fs_tier.py:232`) raises `TypeError` on the target: the job is no longer a dataclass. One constructor call to change;
   mandatory before any store batch mixing blocks already on disk and new ones.
6. **VÉRIFIÉ** — The configuration surface carrying the tier flags is byte-identical between prod and target (12 files compared
   with `cmp`: `engine/arg_utils.py`, `config/{vllm,cache,kv_transfer,offload}.py`, `envs.py`, the tiering
   base / fs / mapper / spec / factory modules). The whole `vllm/v1/kv_offload/tiering/` tree is identical. The CPU primary
   tier did change in the 17 commits (§2.2).
7. **VÉRIFIÉ (model config) / SUPPOSÉ (runtime)** — Muse Glimmer 1.5 30B is a hybrid: 39 `sliding_attention` +
   13 `full_attention` layers, window 2048, 2 KV heads, head_dim 128. The connector has explicit sliding-window handling and
   its certifier accepts 2 KV heads at TP=2. The KV cache spec the Muse port yields for `sliding_attention` layers is unknown
   until first boot.
8. **VÉRIFIÉ** — The pruner is currently capped at zero (`myia_vllm/logs/fstier_state.json`: `cap_bytes: 0`, C: below its
   12 % reserve): whatever the fs tier receives is deleted after 30 minutes. Porting the tiers and giving them disk are two
   separate tasks.
9. **Recommendation** — keep upstream for both tiers, re-port the filter as a single-file anchor-based patch, fix one line in
   the out-of-tree module, drop tierpin. The smallest first experiment needs no GPU and touches nothing in production (§5.3).

---

## 1. Inventory (what exists today)

### 1.1 What is in-house (measured)

| In-house artefact | Fingerprint (sha256, 12 first) | Deployed in |
|---|---|---|
| `vllm/v1/kv_offload/tiering/manager.py` + fs-admit, 9 hunks, +274/−2 (the overlay README's "+251" counts non-blank lines); base `bc05ea0e…` → `7e70f076…` | patch `a9326a6d…` (`0004`) | `vllm-openai-nightly-3d7020db-fsadmit:v1` (second rollback line) |
| `vllm/v1/kv_offload/tiering/manager.py` + tierpin + fs-admit, 14 hunks, +265/−2; base `893a3dee…` → `ea197bf3…` | patch `ffbebc93…` (`0003`) | `vllm-openai-v0340-fsadmit:v1` = **armed rollback** |
| `vllm/v1/kv_offload/cpu/manager.py` + tierpin, 2 hunks, +3/−0; base `00967809…` → `93110d5f…` | patch `c6a69a46…` (`0001`) | same image (and `…-tierpin:v1`, patch `0002`) |
| `myia_vllm/kv_tier/lru_fs_tier.py`, out-of-tree, 260 lines, loaded through the official `module_path` | `1258558a…` (LF git blob; the bind-mounted working-tree copy is CRLF, same content) | every image, by bind mount |

VÉRIFIÉ — method: `docker create` + `docker cp` of each overlay image and of its base, in-container sha256 census of every
`.py` under site-packages and `/vllm-workspace`, `docker history` (only `COPY`, `py_compile`, `LABEL` layers), and equality
of the repo build contexts with the image bytes (86/86, 77/77, 61/61 files). The prod image `5a571ad7` contains none of it.

Everything else in the chain is upstream code, host configuration, or a host script:

### 1.2 Inventory table

| # | Component | What it does | Where it lives | How it is activated | Proof that it works |
|---|---|---|---|---|---|
| K1 | **RAM (CPU) primary tier** | copies finished GPU KV blocks to host memory; serves them back on a prefix hit | upstream `vllm/v1/kv_offload/cpu/*`; a shared-memory region under `/dev/shm` (`ipc: host`) | profile `:206` `--kv-offloading-size ${KV_OFFLOAD_GB_FSTIER:-24}`, `:207` `--kv-offloading-backend ${KV_OFFLOAD_BACKEND_SWIFT15:-native}`, `:224` `ipc: host`; `.env` defines `KV_OFFLOAD_GB_FSTIER` (value not read; 32 GiB is RAPPORTÉ by the profile comment `:400` and CLAUDE.md) | `vllm:prompt_tokens_cached_by_source{source="host"}`; `vllm:kv_offload_store_bytes`; `/dev/shm/vllm_offload_*` present; `vllm:kv_offload_config_info{cpu_kv_cache_size_tokens,cpu_num_chunks,…}` |
| K2 | **Unpinned GPU↔RAM transfers** | pageable host memory (no `cudaHostRegister`), the only mode that works under WSL2 for the offload region | upstream; env var | profile `:249` `VLLM_WSL2_ENABLE_PIN_MEMORY=0` (upstream default is also 0: `vllm/envs.py:350`) | boot log `Using 'pin_memory=False' as WSL is detected` (VÉRIFIÉ in a throwaway container of the prod image) |
| K3 | **Tiering orchestrator + filesystem secondary tier** | cascades RAM chunks to a filesystem tier; promotes files → RAM → GPU on a miss | upstream `vllm/v1/kv_offload/tiering/*`; configured by a JSON argument | profile `:208` `--kv-transfer-config '{"kv_connector":"OffloadingConnector","kv_role":"kv_both","kv_load_failure_policy":"recompute","kv_connector_extra_config":{"spec_name":"TieringOffloadingSpec","secondary_tiers":[{…}]}}'`; prefix flags `:209-212` (`--enable-prefix-caching --enable-prompt-tokens-details --prefix-caching-hash-algo sha256 --prefix-match-unit 16`) | `vllm:prompt_tokens_cached_by_source{source="disk"}`; `vllm:kv_offload_tiering_read_bytes` / `…write_bytes` / `…chunk_hits` with `tier="1:<tier_type>"` (`tiering/metrics.py:67-68`: index + 1) |
| K4 | **Out-of-tree tier `TouchOnHitFsTier`** | (a) on a lookup HIT, sets the block file's mtime to "now" → the pruner becomes LRU-by-use instead of FIFO-by-write; (b) does not rewrite blocks already on disk | `myia_vllm/kv_tier/lru_fs_tier.py`, bind-mounted read-only at `/opt/kv_tier` (profile `:267`), on `PYTHONPATH` (`:242`) | profile `:208`: `secondary_tiers[0] = {"type":"TouchOnHitFsTier","module_path":"lru_fs_tier","root_dir":"/kv-tier-fs","n_read_threads":16,"n_write_threads":16}`; switches `MYIA_FS_TOUCH`, `MYIA_FS_SKIP_REWRITE` read at import (defaults on) | `get_stats()` (`touch_ok/miss/err`, `store_written_keys/skipped_keys`); file mtimes move on replay; `…write_bytes` lower than without (b) |
| K5 | **fs admission filter (fsadmit)** — in-house | a chunk is cascaded to STORAGE tiers only after N primary-tier (RAM) lookup hits, N = `MYIA_FS_ADMIT_MIN_HITS` (default 2; 0 = upstream write-through); counts on every RAM hit and writes from the RAM copy at the threshold ("crossing cascade"); bounded tracker (250 000 entries, cleared with a warning) | **patch of `vllm/v1/kv_offload/tiering/manager.py`** baked in `vllm-openai-v0340-fsadmit:v1` and `vllm-openai-nightly-3d7020db-fsadmit:v1`; sources `myia_vllm/configs/docker/overlay_{v0340,nightly_3d7020db}_fsadmit/` | image choice (profile `:143` `image: ${VLLM_IMAGE_SWIFT15:-vllm-openai-v0340-fsadmit:v1}`) + env (profile `:248`); `.env` does not set `MYIA_FS_ADMIT_MIN_HITS` (VÉRIFIÉ: 0 line) → 2 | boot log `fs admission: cascades to STORAGE tiers require >= 2 …` (emitted by the patched `__init__`); `…kv_offload_tiering_write_bytes` flat under the threshold, rising at crossing, while `source="disk"` keeps serving; suite `admission` (10 tests) |
| K6 | **tierpin** — in-house, v0.34.0 images only | keeps the hits a scheduler step reported pinned so a same-step fs→RAM promotion cannot evict them (`extra_protected`) | patches `0001`/`0002` (`cpu/manager.py`, `tiering/manager.py`) | same image choice | suite `contract` (3 tests, pins upstream's own guarantee); absence of `Chunk … not found in cache` crashes |
| K7 | **`/dev/shm` orphan purge** | removes `/dev/shm/vllm_offload_*`, `psm_*`, `sem.mp-*` left by a dead instance before `vllm serve` | profile entrypoint `:169-172`; the watchdog repeats it before a restart (`:407`) | always (entrypoint) | log `[shm-orphan purge] done: …` + `df -h /dev/shm`; without it the engine crash-loops on "Insufficient space in /dev/shm" |
| K8 | **Filesystem location** | where the blocks live: ext4 of the WSL Ubuntu distribution | `${KV_FS_TIER_PATH}` bind → `/kv-tier-fs` (profile `:257-261`, `create_host_path: false`); `.env` defines `KV_FS_TIER_PATH` | bind mount | `ls <root>/<model>_<digest>_r<rank>/`; state file `files_total` |
| K9 | **External pruner** | caps the tier: `cap = min(250 GiB, guest free − 40 GiB, C: free − 12 % of C:)`; deletes files older than 30 min, oldest mtime first; dry-run unless `--apply` | `myia_vllm/scripts/monitoring/fstier_pruner.py` (args `:165-175`); units `myia_vllm/scripts/monitoring/systemd/fstier-prune.{service,timer}` installed in WSL Ubuntu | timer `:6` `OnCalendar=*-*-* *:20,50:00`, `:7` `Persistent=true`; service `:10` `flock … --max-gib 250 --reserve-pct 12 --min-age-min 30 --guard-mounts /mnt/c --apply` | `myia_vllm/logs/fstier_state.json` (`ts_utc`, `cap_bytes`, `deleted_files`…); surveillance treats an age > 35 min as a dead organ |
| K10 | **Container limits** | `mem_limit 48g`, `memswap_limit 48g`, `pids_limit 512` around the 32 GiB region | profile `:149-151` | compose | `docker inspect` → `HostConfig` |
| K11 | **Tests** | pin the contract and the filter | `overlay_*/tests/` (`run_tests.sh`, `test_fs_admission.py`, `test_step_commit_protection.py`, `test_profile_tier_config.py`), `myia_vllm/kv_tier/test_lru_fs_tier.py` | `run_tests.sh` with `admission`, `contract`, `deploy`, `tier` or `upstream`, in a throwaway CPU-only container | recorded 2026-12-03: admission 10 PASS, contract 3 PASS, deploy 2 PASS, tier 9 PASS |
| K12 | **Surveillance** | pruner liveness, canonical prefix ratio, instrument traps | `.claude/commands/vllm-surveillance.md` (`:74-80` pruner, `:86` async delay is not a disk latency, `:344` canonical formula) | surveillance cycle | dashboard `[DONE]` posts |

### 1.3 Path of one chunk (how the pieces chain)

VÉRIFIÉ on the target's code unless marked; the filter's behaviour is RAPPORTÉ from its tests and README.

1. Prefill of a 16-token chunk ends → `OffloadingConnector` stores it GPU → RAM (`vllm:kv_offload_store_bytes`).
2. The RAM store completes → `TieringOffloadingManager.complete_store` (`tiering/manager.py:1469-1526`). Upstream cascades to
   every secondary tier; with the filter, a STORAGE tier receives only chunks having ≥ 2 RAM lookup hits. A fresh chunk has 0 → **not written**.
3. A later request reuses the chunk while it is still in RAM: `lookup()` returns a primary HIT (`:948-952`); the filter counts
   the hit and, at the threshold, writes the chunk to the fs tier from the RAM copy.
4. The chunk leaves RAM (capacity pressure). A later request: RAM miss → fs lookup (asynchronous, `RETRY` until probed:
   `tiering/fs/manager.py:200-209`) → promotion file → RAM → GPU, counted in `prompt_tokens_cached_by_source{source="disk"}`.
5. Engine restart: RAM tier lost, fs tier survives on disk (pruner permitting) → step 4 from the first request.
6. Every fs HIT bumps the file's mtime (K4) → the pruner deletes the least recently *used* files first (K9).

Counters are exposed with a `_total` suffix (`prompt_tokens_cached_by_source_total`); when in doubt grep without it.

### 1.4 Numbers on record (RAPPORTÉ)

- RAM tier 32 GiB total across TP ranks (profile comment `:400`, CLAUDE.md); the profile's default is 24 (`:206`).
- Without the filter, measured on v0.34.0: 560.4 GB written vs 25.3 GB read (4.5 %); with it, 5.0 GB/h at cruise
  (overlay README). Earlier still: fs write:read 15.5 : 1 (fiche `project_kv_tier_replay_ratio`).
- 51 % of the fs write volume was rewrites of blocks already on disk before K4(b) (v0.32).
- Sizing rule: RAM tier ≥ 1.5 × the GPU KV capacity in tokens (fiche `project_kv_offload_tiers`).
- Restart survival proven 20/10 (PR #131). No eviction or cap in code → the external pruner is mandatory.
- `pin=1` is broken under WSL2 for the offload region (profile `:249`, verdict of 05/10).
- **Instrument rule**: the only metric that decides is `prompt_tokens_cached_by_source` (fiche); a fast replay proves nothing
  (GPU prefix cache answers first).

---

## 2. Upstream status per component

### 2.1 Summary

The whole `vllm/v1/kv_offload/tiering/` tree and the whole configuration surface (`vllm/config/*`, `engine/arg_utils.py`,
`envs.py`, `vllm/v1/metrics/*`) are **identical** at `5a571ad7` and `ebf0f0c00` (VÉRIFIÉ: `git diff --stat 5a571ad7 ebf0f0c00`
over `vllm/v1/kv_offload`, `vllm/distributed/kv_transfer`, `vllm/config`, the engine args, the envs and the metrics lists
21 files, none of them tiering or config). Line numbers below are for `ebf0f0c00`; they hold for `5a571ad7` except where said.
What the 17 commits do change: the **CPU primary tier**, the connector's scheduler / config / worker (12 / 21 / 88 lines; the
tiering contract markers are present at both commits), the KV cache planning and the model runner (§2.2, K1).

| Component | At `5a571ad7` (prod) | At `ebf0f0c00` (target) | Evidence |
|---|---|---|---|
| K1 RAM tier | upstream — same flags | same; **internals changed** (15 hunks in `cpu/manager.py`, +818/−141 over 21 files) | `arg_utils.py:1488,1491`; `config/cache.py:414,420`; `config/vllm.py:1310-1344`; §2.2 |
| K2 unpinned transfers | upstream, env default 0 | same (file identical) | `envs.py:350,2432-2433`; `platforms/cuda.py:361-364`; `cpu/worker.py:784-798` |
| K3 tiering + fs tier | upstream | same (tree identical) | `tiering/spec.py`; `tiering/fs/manager.py:62-228`; doc `kv_offloading_usage.md:85-109`, `:373-386` |
| K4 out-of-tree tier | supported (`module_path`) | same — but the job class changed since the last port base | doc `:623-646`; `kv_offload/factory.py:35-48`; `tiering/spec.py:588`; `tiering/base.py:85` |
| K5 fs admission filter | **absent** | **absent** | `tiering/spec.py:441-443`; `cpu/manager.py:87-88,122-125,428-449`; doc `:180` |
| touch-on-hit / skip-rewrite | no upstream hook | same (`touch()` exists, no caller in the offload path) | grep `touch(` → 0 caller |
| fs tier cap / eviction | none in code | none (`FileSystemTierManager.__init__` has no size parameter, `tiering/fs/manager.py:86-98`) | same |
| K6 tierpin | superseded | superseded | `offloading/scheduler.py:345-399` ("Manager exclusion"); `tiering/manager.py:996-1059` (`commit_hits` refuses and recomputes); PRs `025fef082a` (#71363), `a1344da594` (#71362) in the ancestry |
| K7–K10 host side | base-independent | base-independent | profile, units |
| `--swap-space` | gone | gone (0 match in the three trees) | — |
| `--cpu-offload-gb` | weight offload, unrelated | same | `config/offload.py:23` |

### 2.2 Evidence per component

**K1 — RAM tier.** Flags unchanged: `--kv-offloading-size` (`vllm/engine/arg_utils.py:1488`) and `--kv-offloading-backend`
(`:1491`; `Literal["native","lmcache"]`, `config/cache.py:181`). `VllmConfig._post_init_kv_transfer_config`
(`config/vllm.py:1310-1344`) is the piece to know when porting:
- `kv_offloading_size is None` → **return**: nothing is injected, not even into an explicit `--kv-transfer-config` (`:1316-1318`).
  A profile that passes the JSON **must also pass `--kv-offloading-size`**, or the CPU tier gets no `cpu_bytes_to_use`.
- With backend `native`: `kv_connector` is forced to `OffloadingConnector`, `kv_role` to `kv_both`, and
  `kv_connector_extra_config.update({"cpu_bytes_to_use": size << 30})` (`:1326-1334`) — the JSON's `spec_name` and
  `secondary_tiers` are preserved. The size is the **total across TP ranks** (`config/cache.py:414-418`).
- `VLLM_USE_SIMPLE_KV_OFFLOAD=1` swaps the connector for `SimpleCPUOffloadConnector` (`config/vllm.py:1327`, `envs.py:373`): leave unset.
- Internals changed between prod and target: #71301 (store copies off the host critical path), #73777 (drain's partial store
  sized by the chunks it may evict), #73369 / #73835 (CPU-tier KV hint outcomes), #73351 (release a prior pending commit when a
  lookup returns zero hits). The tiering manager, which is the CPU tier's only client in our chain, is byte-identical → the
  interface it uses is unchanged (VÉRIFIÉ by construction); behaviour under load is not measured here.

**K3 — filesystem secondary tier.** Upstream at both commits: `TieringOffloadingSpec` with `secondary_tiers: [{"type": "fs", …}]`
(doc `:85-109`, `:373-386`); `FileSystemTierManager` declares `medium = Medium.STORAGE` (`tiering/fs/manager.py:84`), lookup
is asynchronous through `FsAsyncLookupManager` (`:200-209`), stores go through `_pool.enqueue_store` (`:211-228`). On-disk
layout `<base>_r<rank>/<hhh>/<hh>_g<group_idx>/<hash_hex>.bin` (`file_mapper.py:118-139`); `parallel_agnostic` collapses the
rank to 0 only for canonical / replicated layouts (`:44-49`). No size cap, no eviction, no admission.

**K4 — out-of-tree tier.** Officially supported ("Out-of-Tree Secondary Tiers", doc `:623-646`). Drift that matters:
`TransferJob` is now abstract (`tiering/base.py:85`) and the cascade job is `TieringTransferJob` (`tiering/manager.py:150-233`,
plain class) → §3.b.4. `touch()` still has no caller upstream → the lookup-HIT hook stays the right place.

**K5 — admission filter.** Nearest upstream concepts and why none is equivalent:
- `store_threshold` (default 1, `cpu/manager.py:87-88`): a chunk is stored **GPU → CPU** only after N scheduler-side hits
  (`:428-449`); it belongs to `CPUOffloadingSpec` and **`TieringOffloadingSpec` rejects any value ≥ 2**
  (`tiering/spec.py:441-443`; doc `:180`). Different stage (protects the RAM tier, not the disk) and unavailable under tiering.
- `max_load_tokens` / `max_offload_tokens` (doc `:26-48`, `:656-677`): per-request, driven by the client's extra body.
- `SecondaryTierRequestContext(receives_stores=False)` (`tiering/base.py:46-50`, consumed `tiering/manager.py:1511-1514`,
  `:1598-1609`): per request, not per chunk; upstream's own tests use it for a tier that opts out.

**K6 — tierpin.** Upstream now holds the manager lock for the whole `schedule()` step ("Manager exclusion",
`offloading/scheduler.py:345`, `:367-399`) and `commit_hits` refuses a hit set whose chunks were evicted, forcing a recompute
(`tiering/manager.py:996-1059`, log at `offloading/scheduler.py:1082`). RAPPORTÉ (fiche `project-tierpin-upstream-71363`):
`CPUOffloadingManager.commit_hits` itself still pins nothing — which is exactly what the `contract` suite guards; keep that suite.

**Features present on the target and worth knowing (all VÉRIFIÉ in the tree):** `FSOffloadingSpec` (GPU → files through
GDS/cuFile, doc `:145-163`; no RAM tier); per-tier `access_mode: read|write|readwrite` (doc `:352-358`,
`tiering/base.py:313-320`); `async_init` (doc `:113-143`); `canonical_layout` (doc `:193-230`); `kv_offload_cpu_cache_resident_perc`
(doc `:232-244`) which replaces the old in-flight gauge trap; `/dev/shm` `MADV_DONTDUMP` (doc `:760-766`).

---

## 3. Port plan onto `ebf0f0c00` (ranked)

### 3.a Replaceable by upstream flags — yes for both tiers, no for the filter

| Need | Upstream replacement at `ebf0f0c00` | Equivalence and limits |
|---|---|---|
| RAM tier | `--kv-offloading-size <GiB>` + `--kv-offloading-backend native` (unchanged) | Identical. Keep the size flag next to `--kv-transfer-config` (§2.2 K1). Size = total over TP ranks. `None` disables everything; 0 does not disable (fiche). |
| Filesystem tier | `--kv-transfer-config '{"kv_connector":"OffloadingConnector","kv_role":"kv_both","kv_load_failure_policy":"recompute","kv_connector_extra_config":{"spec_name":"TieringOffloadingSpec","secondary_tiers":[{"type":"fs","root_dir":"/kv-tier-fs","n_read_threads":16,"n_write_threads":16}]}}'` | Same mechanism and layout family as ours. Without K4/K5: mtime = write time (the pruner degrades to FIFO-by-write and deletes long-lived conversation prefixes first), every cascade rewrites existing blocks, no admission. |
| Out-of-tree tier (K4) | `{"type":"TouchOnHitFsTier","module_path":"lru_fs_tier",…}` — unchanged | Official extension point; needs the §3.b.4 fix and refreshed tests. |
| GPU → files directly | `FSOffloadingSpec`, `fs_backend: gds` (doc `:145-163`) | **Not a replacement**: GDS only, no RAM tier, no filter; on WSL2 ext4 SUPPOSÉ unavailable. A later experiment, not the port. |
| Fewer fs writes (K5) | none | `store_threshold` is refused under tiering (`tiering/spec.py:441-443`). → §3.b. |
| Disk cap (K9) | none in code | Keep the pruner. |
| Step protection (K6) | upstream "Manager exclusion" + `commit_hits` | Drop tierpin; keep the `contract` suite as the guard. |

Optional upstream additions to evaluate after the port, not required for parity: `access_mode` on the fs tier, `async_init: true`
(faster boot; lookups miss and nothing is stored until the RAM tier is ready), `kv_offload_config_info` /
`kv_offload_cpu_cache_resident_perc` for occupancy in surveillance.

**Direct answers.** Upstream CPU offloading *does* cover a filesystem tier (RAM → files cascade, files → RAM → GPU promotion)
at both commits. It does *not* cover an admission filter on that cascade, nor mtime-by-use, nor a disk cap.

### 3.b Must be re-applied as patches

#### 3.b.1 Drift measured (GNU patch 2.7.6, `patch --dry-run -p1 -N`, VÉRIFIÉ)

| Patch (in `kv_patches/`) | vs `3d7020db` (control) | vs `5a571ad7` (prod) | vs `ebf0f0c00` (target) |
|---|---|---|---|
| `0001` tierpin — `cpu/manager.py`, 2 hunks | 1 rejected, 1 offset 95 | 2/2 rejected | 2/2 rejected |
| `0002` tierpin — `tiering/manager.py`, 7 hunks | 2 rejected, 5 offsets 18–107 | 4 rejected, 2 offsets 159, 1 fuzz 2 / offset 534 | same |
| `0003` tierpin + fs-admit — `tiering/manager.py`, 14 hunks | 4 rejected, 1 clean, 7 offsets, 2 fuzz | 7 rejected, 5 offsets 1–153, 2 fuzz | same |
| **`0004` fs-admit — `tiering/manager.py`, 9 hunks** | **9/9 clean** | 1 clean, 4 offsets 1 / 2 / 130 / 176, **4 rejected** | **same** (file identical at both commits) |

`0001`–`0003` are records of a superseded fix: **do not port**. The 3 hunks of `0002` that still apply land on textually
similar but different code (the poll loop) and would compile and be wrong.

`0004` on the target, hunk by hunk:

| Hunk | Old line | Region | What it adds | Verdict on target | Re-port anchor |
|---|---|---|---|---|---|
| #1 | 9 | module docstring | the overlay note | applies clean | A1 |
| #2 | 19 | import block | `import os` | **rejected** (block rewritten) | A2 |
| #3 | 36 | `from vllm.v1.kv_offload.base import (…)` | `Medium,` | applies, offset 1 (lands at 43, in the right block: `Medium` is defined in `kv_offload/base.py:53`) | A3 |
| #4 | 88 | module constants | env name, default 2, tracker bound, measured numbers | applies, offset 2 | A4 |
| #5 | 323 | `__init__` | env read, boot log line, tracker creation | applies, offset 130 | A5 |
| #6 | 720 | new methods before `lookup()` | `_record_fs_admit_hit`, `_filter_fs_admitted`, `_fs_admit_store_keys`, tracker clearing | applies, offset 176 — **but the body still calls `self.create_store_job`** | A6 + rewrite |
| #7 | 768 | `lookup()` | `self._record_fs_admit_hit(key, req_context, exclude_tier_idx)` on primary HIT | **rejected** (3 new lines: `is_evictable` test, `on_evictable_primary_hit`) | A7 |
| #8 | 1093 | `_cascade_existing_chunks_to_request_level_tiers` | admitted subset instead of `ready_keys` | **rejected** (`create_store_job` gone) | A8 |
| #9 | 1154 | `complete_store` | admitted subset instead of `keys` | **rejected** (same) | A9 |

**Warning (VÉRIFIÉ).** Applying `0004` as-is with fuzz would leave hunk #6 in place: the file compiles, and the engine raises
`AttributeError: 'TieringOffloadingManager' object has no attribute 'create_store_job'` the first time a chunk crosses the
threshold — i.e. in production, after a warm-up. The patch must be **re-ported, never forced**.

#### 3.b.2 Re-port of the filter (one file, anchor-based)

Every anchor below was checked to occur exactly once in the target file (VÉRIFIÉ).

| Anchor | Target line(s) | Change |
|---|---|---|
| A1 docstring: `…that accept stores for the request` / `2. Primary tier is the gateway` | 10–12 | add the overlay note (hunk #1) |
| A2 `import functools` | 22 | add `import os` after it |
| A3 `from vllm.v1.kv_offload.base import (` block | 36–51 | add `Medium,` |
| A4 constants block (hunk #4 lands at 97) | ≈ 97 | add the overlay constants |
| A5 `self.secondary_tiers = secondary_tiers or []` + `self._job_id_counter: int = 0` (hunk #5 lands at 516) | ≈ 516 | add the filter state |
| A6 end of `get_stats()` (`detector.stats,` `)`) followed by `@override` / `def lookup(` (hunk #6 lands at 992) | ≈ 992 | insert the filter methods |
| A7 primary-HIT block of `lookup()` | 948–952 | insert the hit-recording call |
| A8 cascade site 1 (`_cascade_existing_chunks_to_request_level_tiers`) | 1446–1451 | gate before `_claim` |
| A9 cascade site 2 (`complete_store`) | 1515–1520 | gate before `_claim` |

What is a copy (hunks #1, #3, #4, #5 and the method bodies of #6) versus what is a rewrite:

- **A7** — inside `if primary_hit is LookupResult.HIT:`, after the `on_evictable_primary_hit` block and before the `return`
  (the upstream block is now 5 lines, `:948-952`):
  ```python
  self._record_fs_admit_hit(key, req_context, exclude_tier_idx)
  ```
- **Crossing cascade, inside `_record_fs_admit_hit`** — `create_store_job()` no longer exists; the target's shared claim path is
  `_claim(keys, req_context, tier_idx, promote=False)` (`:1528-1582`), which locates, pins and registers the job:
  ```python
  if not self._should_store_to_tier(tier, 1):        # also checks access_mode.can_write
      continue
  claim = self._claim([key], req_context, tier_idx, promote=False)
  assert not claim.pending_keys and not claim.missing_keys
  if claim.job is not None:
      tier.submit_store(claim.job)
  ```
  For a chunk resident in RAM, `_locate(…, promote=False)` returns `HIT` (`:1245-1266`), so the claim pins it with
  `primary_tier.prepare_read` (`:1564`) and registers a non-promotion job (`:1566-1573`). `lookup()` runs under the manager
  lock the connector holds for the whole schedule step — the same lock `complete_store` runs under; SUPPOSÉ safe, to be proven
  by the crossing-cascade tests of the `admission` suite. Also honour the new per-request opt-out: skip a `tier_idx` present in
  `state.skip_cascade_tiers` when it is not `None` (the pattern of `:1511-1514`).
- **A8 / A9** — keep `_should_store_to_tier` first, then gate the keys:
  ```python
  admitted = self._fs_admit_store_keys(tier, ready_keys, req_context)   # `keys` at site 2
  if not admitted:
      continue
  claim = self._claim(admitted, req_context, tier_idx, promote=False)
  ```
  The assertion on the claim stays valid for a subset of keys that upstream itself asserts to be resident.
- Everything else (`Medium.STORAGE`, `tier.tier_type`, `OffloadKey`, `get_offload_group_idx` — `kv_offload/base.py:38-57`) is
  unchanged on the target.

#### 3.b.3 An out-of-tree alternative, and why it is not equivalent

A tier subclass could count by itself and drop `submit_store()` below a threshold. It would not reproduce the filter:
(1) the fs tier's `lookup()` runs only after a **RAM miss** (`tiering/manager.py:900-993`), so RAM hits — the signal the filter
counts — are invisible to it; (2) by the time `submit_store()` is called, `_claim` has pinned the RAM chunks and registered the
job; dropping it there must undo both (`fs/manager.py:139,155` keep `_store_jobs`, `_job_block_counts`) or the RAM tier leaks
pins; (3) `receives_stores` is per request, not per chunk. The in-tree one-file patch is smaller and exact.

#### 3.b.4 The out-of-tree module — one mandatory fix

`myia_vllm/kv_tier/lru_fs_tier.py:232` rebuilds a partial job with `dataclasses.replace(job_metadata, keys=…, chunk_ids=…)`.
On the target the job is `TieringTransferJob`, a plain class (`tiering/manager.py:150`), so `replace` raises `TypeError`
(VÉRIFIÉ on the prod-image code, which has the same class). Replace it with the concrete constructor:

```python
type(job_metadata)(                         # TieringTransferJob
    is_promotion=False,                     # a cascade job is never a promotion
    job_id=job_metadata.job_id,             # keep the id: the manager's per-job state stays consistent
    req_context=job_metadata.req_context,
    keys=[keys[i] for i in keep],
    chunk_ids=chunk_ids[keep] if chunk_ids is not None else None,
)
```

Signature measured at `tiering/manager.py:159-166`: `__init__(self, job_id, req_context, keys, is_promotion, alloc_fn=None,
chunk_ids=None)`. The all-skipped path (`_noop_store`, `lru_fs_tier.py:222`) is untouched. This is risk #1 of §5: a run-time
failure in the engine process on the first store batch mixing present and absent blocks, which is routine once the tier holds data.

#### 3.b.5 Test scaffolding to refresh (three files, VÉRIFIÉ signatures)

| File:line | Today | On the target |
|---|---|---|
| `test_fs_admission.py:126-138`, `test_step_commit_protection.py:70-71` | `ExampleSecondaryTierManager(offloading_spec=…, primary_kv_view=view, tier_type=…)` | `__init__(offloading_spec, parent_ctx, tier_type, backpressure_detector=None, access_mode=READWRITE)` (`tiering/base.py:313-320`); `parent_ctx` supplies `.kv_view` and `.lock` (`:332-343`, class `ParentContext` `:177`) |
| `test_fs_admission.py:142-144`, `test_step_commit_protection.py:73` | `TieringOffloadingManager(primary_tier=…, secondary_tiers=[…])` | `lock` is the first required parameter (`tiering/manager.py:428-433`) |
| `test_lru_fs_tier.py:91-98` | `TransferJob(job_id=…, keys=…, chunk_ids=…, is_promotion=False, req_context=…)` | `TransferJob` is abstract (`tiering/base.py:85`); build `TieringTransferJob` |

Measured on the prod-image code (throwaway CPU-only containers): `deploy` 2/2 PASS; `contract` 3 errors at setup (cause: line 70);
`tier` 2 passed / 7 failed (cause: line 92). `admission` is not runnable on a stock image. So the three suites currently prove
nothing about the new base until re-scaffolded — do that first (§5.3).

#### 3.b.6 Build recipe (fail-loud overlay, mirrors `overlay_nightly_3d7020db_fsadmit/Dockerfile:32-57`)

1. `FROM` the Muse image built on `ebf0f0c00`, pinned by digest.
2. Assert the stock fingerprints before overwriting (sha256 of the git blobs at `ebf0f0c00`, VÉRIFIÉ on the extracted trees;
   confirm inside the new image): `vllm/v1/kv_offload/tiering/manager.py` = `dcd0e3adeafd…`,
   `vllm/v1/kv_offload/cpu/manager.py` = `bf97bd5e46d3…`.
3. `COPY` the re-ported `tiering/manager.py` **only** (tierpin dropped → nothing in `cpu/manager.py`).
4. `py_compile` + static asserts: `_record_fs_admit_hit`, `_filter_fs_admitted`, `_fs_admit_store_keys` present;
   **`create_store_job` absent**; the filter calls `_claim`; upstream markers `commit_hits` and `Manager exclusion` present.
5. `LABEL org.myia.overlay=…`, `org.myia.base=<digest>`.
6. A new `port.py` carrying the 9 anchors (each asserted unique before replacement) with a `--check` mode; base blob read with
   `git show ebf0f0c00:vllm/v1/kv_offload/tiering/manager.py` (the object is already in the fork — no fetch).
7. Regenerate `PATCH.diff` from that blob; update `run_tests.sh` verdicts with the measured ones.
8. Pin the base by digest, as the existing overlay Dockerfiles do (`overlay_nightly_3d7020db_fsadmit/Dockerfile:32`), and keep a
   `docker save` of the base and overlay images: a moving nightly tag must never be able to change the base under the overlay
   (the tags' retention policy was not checked — SUPPOSÉ).

### 3.c Model-dependent parts

**Facts (VÉRIFIÉ, `config.json` of `meta-models/Muse-Glimmer-1.5-30B-INT4`):** `model_type muse_glimmer_text`; 52 layers;
32 attention heads; **2 KV heads**; head_dim 128; **`sliding_window` 2048**; `layer_types` = 39 × `sliding_attention` +
13 × `full_attention` (indices 3, 7, …, 51); `max_position_embeddings` 1 048 576; hidden 6656; weights `fractional_q4` packed.

**(c1) Hybrid KV cache groups.** Upstream's connector separates full-attention and sliding-window groups
(`offloading/config.py:48-60` `get_sliding_window_size_in_chunks`; `offloading/scheduler.py:245-266` group lists, `:482-540`
`_sliding_window_lookup`, `:719-729` only the window tail is offloaded, `:1327-1332` pending-blocks assert) and the doc has a
hybrid-attention section (`kv_offloading_usage.md:59-69`) requiring `--prefix-match-unit` to be supported by the model's
groups. The filter itself is group-agnostic: it is keyed by `OffloadKey`, which embeds the group index
(`kv_offload/base.py:38-48`), and gates per tier. **Unknown (SUPPOSÉ until first boot):** which KV cache spec the Muse model
port produces for `sliding_attention` layers. A `SlidingWindowSpec` is handled; a chunked-local or other spec would be treated
as full attention by the connector's grouping and stored block by block. Read it at boot from `kv_offload_config_info` and the
KV cache group log lines; expect two group indices (`_g0`, `_g1`) in the fs layout.

**(c2) Two KV heads at TP = 2.** `build_offloading_config` requires `total_kv_heads % tp_size == 0 or
tp_size % total_kv_heads == 0` and per rank `num_kv_heads == max(1, total_kv_heads // tp_size)` (`offloading/config.py:227-233`;
certification applies to the canonical layout only). 2 % 2 = 0 and 2 // 2 = 1 → passes. With the default layout each rank
writes its own pages under `_r0` / `_r1` (`file_mapper.py:44-49` forces rank 0 only for canonical / replicated layouts).
Measured: the path `/kv-tier-fs/meta-models_Muse-Glimmer-1.5-30B-INT4_59d06a8a75d3_r1/613/0_g0/6130.bin` matches all three
pruner regexes (`BLOCK_RE`, `HEX_RE`, `MID_RE`) — the pruner needs no change for this model's names.

**(c3) Tier sizes — re-derive, do not carry.** Per rank and per token, the full-attention group costs
`1 KV head × 128 × 2 (K, V) × bytes_per_elem × 13 layers`; the sliding group costs the same rate inside a 2048-token window
per sequence. With bf16 KV (SUPPOSÉ: follows the model's dtype, not read) that is 6 656 B per token per rank for the
full-attention group and ≈ 41 MB per sequence per rank for the sliding group. Consequences to **measure at boot**, not forecast:
GPU KV capacity (boot line `GPU KV cache size: N tokens`), `kv_offload_config_info{cpu_kv_cache_size_tokens}`, then apply the
sizing rule RAM tier ≥ 1.5 × GPU KV tokens. The RAM tier lives in host RAM (commit at 72.6 % at the last cycle — CLAUDE.md):
its size is a host-budget decision for the Muse profile, separate from the port.

**(c4) `pin` and offload are exclusive.** The Qwen4 prod profile runs `VLLM_WSL2_ENABLE_PIN_MEMORY=1` for the PLE table and
forbids any offload flag (`medium-qwen4-35b-a3b.yml:44`, `:155`). A Muse profile with tiers must run `pin=0`
(`medium-swift15-27b-fstier.yml:249`). SUPPOSÉ: Muse has no PLE table to pin; verify that nothing in the Muse path needs UVA.

**(c5) Flags of the fstier profile that belong to the model, not to the tiers.** `--gdn-prefill-backend triton` (`:191`),
`--disable-extensible-kv-cache` (`:193`), `--max-model-len 262144` (`:195`), `--kv-cache-dtype nvfp4` (`:196`),
`--max-num-seqs 48` (`:202`), `--mamba-ssm-cache-dtype float16` (`:213`), `--tool-call-parser qwen3_coder` /
`--reasoning-parser qwen3` (`:215-216`) are Swift-specific; the Muse profile takes its own. Two of them touch the tiers
indirectly: `--disable-extensible-kv-cache` sizes the GPU KV cache from the profiling estimate (field
`enable_extensible_kv_cache`, `config/cache.py:399`; flag declared `arg_utils.py:1437`; the `--disable-` form accepted on
v0.34.0 is SUPPOSÉ still generated on the target), and `--prefix-match-unit 16` must suit the Muse groups (c1).

**(c6) Filter details tied to Swift.** The GDN latest-state rule (`MYIA_FS_ADMIT_GDN_LATEST`) is inert for a model without
recurrent layers; keep it as dead code or drop it in the re-port. `sync_load_budget_bytes` is "treated as 0 for models with
Mamba layers" upstream — irrelevant here.

**(c7) Biggest unknown, outside the tiers.** Muse support on vLLM (vllm#75696) is itself a port under way (sibling work,
`patches_lf/`). The tiers can only be validated on top of a booting Muse image; everything in §4 phase 2 onward depends on it.

---

## 4. Test checklist — proving the tiers survive on the new base

Standing rule, checked at every phase: **never `pin=1` with offload** (`VLLM_WSL2_ENABLE_PIN_MEMORY` ≠ 1 in the container;
boot log `Using 'pin_memory=False' as WSL is detected`). Probes go to `127.0.0.1`, never `localhost`; `docker logs --tail`
only; any engine restart is a user GO with a window announced beforehand.

**Phase 0 — static, on the build host (no GPU, no container running).**
- [ ] 0.1 Stock fingerprints inside the new image (throwaway `docker create`, no `--gpus`):
      `MSYS_NO_PATHCONV=1 docker run --rm --entrypoint sh <NEW_IMAGE> -c 'V=$(python3 -c "import os,vllm;print(os.path.dirname(vllm.__file__))"); sha256sum $V/v1/kv_offload/tiering/manager.py $V/v1/kv_offload/cpu/manager.py'`
      → `dcd0e3adeafd…` and `bf97bd5e46d3…` before the overlay; only the first differs after it.
- [ ] 0.2 `port.py --check` passes (9 anchors, each unique); `py_compile` passes; static asserts of §3.b.6 step 4 pass.
- [ ] 0.3 `git diff --no-index <stock blob> <ported file>` shows no change outside the 9 anchor sites.
- [ ] 0.4 `lru_fs_tier.py` contains no `dataclasses.replace(`; its LF sha256 is recorded in the overlay README.
- [ ] 0.5 The profile passes the `deploy` suite (tier JSON still builds `TouchOnHitFsTier` from `/opt/kv_tier`).

**Phase 1 — CPU-only suites in a throwaway container of the overlay image** (`overlay_*/tests/run_tests.sh`, bind mounts
read-only, `-e CUDA_VISIBLE_DEVICES=`):
- [ ] 1.1 `tier` → 9/9 (after re-scaffolding `test_lru_fs_tier.py:91-98`), including the partial-skip test that exercises the
      §3.b.4 constructor.
- [ ] 1.2 `contract` → 3/3 (after re-scaffolding): upstream's step protection still holds with the filter present.
- [ ] 1.3 `admission` → 10/10 with the filter; with `-e MYIA_FS_ADMIT_MIN_HITS=0` the filter-on tests fail (write-through restored).
- [ ] 1.4 `upstream` on `tests/v1/kv_offload` + `tests/v1/kv_connector/unit/offloading_connector` extracted from `ebf0f0c00`,
      twice (filter on, `MYIA_FS_ADMIT_MIN_HITS=0`): expected relation (RAPPORTÉ from 2026-12-03) — the overlay's failure set
      is the stock image's plus exactly the tests asserting the write-through the filter removes; names may have drifted, count
      them and list them. GPU-dependent failures are not verdicts.
- [ ] 1.5 Control on the stock new image: `deploy`, `contract`, `tier` green; `admission` import error (filter absent) — this
      is what proves the overlay, not the base, carries the filter.

**Phase 2 — first boot in an announced GPU window (Muse profile, tiers on).**
- [ ] 2.1 Boot log: `fs admission: cascades to STORAGE tiers require >= 2 …`; `Using 'pin_memory=False' as WSL is detected`;
      `GPU KV cache size: N tokens`; the KV cache group lines show the expected groups (c1).
- [ ] 2.2 `/metrics`: `vllm:kv_offload_config_info` labels (`cpu_num_chunks`, `cpu_kv_cache_size_tokens`) → RAM tier tokens
      ≥ 1.5 × N (c3); record both.
- [ ] 2.3 `/dev/shm` holds the offload region and nothing else stale (`df -h /dev/shm` inside the container log line
      `[shm-orphan purge] done:`).
- [ ] 2.4 Filesystem layout after a few requests: `<root>/meta-models_Muse-Glimmer-1.5-30B-INT4_<digest>_r{0,1}/<hhh>/<hh>_g{0,1}/…bin`;
      the pruner in dry-run lists them as candidates once older than 30 min.
- [ ] 2.5 Canonical prefix ratio over the window:
      `Σ vllm:prompt_tokens_cached_by_source_total{source="device"|"host"|"disk"|"p2p"} / vllm:prefix_cache_queries_total`
      (`.claude/commands/vllm-surveillance.md:344`; `prefix_cache_hits_total` counts the device alone).
      ```bash
      curl -s http://127.0.0.1:5002/metrics > <repo>/.tmp/m.txt
      python -I - <repo>/.tmp/m.txt <<'EOF'
      import re, sys
      t = open(sys.argv[1], encoding="utf-8").read()
      def tot(metric, srcs=None):
          s = 0.0
          for m in re.finditer(r"^" + re.escape(metric) + r"\{([^}]*)\}\s+([0-9.eE+-]+)$", t, re.M):
              if srcs and not any(f'source="{x}"' in m.group(1) for x in srcs):
                  continue
              s += float(m.group(2))
          return s
      num = tot("vllm:prompt_tokens_cached_by_source_total", ["device", "host", "disk", "p2p"])
      den = tot("vllm:prefix_cache_queries_total")
      print(f"canonical prefix ratio = {num:.0f}/{den:.0f} = {num / den if den else float('nan'):.4f}")
      EOF
      ```

**Phase 3 — replay test (the only proof of a tier is its own source counter).**
- [ ] 3.1 Send prompt P (≥ 8 K tokens, deterministic text from a seed). Snapshot `…cached_by_source` counters.
- [ ] 3.2 **Evict**: push filler requests with distinct long prompts until P's chunks have left the GPU KV cache and the RAM
      tier (`kv_offload_tiering_primary_write_usage_perc` back to low, or wait for natural eviction). For the restart variant:
      container restart in the window (RAM tier lost by design).
- [ ] 3.3 Resend P: TTFT drops, `num_cached_tokens` > 0 in the response (`--enable-prompt-tokens-details`), and the **delta of
      `source="disk"`** (or `"host"` if the chunk was still in RAM) accounts for it. A fast answer with only a `source="device"`
      delta proves nothing (instrument rule).
- [ ] 3.4 Negative control: P with its first tokens changed → no host/disk delta.
- [ ] 3.5 Restart survival: after 3.2-restart, 3.3 must show a `disk` delta on the first replay.

**Phase 4 — the filter (K5) and the module (K4).**
- [ ] 4.1 First store does **not** reach the fs tier: after 3.1, `kv_offload_tiering_write_bytes` flat and no new block file for
      P's chunk hashes (list the tier dir before/after).
- [ ] 4.2 Second and third RAM-hit replays (before eviction): at the threshold, `write_bytes` rises by the crossing cascade
      while the chunk was never evicted — this is the behaviour that distinguishes the filter from a plain write-behind.
- [ ] 4.3 Control `MYIA_FS_ADMIT_MIN_HITS=0` (profile comment `:142`: needs a recreate): `write_bytes` rises from the first store.
- [ ] 4.4 Skip-rewrite: replay a long-lived prefix with a new suffix → `get_stats().store_skipped_keys` > 0, no `TypeError` in the
      log, `write_bytes` grows only by the new blocks.
- [ ] 4.5 Touch-on-hit: mtimes of P's block files move after 3.3 (`find <root> -name '*.bin' -newer <stamp>`).

**Phase 5 — pruner (K9).**
- [ ] 5.1 Dry-run: `python3 myia_vllm/scripts/monitoring/fstier_pruner.py` (no `--apply`) lists candidates older than 30 min,
      none younger; `cap_bytes` > 0 requires C: ≥ 12 % free — otherwise the tier is inert (current state: `cap_bytes: 0`).
- [ ] 5.2 `--apply` with a lowered `--max-gib` on a scratch root: oldest-mtime files deleted first, touched files kept.
- [ ] 5.3 `fstier_state.json` `ts_utc` refreshes at :20 / :50; `files_total` consistent with the tier dir.

**Phase 6 — soak (hours, within the normal surveillance).**
- [ ] 6.1 `…kv_offload_tiering_write_bytes` rate versus the RAPPORTÉ 5.0 GB/h cruise; write:read ratio on the fs tier.
- [ ] 6.2 `…cascade_job_failures` and `…promotion_job_failures` at 0; no `AttributeError` / `TypeError` in `docker logs --tail`.
- [ ] 6.3 `kv_offload_tiering_lookup_async_delay_seconds` is **not** a disk latency (surveillance `:86`): do not alert on it.
- [ ] 6.4 Host commit stays under the 85 % threshold; `/dev/shm` orphan purge works across a watchdog restart.

---

## 5. Risks, open questions, smallest first experiment

### 5.1 Risks (ranked)

| # | Risk | Label | Mitigation |
|---|---|---|---|
| R1 | `lru_fs_tier.py:232` raises `TypeError` on the first partially-present store batch → engine crash once the tier holds data | VÉRIFIÉ on code | §3.b.4 fix before any window; `tier` suite 1.1 |
| R2 | Filter patch forced instead of re-ported → compiles, `AttributeError` at the first threshold crossing | VÉRIFIÉ | anchor-based `port.py`, `create_store_job` asserted absent |
| R3 | The three suites pass vacuously or error at setup on the new base → the contract is no longer guarded | VÉRIFIÉ (measured) | re-scaffold first; 1.5 control |
| R4 | KV cache spec of `sliding_attention` layers unknown → offload semantics and `--prefix-match-unit` unverified | SUPPOSÉ | 2.1, 2.2 readings; adjust the flag or the groups |
| R5 | fs tier inert: pruner `cap_bytes: 0` while C: < 12 % free | VÉRIFIÉ (state file) | free disk on C: before expecting any `disk` hit; track `cap_bytes` in surveillance |
| R6 | RAM budget: 32 GiB region + page cache for fs reads on a host at 72.6 % commit, with a new model's host needs unknown | SUPPOSÉ | size the tier from 2.2 and the commit reading; `mem_limit` per profile |
| R7 | Base image not reproducible: a nightly tag can move or disappear under the overlay | SUPPOSÉ (retention policy not checked) | pin by digest, `docker save` |
| R8 | Drift velocity: 798 commits in 10 days between the last port base and the target; any in-tree patch is short-lived | VÉRIFIÉ | keep the overlay to one file, fail-loud Dockerfile, and propose the filter upstream (a per-tier `store_min_hits` would be a small PR) |
| R9 | `commit_hits` refusal is all-or-nothing per step: a single evicted chunk forces a recompute of the whole reported set | RAPPORTÉ (fiche), not measured here | watch preemptions and `prefix_cache_queries` after the switch |
| R10 | The pruner's unit runs the script from the `D:/vllm` working tree (`fstier-prune.service:10` → `/mnt/d/vllm/myia_vllm/...`) | VÉRIFIÉ (unit file) | never leave the main clone on a branch that edits it (standing rule); a checkout changes the prod pruner |
| R11 | `--disable-extensible-kv-cache` / `--enable-prompt-tokens-details` availability on the target not re-verified beyond the field and the enable flag | SUPPOSÉ | 0.5 / first `vllm serve --help` on the new image |

### 5.2 Open questions (for the registry; none blocks phase 0–1)

1. **RAM tier size for Muse** — depends on 2.2 (GPU KV tokens) and the host budget (R6). Default: keep 32 GiB until measured.
2. **Keep the exact in-tree filter, or accept the out-of-tree approximation?** Recommendation: in-tree (§3.b.3) — the
   approximation loses the crossing cascade, so a long-lived prefix is persisted one eviction later (after a recompute).
3. **Is the fs tier worth its disk for Muse?** The KV volume per token differs from Swift's (c3); the answer is the measured
   write rate of phase 6 against the free space on C:.
4. **Propose the filter upstream?** A per-tier "minimum hits before store" under `TieringOffloadingSpec` would remove the only
   in-house patch; R8 says the sooner the better.
5. **Which image is the base?** The sibling build on `ebf0f0c00` (with the Muse model patches) or upstream's nightly at that
   commit; the overlay recipe is the same. If the sibling's build touches `tiering/manager.py` or `cpu/manager.py`, the
   fingerprints of step 0.1 change — check them on that image, do not assume.

### 5.3 Smallest first experiment (no GPU, no production impact)

**Experiment 0 — "the four suites green on the new base", in a throwaway CPU-only container.**

1. Build context `overlay_<new-base>_fsadmit/`: re-ported `tiering/manager.py` (§3.b.2), fixed `lru_fs_tier.py` (§3.b.4),
   re-scaffolded tests (§3.b.5), new `port.py` + `PATCH.diff`.
2. Apply on a copy of the stock file from `git show ebf0f0c00:…`; `patch --dry-run` of the *new* `PATCH.diff` must be clean;
   `py_compile`; static asserts.
3. `docker create` a container of the stock new image with the test command, `docker cp` the tests and the module in,
   `docker start -a`, then remove that container by name (isolated command).
4. Pass criteria: `tier` 9/9, `contract` 3/3, `deploy` 2/2, `admission` 10/10 with the filter and the expected failures with
   `MYIA_FS_ADMIT_MIN_HITS=0`; plus the upstream relation of 1.4.

Cost: minutes of CPU, zero VRAM, zero production change. It retires R1, R2 and R3 before any GPU window is requested; phase 2
above is the first experiment that needs one.

---

## Appendix A — Evidence base

| What | Where | Size |
|---|---|---|
| Extracted patches + manifest (with per-hunk dry-run verdicts for three targets) | `D:/vllm/.tmp/muse_eval_20261220/kv_patches/` (5 `.patch`, `MANIFEST.json`) | 83 KB |
| Evidence trees (`git archive` of `vllm/v1/kv_offload`, connector, config, metrics, docs at three commits), sha256 censuses, dry-run outputs, model config probe | `D:/vllm/.tmp/muse_eval_20261220/upstream_probe/` (`files/`, `hashes/`, `extracted/`, `dryrun/`, `muse_config_probe.json`) | 59 MB |
| In-house sources | `D:/vllm/myia_vllm/kv_tier/`, `D:/vllm/myia_vllm/configs/docker/overlay_{v0340_fsadmit,v0340_tierpin,nightly_3d7020db_fsadmit}/`, `D:/vllm/myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml`, `D:/vllm/myia_vllm/scripts/monitoring/` | — |
| Memory fiches read | `project_kv_offload_tiers`, `project_kv_tier_replay_ratio`, `project-tierpin-upstream-71363` | — |

Read-only throughout: no commit, no fetch or checkout in `D:/vllm` (git objects for the three commits were already in the fork),
no `docker exec`, no `--gpus`, no running container touched; the only containers were `docker create` ones, removed by name.
`.env` was read for key presence only (counts), never for values.

## Appendix B — Gotchas met while measuring

- **CR detection**: in this Git Bash, `grep -c $'\r'` reports every line (MSYS grep strips the CR from the pattern → empty
  pattern). Use `tr -cd '\r' < file | wc -c`. All patched files and patches are LF (0 CR). The bind-mounted
  `lru_fs_tier.py` working-tree copy is CRLF (260 CR for 260 lines) — harmless to Python, but its sha256 differs from the blob's.
- **`comm`** compares whole lines: sorting on a key (`sort -k2`) produces "not in sorted order" and spurious output. Plain
  `LC_ALL=C sort`.
- **GNU patch** prints `(offset 1 line)` in the singular: a status regex written for `lines` mislabels the hunk as clean.
- **`git archive` needs real paths**: `vllm/v1/worker/kv_offload` and `vllm/v1/core/kv_cache_utils/` do not exist at these
  commits (`vllm/v1/core/kv_cache_utils.py` is one file; the worker file is `vllm/v1/worker/gpu/kv_connector.py`).
- **Counting added lines** with `grep -c '^+[^+]'` skips added blank lines: it under-counts (+251 instead of +274 for `0004`).
  The overlay README's figures follow the under-counting convention.
- **`tail -N` on a `--stat`** hid the first lines of a 21-file diff and nearly hid that `cpu/manager.py` changes between the
  two recent commits; equal dry-run verdicts on two files do not prove the files are equal.
