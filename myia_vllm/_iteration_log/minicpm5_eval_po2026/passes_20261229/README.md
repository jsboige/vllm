# Pass 8 (29/12) — MiniCPM5-15B-A2.5B JuskoDynamic Q3_K_M on the versioned 91-item bench

Pre-registration: `../PREREGISTRATION-8-juskodynamic.md` (commit `32a8a1c891`) and its
amendment A1. Decision of record: jsboige/vllm#583 comment `8175203540`. Weights
`jackjusko/MiniCPM5-15B-A2.5B-JuskoDynamic-GGUF` revision `0ad2eec8…`, file
`JuskoDynamic-MiniCPM5-15B-A2.5B-Q3_K_M.gguf` (6 299 670 560 bytes, sha256 `b682f7d8…`).
Engine `llama-server` b13526 (`d2413cefa`), **no drafter**; second loopback instance `:5031`
(pid 45324, one slot, 32 768 tokens); bench `mech_bench_v3c_20261203.py` through
`bench91_wrap_v3c.py`; profile `sense_fleet`, `max_tokens` 8192. Played 29/12 10:15:41Z →
10:39:06Z in one launch (two seeds back to back), while the trial service `:5027` stayed up
(« fits »: both resident, 14 205 / 16 174 MiB used at ready).

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `minicpm5-jusko-q3km-s42.jsonl` | 42 | 84/91 | 30/30 | 11/15 | 13/15 | 19/20 | 11/11 | 1 (`t10`) | 0 | 11.2 min | 71 225 |
| `minicpm5-jusko-q3km-s43.jsonl` | 43 | 85/91 | 29/30 | 13/15 | 12/15 | 20/20 | 11/11 | 0 | 0 | 12.1 min | 84 765 |

**Verdict, rule of pre-registration 8 (two seeds)**: both passes readable, Q = (84 + 85)/2 =
**84.5/91**, T = (11 + 13)/2 = **12.0/15** (reference A — official Q4_K_M with the DSpark
drafter: 85.5 and 13.5). Q ≥ 84.0 holds, T ≥ 12.5 does not → **« below the Q4_K_M »**, and
Q ≥ 83.5, T ≥ 11.5 → **« within the attribution bound »** (drop of 1.0 item on Q and 1.5 on T;
the quant is not blamed — quant, build and drafter differ from reference A at once). Seeds 44
and 45, with the service pass, are due in the next window (amendment A1). **No adoption
follows.** Token cost: 848 and 997 completion tokens per passed item (mean 922.5), ×1.30 the
mean of the eight reference passes and ×1.08 reference A. Pair and self readings:
`../NOTES.md`, section « Pass 8 ». The service pass of this launch is « not measured »: a URL
bug in this lane's runner sent every call to `/v1/v1/chat/completions` (404) — see amendment
A1; nothing is concluded about MiniCPM5 on the 40-task pass.

Exported with `bench_pass_export.py` (verdicts only, no model text; `--mode gate` does not
apply to these files). The full passes stay in the lane's scratch, `.tmp/minicpm5-jusko-q3km/`.
