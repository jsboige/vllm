# Scratch objects of the Alpie Seed bench — full pins

Written at c139 (2026-12-23) before the first removal, because `NOTES.md` prints the pins
truncated (`rev 5a1e0aad…`, `sha256 fd6c4ab8…`) and a truncated pin cannot prove that a file
downloaded again is the file that was measured.

How the pins were read: the size and sha256 of each removed GGUF were re-read on the file itself
at 14:10Z (16 s for both). The loyal-6gb sum equals the `SHA256SUMS` published by
`LoyalAI/loyal-6gb`; the SmolSwarm sum equals the one in the GGUF repository's README. The two zip
sums are those recorded at pass 3, re-checked at c139 against the release's asset digests; names
and sizes match too.

## `loyal-6gb.gguf` — **removed at c139**, from `.tmp/s6/loyal-6gb/`

- Source: `LoyalAI/loyal-6gb`, revision `5a1e0aadca6e25468146e0ef18e1f191102de693`.
- Size: 6 163 839 520 bytes (5.741 GiB).
- sha256: `fd6c4ab8bad7bd626b70c14fe139818b2501c54ced96130672afc01aed8ec079`.

## `SmolSwarm-9B-Q4_K_M.gguf` — **removed at c139**, from `.tmp/s6/smolswarm/`

- Source: `HuggingFaceSwarms/SmolSwarm-9B-GGUF`, revision
  `610fb7db8056e97f54ee9ade9e97d038504cda4b`.
- Size: 5 680 522 464 bytes (5.29 GiB).
- sha256: `325e01002d8832098c6ef927afe2831ef1dc217112c166993389a0975ed84a10`.

## `alpie_seed-text-q4_k_m.gguf` — **kept**, in `.tmp/models/alpie-seed/`

Kept until the adoption question asked at c139 is answered: it is the bench winner and the
service candidate.

- Source: `169Pi/Alpie_Seed_GGUF`, revision `e6a11c808ddcd6efcc7a9c1206c739b1a377b808`.
- Size: 5 629 111 232 bytes (5.24 GiB).
- sha256: `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7`.

## llama.cpp `b13526`, CUDA 12.4, Windows — **kept**, in `.tmp/llamacpp-b13526-cuda/`

Kept until the adoption question is answered: this build is the server the candidate would run on
(`llama-server.exe --version` → `1.2.0-dev (build 13526, commit d2413cefa)`).
1.38 GiB, 56 files, extracted from release `b13526` of `ggml-org/llama.cpp`. The two source zips
are no longer on disk:

- `llama-b13526-bin-win-cuda-12.4-x64.zip`, 408 259 842 bytes,
  sha256 `4e184bd798f295d0616821c07d824346c5d578ecd25fe044c503f9edf53db8d4`.
- `cudart-llama-bin-win-cuda-12.4-x64.zip`, 391 443 627 bytes,
  sha256 `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6`.

## Why the two GGUFs go

- Both are measured (passes 4 and 5 of `NOTES.md`): loyal-6gb 33/40 in 134.9 s on 8 017 MiB,
  SmolSwarm-9B 29/40 in 39.4 s on 6 612 MiB. The bench winner, Alpie Seed Q4_K_M, ties loyal-6gb
  on score at 2.85× the speed on 6 606 MiB, and is above SmolSwarm-9B by the registered rule.
- The seat's Maintenance lane measured `.tmp/` at 18.29 GiB and D: at 9.95 % free
  (`po2026-maint-mandat-vllm-tmp-20261223T1400Z`); my own reading agrees (185.27 GiB free,
  9.945 %, 14:10Z). The two files are 11.03 GiB of it.
- Cost of the removal: a later pre-registered pass on either model must download it again
  (the SmolSwarm file took 23 min 11 s at c138). The full pins above make that download
  verifiable; the metadata folders `.tmp/s6/loyal-meta/` and `.tmp/s6/smol-meta/` (published sums,
  configs) stay on disk.

## Not removed

The Alpie Seed GGUF and the `b13526` CUDA build stay until the user answers the adoption question
asked at c139. If the answer keeps Mellum, both are removed under the same rule: this file already
carries their pins.

## Moved out of scratch — 2026-12-26 (adoption, Q-P2026-10 (a))

The user chose option (a) on 26/12. Both objects left `.tmp/` by `Move-Item` to the seat runtime
folder `C:\Production\vllm-po2026\alpie-seed\`: the GGUF as
`alpie_seed-text-q4_k_m.gguf` (same size 5 629 111 232 B, sha256 re-read after the move
`6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7`) and the build as
`llama-b13526-cuda\` (56 files). Nothing of either remains under `.tmp/`. D: was freed of them
(reading after the move: see the c172 cycle post); the adoption and its rollback are in
`docs/seats/po2026-local-model.md`.

## Removed at c180 — the re-downloadable objects of `.tmp/` (2026-12-27)

The seat's Maintenance lane agreed on 27/12 (00:05Z) that this lane removes the re-downloadable objects
of `D:/Dev/vllm/.tmp` once their pins are in this file. Each pin below was read on the file itself on 27/12
between 01:40Z and 02:04Z and compared with what the source publishes: the asset digest of a GitHub release,
the digests of PyPI, the head of the remote branch after a `git fetch`, or the bytes of the pinned file
read again by ranges. Nothing was removed before this section was on `main`. The measured gain is in
the c180 cycle post of this lane on the seat's machine board.

### Betelgeuse `v0.7.0-alpha-orionis` — `.tmp/betelgeuse-release-070/` (2 files, 64 664 122 bytes)

- Source: release `v0.7.0-alpha-orionis` of `Betelgeuse-AI/Betelgeuse`, published 2026-11-26T16:44:19Z.
- `betelgeuse-v0.7.0-alpha-orionis-linux-x86_64-sm86.tar.gz`: 64 663 887 bytes, sha256 `7e4b9c510c0f541d233dd92d7f14009614e10bc1f60003a3332b462aa52d2792`.
- `SHA256SUMS`: 235 bytes, sha256 `3d23f06ceca7f6a85af771ec060b65c40df5492c571b056aa6361c65614837bc`.
- Both sums equal the asset digests of the release (GitHub API, read on 27/12); line 1 of `SHA256SUMS`
  is the sum of the tarball.
- Downloaded on 27/11 (file time 2026-11-27T14:49:26Z): a Linux x86-64 / CUDA SM86 build, whose `README.txt` was read
  (46 entries in the archive, server `bel-server`); never run on this Windows seat. The
  repository holds no note of it.
- Way back: the two assets of `https://github.com/Betelgeuse-AI/Betelgeuse/releases/download/v0.7.0-alpha-orionis`, checked against the two sums.

### llama.cpp `b13526`, CPU, Windows — `.tmp/llamacpp-b13526/` (53 files, 100 440 389 bytes)

- Source: release `b13526` of `ggml-org/llama.cpp`, published 2026-12-19T22:41:55Z.
- `llama-b13526-bin-win-cpu-x64.zip`: 27 726 376 bytes, sha256 `143ba3c139075cff930f65b2a8a042e4fdfbb1494df7d594e785d2d8a5477be2`, equal to the asset digest; the same pin as `PREREGISTRATION.md`.
- `bin/` is its content unpacked: of the 52 files of the archive, 52 are on disk with the size and the
  CRC32 of their entry, 0 are missing, 0 differ; `bin/` holds 0 file(s) not in the archive.
- Why it goes: it is the CPU build of pass 3 (`NOTES.md`, "What is left on disk"). The service runs the
  CUDA build, moved out of scratch on 26/12 (section above).
- Way back: the asset `https://github.com/ggml-org/llama.cpp/releases/download/b13526/llama-b13526-bin-win-cpu-x64.zip`, checked against the sum, unpacked.

### Two clean clones — `.tmp/mcp-servers-sk/` (2 645 files, 73 356 023 bytes) and `.tmp/gguf-plugin/` (220 files, 1 623 745 bytes)

| folder | remote | branch | HEAD | head of the remote branch (27/12, after `git fetch`) |
| --- | --- | --- | --- | --- | --- |
| `mcp-servers-sk` | `https://github.com/jsboige/jsboige-mcp-servers.git` | `main` | `4ab0253f9ecdb4d6a195a09ba7e9eaa36b3bcb36` | `242f25ed34f43dfc5c766fa8892981e75b730484` |
| `gguf-plugin` | `https://github.com/jsboige/vllm-gguf-plugin.git` | `integration/pending-prs-20261204` | `a345745a16d37987d8b6ed82c5b61e8a15b2aca2` | `1b75f522b69e76c399b70104732bd00e0e394690` |

In both: no modified file, no stash, no other local branch or tag, no unreachable object
(`git fsck --unreachable --no-reflogs`), the clone is its only worktree, and each HEAD is an ancestor of the
head of its remote branch — so every commit on disk is on GitHub. `mcp-servers-sk` keeps one ignored
folder (`servers/sk-agent/__pycache__/`); the submodule `third_party/llama.cpp` of `gguf-plugin` was never
initialised.

- Way back: `git clone <remote>` into a new folder, then `git checkout <HEAD>` in it.
- `gguf-plugin` holds the branch `integration/pending-prs-20261204` of the fork (contribution options in
  `gguf_plugin_recon/NOTES.md`).

### `gguf-0.19.0-py3-none-any.whl` — `.tmp/minicpm5/pypi/` (118 475 bytes)

- Source: PyPI project `gguf`, release `0.19.0`.
- sha256 `70bcd10edfe697fb2dad6e40af2234b9d8ece9a41a99761405121ebda1c3c1cd`, equal to the digest published by PyPI (read on 27/12).
- Way back: `https://files.pythonhosted.org/packages/b3/bb/d71d6da82763528c2c2ed6b59a9d6142c6595545a4c448e2085d155e88c2/gguf-0.19.0-py3-none-any.whl`, checked against the sum.

### Fragments of a download speed test — `.tmp/minicpm5/speedtest/` (8 files, 107 187 385 bytes)

Written on 06/12 (file times 2026-12-06T20:30:14Z) by eight parallel range downloads of the MiniCPM5 bench model,
each stopped short; the command that produced them left no note.

- Source: `openbmb/MiniCPM5-15B-A2.5B-GGUF`, file `MiniCPM5-15B-A2.5B-Q4_K_M.gguf`, revision
  `9f0e57b2c67d789c4d746ea10090653fa37886c9` — 9 115 883 936 bytes, sha256 `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523` (the `lfs` oid read on 27/12; the size and the sum are the pin of
  `minicpm5_eval_po2026/NOTES.md`).
- `p<i>` is the range `[i × 200 000 000, i × 200 000 000 + size)`: each of the 8 was read again by range
  and compared in full on 27/12 (2026-12-27T01:55:36Z, HTTP 206, 107 187 385 bytes received, 8 of 8 identical).

| file | bytes | sha256 |
| --- | --- | --- |
| `p0` | 5 947 392 | `3bfabcc408247894a2e26a2b7fa3fd64091dddd65eccbfabcd9f5ffddbbb88e2` |
| `p1` | 31 526 601 | `e5d1c1b943aa4d7d381432fc510daa7002042f997dade6e8609a1097febd8a46` |
| `p2` | 7 327 927 | `0c26dbc7990c6a7b0bd3916d81ae858d47bcdf85e634f0645127d06c4e0745e4` |
| `p3` | 8 674 861 | `b3252affc7ba0fe88c62bc88f03a2d72289adf992249dacc2ff28abceea9d949` |
| `p4` | 10 643 901 | `2b7cb2af2771c2a1f1dc62a8edefb441030e4c46c7dc5b54f2427e0a862c5445` |
| `p5` | 8 095 498 | `d99e3dd630a5965507da7031d0a6fcf8bf7007fe080ad6348e0010161150244f` |
| `p6` | 7 098 549 | `381c7731b56b43097ca703eda5d7b0b3818d87e81028e97e0d57ba8a91b2aa38` |
| `p7` | 27 872 656 | `ef954b20fe7dd45d05c9983d882da8fb2c9f8d004c331362d53031751f138c67` |

### Frozen copy of `myia_vllm` at `794c38a6b4` — `.tmp/mini_tests/vllm-794c38a6b467-a4cb7c/` (1 230 files, 42 539 959 bytes)

- Made on 21–22/12 by the mini_tests driver (`driver.py --repo . --ref 794c38a6b4 --copy …`, README line
  102; marker written 2026-12-22T05:15:27Z).
- Regenerable from this repository: commit `794c38a6b467e7a34f5a1e8e9281fa5a213b9f8c`, on `origin/main`. Compared file by file on 27/12 with
  `git cat-file --batch`: the 1 229 tracked files are byte-identical to their blob at that commit; the last
  file is the marker `.frozen`, which holds the commit id.
- Way back: `git archive 794c38a6b467e7a34f5a1e8e9281fa5a213b9f8c myia_vllm` unpacked into an empty folder.

The seven objects make 389 930 098 bytes (371.9 MiB).

### Not removed at c180

`.tmp/pr-review/union/` holds work that is nowhere else: a repository without remote, one commit and
17 staged entries on no remote ref. The rest of `.tmp/` (368 MiB at 01:40Z: the cycle scripts and the
evidence of `.tmp/s6/`, review notes and outputs of earlier sessions) was not qualified this cycle. They stay.
