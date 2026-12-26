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
