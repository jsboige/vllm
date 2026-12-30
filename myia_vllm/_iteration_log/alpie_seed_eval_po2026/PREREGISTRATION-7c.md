# Pre-registration 7c: two further seeds of the replay (44 and 45) — same arm, budget 75 min per seed, one launch

Registered at 2026-12-30T16:35Z, lane `myia-po-2026:vllm`, before any model call of these two seeds and before any record of them exists.

**Why.** Replay 7b (`PREREGISTRATION-7b.md`, amendments A1–A2) holds two readable passes of Alpie Seed 9B on the frozen 91-item bench: 82/91 and 87/91, M = 84.5/91, T = 11.0/15, two seeds five points apart on a ruler whose bars are 84.2 and 13.0. The common table of the fleet (`myia_vllm/docs/mini-models-leaderboard.md`, PR #1087) gives MiniCPM5-15B and Mellum 2.1 four seeds each and Alpie Seed two; its section 6 names seeds 44 and 45 as the open cell (dates 31/12 and 01/01). The user asked on 30/12 (`jsboige/vllm#1086`) that every benchmark be finished on every model considered. This registration adds two seeds to the same arm. Nothing is re-fitted: the two-seed verdict of 7b is recorded and stays the first reading.

## What is played

Two passes of the frozen bench, seeds **44** and **45**, in **one launch** of the runner, sequentially (44, then 45) on the same instance: 1 smoke, then seed 44, then seed 45. Launched in the cycle of the tir of 30/12 16:07Z (c219), in the background, the day before the plan's date for seed 44.

```powershell
& D:\Dev\vllm\.tmp\s6\bench1043-c219\bench91_alpie.ps1 -Seeds @(44,45) -BudgetMinutes 75 `
    -OutDir D:\Dev\vllm\.tmp\alpie91c -BenchDir D:\Dev\vllm\myia_vllm\scripts\testing\bench `
    -Wrap D:\Dev\vllm\.tmp\s6\bench1043-c219\bench91_wrap_v3c.py
```

The runner and the wrapper are the committed bytes (LF) of branch `po2026-vllm/alpie-bench91-20261229` (head `083adc4134`), read by `git show` into `.tmp/s6/bench1043-c219/`; the bench folder is `main`'s working tree at `15eb9ffd95`. Unchanged from 7b/A1: `--profile sense_fleet` (thinking on), `--max-tokens 8192`, `--niah-max-tokens 4096`, `--workers 4`, the second loopback instance `-ngl 99 -c 32768 -np 1 --jinja --host 127.0.0.1 --port 5031 -a alpie-seed-q4 --reasoning-format deepseek`, the smoke before the passes (one `qa` item through the same wrapper), the host guard of the runner, the pins below.

## Pins, re-verified at 2026-12-30T16:31:26Z (`.tmp/s6/prereg7c-pins-c219.out`)

| object | size | sha256 |
| --- | --- | --- |
| Alpie Seed GGUF `C:\Production\vllm-po2026\alpie-seed\alpie_seed-text-q4_k_m.gguf` | 5 629 111 232 bytes | `6395c97dd47c072f1d593e5ebed41002677d7acffff9962ebf4ffc27f5083cd7` |
| bench v3c `mech_bench_v3c_20261203.py` (working tree, byte-exact by attribute) | 74 287 bytes | `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` |
| wrapper `scripts/bench91_wrap_v3c.py` (committed bytes of the branch) | 1 164 bytes | `2b47a01638ea5acffa1d43ff910451af00d9fd4e6d89fda60269c89fb56d494c` |
| runner `scripts/bench91_alpie.ps1` (committed bytes of the branch) | 6 407 bytes | `8426c155b55bd8017b5cd1726542a3d5246f34ad8153be77be2dc86ff96c3aea` |

`llama-server.exe` build 13526 (commit `d2413cefa`, `1.2.0-dev`) under `C:\Production\vllm-po2026\alpie-seed\llama-b13526-cuda\`, as in pre-registration 7. A size or sha256 mismatch stops the pass before any call.

## Preconditions, read at 2026-12-30T16:29:58Z (`.tmp/s6/precond-c219.out`)

Port 5031 free (0 listener). Trial service `:5027` up (pid 8432, started 01:26:43Z, `/health` 200). Commit charge 73.29 %, RAM free 13.80 GiB (total 63.77). GPU 7 208 MiB used / 8 966 free, util 4 %, 28.44 °C. The runner re-reads commit and RAM before each seed (guard: commit < 96 % and ≥ 1.5 GiB free). The preconditions are read again just before the launch; if one fails, the launch is postponed to the next cycle and said on the dashboard.

## Windows

- One launch per cycle, never two at once; the launch belongs to the cycle of the tir of 30/12 16:07Z (c219).
- If the launch does not open (no `/health` 200 within 240 s, port busy, host guard, incident on the seat) the two seeds shift whole to the next cycle and the dashboard says so.
- **Dated end**: played at the latest in the cycle of the tir of 01/01 03:37Z (the tir of 01/01 03:37Z UTC, jitter ≤ 30 min: 04:07Z at the latest). After that, 7c stops « not played » and M and T stay those of 7b.
- A seed stopped by its budget or by a failure is not replayed: no second launch in the cycle, no retry.

## Limits written in advance

- Calls: per launch 1 smoke + 2 × 91 = **183 local calls** to the 9B model on this seat. No external model API, no hub call, no judge model, no call to the prod engine.
- Downloads: none. No new build, no other quant, no other model.
- Time: ≤ 75 min per seed by the bench's own budget (expected ≈ 41 min each, measured on seeds 42 and 43).
- Disk: three result files per seed under `.tmp/alpie91c/` (git-ignored), under 250 KiB each, plus server logs.
- Not touched: the trial service on `:5027` (read only), the Mellum container (stopped), any other port, the frozen bench.

## Stop conditions

Those of 7b and A1: no `/health` 200 within 240 s → « window not opened »; host guard → the seed is not played; the trial service stops answering → the runner's instance is stopped at once, the service is relaunched, the pass is « stopped ». Plus: a seed reaching the 75-min budget is « not readable », no retry.

## Reading rule

- Per pass: ok/91, by section, truncated, skipped, failed calls, wall, completion tokens (bench convention: all completion tokens of the pass ÷ passed items).
- A pass is « readable » under the rule of 7b/A1: no failed call, no `skipped_budget` record, fewer than five skipped items. A truncated item is reported and lowers the quotient like a failed item.
- **M4, T4**: mean of the readable passes among 42, 43, 44, 45 of ok/91, and mean of their `tools` scores. One seed of 7c unreadable → M4 and T4 over three seeds, said as such; both unreadable → M and T stay those of 7b.
- Categories, unchanged bars (that of pre-registration 7): M ≥ 84.2 and T ≥ 13 → « clears po-2025's re-opening bar on the common ruler, at the level of MiniCPM5 and Mellum »; M ≥ 84.2 and T < 13 → « clears on text, not on tools »; 80 ≤ M < 84.2 → « below both references on the same ruler »; M < 80 → « far below both references on the same ruler ».
- **Both readings are reported**: the two-seed verdict of 7b (M 84.5, T 11.0 → « clears on text, not on tools ») stays the first reading; the four-seed reading M4, T4 is the one the common table carries, with both shown.
- Spread, descriptive and without threshold: minimum, maximum and standard deviation of the four passes' ok/91 — five points separated the first two.
- Pair readings, descriptive: `bench_headroom.py --mode pair` of each new seed against the four MiniCPM5 and four Mellum passes of `minicpm5_eval_po2026/passes_20261206/`; `--mode self` over the four Alpie passes.
- Token cost, descriptive: completion tokens per passed item against the same quotient of the references, pass by pass (eight reference passes of 06/12, 540–855 per pass, mean 712; Alpie Seed s42 2 190, s43 1 989, two-pass mean 2 090). The figure of a model in the common table is the mean of its per-pass quotients.
- A measure not obtained is « not measured » and never counts as passing. The result goes to `NOTES.md`, to `jsboige/vllm` #583 and to the seat's dashboard. **This pass decides no adoption**: the trial on `:5027` ends on 02/01 at 09:33:44Z, and what follows it is a question to the user on the registry.

## Not measured here

Thinking off (the trial service's default), more than one call in flight, the 131 K context, the vision tower, behaviour over hours, token efficiency on real `nb_coder` grains, any other candidate.
