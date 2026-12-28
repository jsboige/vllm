# Muse Glimmer 1.5 30B — evaluation kit (archived 2026-12-20)

Candidate upgrade for the Qwen4-35B-A3B prod. **User GO, 2026-12-20 11:40Z (verbatim):**

> Go. je pense que l'économie en tokens compensera la perte en vitesse, et la qualité supérieure sur les benckmarks est la bienvenue.
> Fais bien attention de ne pas perdre tout ce qu'on a, notamment sur le KVCache FS qui est important pour nous. S'il faut patcher, on patche en attendant que main emporte tout ce dont on a besoin

Priority (user, 2026-12-20 12:00Z, verbatim): "Disons que l'avantage si on arriveà faire tourner Swift, c'est qu'on a l'économie de tokens sans la perte de capacité. Mais Muser glimmer est supérieur, et je pense que c'est quand même ce qui compte le plus"
→ **Muse first; Swift-Qwen4 NVFP4 (IteraCompute) second.**

The GO covers the **test image build and the GPU 2 slot** (GPU 2 belongs to CoursIA: slot requested from the
CoursIA Coordinator, announced on `global`). **A prod switch is not covered** — it needs its own measurement
+ user GO + an announced window on GPUs 0/1.

## Contents

| Path | What |
|---|---|
| `KV_TIERS_PORT_PLAN.md` | Inventory of our in-house KV tiers vs upstream (574 lines): what upstream already covers (RAM + fs tiers, `TieringOffloadingSpec`), what must be ported (admission filter), test state, recommended experiment 0 |
| `kv_patches/` | 5 candidate patches + `MANIFEST.json` (origin, base, apply status on the `44d15cc43` base) |
| `image/` | `Dockerfile` of `vllm-openai-muse15-test:v1`, the author's two patches (0001 wna16 per-group offset, 0002 quantized embedding + drafter over PP), base manifest and image inspection |
| `scripts/` | `serve_muse.sh` (dry by default; `MUSE_DRY=0` to run; `MUSE_DRAFTER=1` with the drafter), `dl_muse.sh` + `dl_guard_muse.sh` (download recipe with the fail-closed backslash-mount guard), `dl_verify.sh` (byte-total verification in the Ubuntu cache) |

Scratch (not committed, `.tmp/muse_eval_20261220/`): experiment 0 outputs (`exp0/`), upstream probe extraction
(60 MB), probe transcripts.

## State at archive time (2026-12-20 19:0xZ local)

- **Test image built**: `vllm-openai-muse15-test:v1` (ID `sha256:05191c82…`, 36.76 GB), base
  `vllm/vllm-openai:nightly-44d15cc43dd7…` (digest `sha256:f77ba7b4…`, first nightly after the author's commit
  `ebf0f0c00`; 19 commits ahead, 0 behind, none of the 5 patched files), vLLM `0.35.0rc1.dev928+g44d15cc43`
  (prod: dev892). Author patches 0001 + 0002 applied cleanly (dry-run of 0003/0004: rc 0). Pull 9.20 GiB in 68 min.
  No-GPU checks ok: architecture `MuseGlimmerForConditionalGeneration` listed, tool/reasoning parsers
  `muse_glimmer` present. Limits: **vision tower must stay unloaded** (`--limit-mm-per-prompt '{"image":0,"video":0}'`),
  Python 3.14.11, no `CMD`, `vllm._C` not verifiable without GPU, **`serve_muse.sh` never executed yet**.
- **Weights in the Ubuntu HF cache** (repo `GuilhermeCBR/Muse-Glimmer-1.5-30B-INT4-vLLM` + `-INT4-assistant-vLLM`
  drafter + base `…-30B-W4`): 15.54 + 1.67 + 17.02 GiB, byte totals exact, 0 dangling, 0 incomplete
  (verified 18:38:58Z). huggingface_hub 2.x stores content in the cache-wide sharded store
  `<cache>/blobs/<xx>/<sha256>` — a repo's `blobs/` entries are 79-byte symlinks; `du` of the repo dir measures nothing.
  **28/12**: the base `…-30B-W4` copy was removed in the lane's VM disk cleanup (129 exclusive blobs, 18.24 GB freed;
  guest root 64 → 84 GB free) — `dl_muse.sh` re-fetches it (`dl_verify.sh` expects its 130 files).
- **Guest disk: 46.6 GiB free** (pruner floor 40 GiB) → Swift-Qwen4 NVFP4 (43.6 GiB) cannot be downloaded until space is freed.
- **KV tiers**: upstream covers RAM + fs tiers (`--kv-offloading-size`, `--kv-offloading-backend native`,
  `TieringOffloadingSpec`, out-of-tree tiers by `module_path`); tierpin is superseded; **upstream has no admission
  filter** — patch 0004 (9 hunks) applies only 5/9 textually on the new base and forced raises `AttributeError`
  → re-port by anchors (cascade `self._claim([key], …, promote=False)`); `lru_fs_tier.py:232` raises `TypeError`
  (`dataclasses.replace` on a non-dataclass) — one-call fix; the four test suites are stale.
  The pruner is capped at 0 while C: is under its 12 % reserve → the fs tier is inert until disk is freed.
- **Experiment 0** (four test suites green on the new base, CPU-only, container `muse15-exp0`) launched ≈ 18:45Z —
  result not yet in this archive.

## Next steps

1. Read the experiment 0 report (`exp0/EXP0_REPORT.md`), verify the four suite summary lines.
2. GPU 2 slot (CoursIA Coordinator + `global` announcement), then ledger hold via
   `python -I D:/CoursIA/scripts/coordination/debt_ledger.py check_pending --entity 'myia-ai-01#gpu2' --my-lane myia-ai-01:vllm --source git --json`,
   then `MUSE_DRY=0 bash serve_muse.sh` (TP=1, text, `127.0.0.1:5012`, vision tower unloaded).
3. Protocol: 34 capability tests, single stream, N=16, long context, with/without drafter; measure KV capacity
   (sliding-window layers unknown until first boot).
4. KV tiers for Muse: re-port the admission filter by anchors, fix `lru_fs_tier.py:232`, re-green the suites.
5. Swift-Qwen4 NVFP4 later: free guest disk first (named cleanup candidates, prod-use proof), download, TP=2 needs a prod window.