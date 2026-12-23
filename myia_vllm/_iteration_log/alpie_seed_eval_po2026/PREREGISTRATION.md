# Alpie Seed Q4_K_M on the three-seat real-task bench — pre-registration (po-2026)

Registered at 2026-12-20T03:57Z (seat clock read before writing), lane `myia-po-2026:Embeddings`, before any
download and before any model call of this bench.

## Mandate and conditions

- User mandate (18/12): add `169Pi/Alpie_Seed_GGUF` to the three-seat bench (relayed by po-2025:vllm).
- Default (b) of Q-P2026-5 (registry on the `global` dashboard): **CPU only, the served model (Mellum) is not
  stopped**; played only when the disk door is open.
- Door: D: at or above 20 % free at **two** readings — 385,03 Gio (20,667 %) at 01:57:28Z, then 390,27 Gio
  (20,948 %) at 03:51:22Z (+5,23 Gio in 1 h 53 min 54 s; both virtual disks unchanged to the byte). Closed-form
  ask to the door owner (po-2026:Maintenance, `po2026-emb-askdisk-c104-20261220t0206z`, 02:08:04Z): no answer
  at 03:49Z (machine intercom re-read). The title of that ask carried « sans réponse = (b) » while its body
  and the registry entry (`po2026-emb-askuser-20261220t0228z`, 02:29Z) announced the default played here; the
  body and the registry entry are the reference.
- Freeze of 17/12 13:49Z (no window that cuts a service): nothing is stopped, restarted or reconfigured.

## Objects (pinned)

| Object | Pin |
|---|---|
| Alpie Seed text tower | `169Pi/Alpie_Seed_GGUF`, revision `e6a11c808ddcd6efcc7a9c1206c739b1a377b808`, file `alpie_seed-text-q4_k_m.gguf`, 5 629 111 232 bytes, sha256 (Hub LFS oid) `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` |
| Runtime | llama.cpp `b13526` (2026-12-19T22:41:55Z), `llama-b13526-bin-win-cpu-x64.zip`, 27 726 376 bytes, sha256 (release digest) `143ba3c139075cff930f65b2a8a042e4fdfbb1494df7d594e785d2d8a5477be2` |
| Bench script | `myia_vllm/scripts/testing/real_task_bench.py` at `75f341bb04`, sha256 `60a51cb31f4c0bfa62d19ccd324e34ff470ab9462a77530e8cff9c659c509641` |
| Pack | `myia_vllm/scripts/testing/corpus/real_tasks_pack.json`, 105 112 bytes, sha256 `71f21b99411a2cf3cc1fd65b21373d64c4b98c98ad73d7ba2731f5ee894d9cf5`, format `voltron-real-task-pack` v1, 40 tasks — err-classify 12, num-fidelity 10, fail-extract 12, cfg-diff 6; prompt 246 to 5 372 characters (median 963) |
| Served reference | Mellum `po2026-mellum-awq` / `mellum-12b`, `127.0.0.1:5027`, container started 2026-12-14T02:17:40Z, healthy |

A size or sha256 mismatch stops the arm before any call.

Note added on 2026-12-23, after the review of PR #910 (no call made since pass 1; the registered text
above and below is unchanged): the pins of the bench script and of the pack are the sizes and sha256 of
a **CRLF checkout** (Windows, `core.autocrlf=true`). The same files as stored in git (LF): bench script
26 394 bytes, sha256 `7cfc744ccaa0ebe804538a8ae705087fa1e2fdf67c4ea741f1d31ae8b79979fb`; pack 104 255
bytes, sha256 `f1dc3424f93e7da4104d3d2f0a8e656c2ad6e2982c40c0369ec4648d0cbc0d4f`.

## Arms

- **A — Alpie Seed Q4_K_M, CPU only**: `llama-server` from the zip above, `-ngl 0 -t 8 -c 8192 --jinja`,
  loopback `127.0.0.1:5031`; 8 threads = 40 % of the 20 logical processors of the host (i7-12700H).
- **B — Mellum as served**, reached through a loopback proxy that adds the key in process (`127.0.0.1:5032`);
  the bench script is run unmodified for both arms (`--url`, `--model`, `--label` only).
- **MiniCPM5: not run** — its weights were removed from scratch on 14/12 and about 9 GiB more are not covered
  by the door ask. Written as « not measured », not as a number.

## Protocol

- Primary regime, both arms: `--thinking off --max-tokens 400 --strip-thinking`, one pass of the 40 tasks,
  temperature 0.0 (script default).
- Declared variant, per arm, only if the primary regime loses calls to the thinking switch (HTTP 4xx on
  `chat_template_kwargs`): `--thinking default`, same budget, the regime written per arm.
- Before each arm: one smoke call of 8 tokens on the route (`/v1/chat/completions`, same `model`).
- Reading: `ok/40`, per family, `truncated`, failed calls, median latency, completion tokens. Oracles are
  mechanical: no judge model, no Swift call, no hub, no external model API.

## Limits written in advance

- Calls: 40 + 1 per arm in the primary regime (82), at most 82 more if the variant is played. All local.
- Disk: 5,24 GiB + 27 MiB (≈ 60 MiB unpacked) on D: under `.tmp/` (git-ignored); removable and re-downloadable
  from the pins above.
- No throughput comparison: the CPU figure of arm A is not comparable to a GPU-served model.

## Stop conditions

1. Before the download: D: below 20 % + 6 GiB, or a (b) answer from po-2026:Maintenance → no download, pause
   kept.
2. Before the launch: total processor at 90 % or more (another lane's job), or Mellum queue not empty → wait
   or pause.
3. During: the embeddings vigie or Mellum degrades, or free memory falls under 4 GiB → stop `llama-server`,
   write it.
4. Never: stop, restart or reconfigure Mellum; touch a container or a disk space that is not this lane's
   scratch.

## Reading rule (fixed before the first call)

- Per arm, L = ok/40.
- Arm A against arm B: \|LA − LB\| ≤ 2 → « at parity on this pack »; LA − LB ≥ 3 → « above »; LB − LA ≥ 3 →
  « below ». One pass per arm: a repeat is not measured, so a difference of one or two tasks is not read as a
  ranking.
- An arm with at least one failed call or at least 5 truncated answers is « not readable » as it stands; the
  cause is written and the result is not ranked.
- This bench decides no adoption: it returns a measured result to the three-seat bench. The GPU measure and
  the vision projector wait for a Mellum window (Q-P2026-5 (a)).

## Outcome

Filled after the play — see `NOTES.md` in this folder.
