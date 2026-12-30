# Replay 7c (30/12) — Alpie Seed on the frozen bench v3c, seeds 44 and 45: COMPLETE, 84/91 and 85/91 — verdict at four seeds: « clears on text, not on tools »

Pre-registration 7c (`PREREGISTRATION-7c.md` in the parent folder, commit `02d314fb13`,
pushed 30/12 16:37Z, before the launch) played the two remaining seeds in one launch on
30/12 16:39Z → 18:01Z: second loopback llama-server `127.0.0.1:5031` (pid 40416, 1 slot,
32 768 tokens), bench `mech_bench_v3c_20261203.py` through `bench91_wrap_v3c.py`, profile
`sense_fleet`, seeds 44 then 45, `--budget-minutes 75` each. Smoke `q01` ok (555 tokens, 7.5
s). With both instances on the card: 13 419 of 16 174 MiB used at ready. The trial service
`:5027` was not touched: it answered at the cycle's first reading (16:11:10Z, before the
launch) and after the launch (18:11Z) it still listens under pid 8432 (`llama-server`), 401
without key; nothing listens on `:5031`; GPU back to 7 177 / 8 997 MiB used / free right
after the stop, 7 189 / 8 985 at that reading). **This pass decides no adoption.**

## Outcome of the two passes

Both passes are **readable** (91 records, 0 skipped, 0 failed call, a summary line, exit 0
for each seed).

| file | seed | ok | code | tools | fr | qa | niah | truncated | skipped | wall | completion tokens |
| --- | :--: | :--: | :--: | :--: | :--: | :--: | :--: | --- | :--: | --- | --- |
| `alpie-7c-s44.jsonl` | 44 | **84** | 26/30 | 12/15 | 15/15 | 20/20 | 11/11 | 3 | 0 | 39.2 min | 172 365 |
| `alpie-7c-s45.jsonl` | 45 | **85** | 27/30 | 12/15 | 15/15 | 20/20 | 11/11 | 1 | 0 | 41.8 min | 183 418 |

- Not passed, 7 items, seed 44: `c05` (code, cut by the engine at 8 192 tokens, 8 192
  completion tokens); `c22` (code, failed: is_valid_date("2024-4-01") == False, 4 593
  completion tokens); `c26` (code, cut by the engine at 8 192 tokens, 8 192 completion
  tokens); `c30` (code, cut by the engine at 8 192 tokens, 8 192 completion tokens); `t09`
  (tools, failed: marseille then nice, no toulon, + 14 and 20 |
  calls=get_weather,get_weather, 166 completion tokens); `t12` (tools, failed: 2 weather +
  8+11 + 19 | calls=get_weather,get_weather,calculator, 218 completion tokens); `t13`
  (tools, failed: lookup + reports missing | calls=lookup, 134 completion tokens).
- Not passed, 6 items, seed 45: `c05` (code, failed: count_vowels("AOÛT") == 3, 5 817
  completion tokens); `c22` (code, failed: is_valid_date("2024-4-01") == False, 3 932
  completion tokens); `c29` (code, cut by the engine at 8 192 tokens, 8 192 completion
  tokens); `t10` (tools, failed: gamma then 36/4 + 9 | calls=lookup,calculator, 187
  completion tokens); `t12` (tools, failed: 2 weather + 8+11 + 19 |
  calls=get_weather,get_weather,calculator, 248 completion tokens); `t13` (tools, failed:
  lookup + reports missing | calls=lookup, 212 completion tokens).
- **Verdict under the registered rule**: both passes readable. At four seeds M = (82 + 87 +
  84 + 85)/four = **84.5/91** (92.9 %), T = (9 + 13 + 12 + 12)/four = **11.5/15**. M ≥ 84.2
  and T < 13 → **« clears on text, not on tools »**.
- **First reading (replay 7b, seeds 42 and 43), kept as the first reading**: M = 84.5/91, T
  = 11.0/15 → « clears on text, not on tools ». Both readings go to `jsboige/vllm` #583.
  **This pass decides no adoption.**
- **Spread, descriptive (no threshold)**: ok/91 of the four readable passes (seeds 42, 43,
  44, 45) = [82, 87, 84, 85]; min 82, max 87, range 5, mean 84.5, sample standard deviation
  2.08.
- **Items over the four passes**: union 89/91; 76 always pass; never pass 2 (`c22`, `t12`);
  flaky 13 (`c05` in 2 of 4, `c19` in 3 of 4, `c26` in 3 of 4, `c29` in 3 of 4, `c30` in 3
  of 4, `f07` in 3 of 4, `f15` in 3 of 4, `t05` in 2 of 4, `t09` in 2 of 4, `t10` in 2 of 4,
  `t11` in 3 of 4, `t13` in 2 of 4, `t15` in 3 of 4).
- **Pair readings, seed 44 first** (`bench_headroom.py --mode pair`, no threshold): against
  the four MiniCPM5 passes, union 90–91/91, intersection 78–80; against the four Mellum
  passes, union 88–90/91, intersection 77–79; against the two Alpie passes of 7b, union
  88–89/91, intersection 78–82. Alpie s44 alone passes 4–6 items per MiniCPM5 pair (`f08` in
  4 of 4, `t05` in 4 of 4, `c19` in 3 of 4, `c27` in 2 of 4, `f09` in 2 of 4, `f14` in 2 of
  4, `f07` in 1 of 4, `f12` in 1 of 4, `t08` in 1 of 4); MiniCPM5 alone passes 6–7 per pair
  (`c05` in 4 of 4, `c22` in 4 of 4, `c30` in 4 of 4, `t09` in 4 of 4, `t12` in 4 of 4,
  `t13` in 4 of 4, `c26` in 3 of 4); both fail in the four pairs: none. Against Mellum:
  Alpie s44 alone 5–7 items per pair (`f15` in 4 of 4, `t05` in 4 of 4, `f08` in 3 of 4,
  `n10` in 2 of 4, `t15` in 2 of 4, `c08` in 1 of 4, `f01` in 1 of 4, `f09` in 1 of 4, `f11`
  in 1 of 4, `n02` in 1 of 4, `q07` in 1 of 4, `t14` in 1 of 4); Mellum alone 4–6 per pair
  (`c22` in 4 of 4, `c26` in 4 of 4, `c30` in 4 of 4, `c05` in 3 of 4, `t09` in 2 of 4,
  `t12` in 2 of 4, `t13` in 1 of 4); both fail in the four pairs: none.
- **Pair readings, seed 45 first** (`bench_headroom.py --mode pair`, no threshold): against
  the four MiniCPM5 passes, union 91/91, intersection 79–80; against the four Mellum passes,
  union 89–90/91, intersection 78–80; against the two Alpie passes of 7b, union 88–89/91,
  intersection 79–83. Alpie s45 alone passes 5–6 items per MiniCPM5 pair (`f08` in 4 of 4,
  `t05` in 4 of 4, `c19` in 3 of 4, `c27` in 2 of 4, `f09` in 2 of 4, `f14` in 2 of 4, `c26`
  in 1 of 4, `f07` in 1 of 4, `f12` in 1 of 4, `t08` in 1 of 4); MiniCPM5 alone passes 6 per
  pair (`c05` in 4 of 4, `c22` in 4 of 4, `c29` in 4 of 4, `t10` in 4 of 4, `t12` in 4 of 4,
  `t13` in 4 of 4); both fail in the four pairs: none. Against Mellum: Alpie s45 alone 5–7
  items per pair (`f15` in 4 of 4, `t05` in 4 of 4, `f08` in 3 of 4, `n10` in 2 of 4, `t09`
  in 2 of 4, `t15` in 2 of 4, `c08` in 1 of 4, `f01` in 1 of 4, `f09` in 1 of 4, `f11` in 1
  of 4, `n02` in 1 of 4, `q07` in 1 of 4, `t14` in 1 of 4); Mellum alone 4–5 per pair (`c22`
  in 4 of 4, `c29` in 4 of 4, `t10` in 4 of 4, `c05` in 3 of 4, `t12` in 2 of 4, `t13` in 1
  of 4); both fail in the four pairs: none.
- **Self reading over the four Alpie passes** (`--mode self`, 91 items): k=1 89/91, k=2
  89/91, k=3 84/91, k=4 76/91; always pass 76, never pass 2 (`c22`, `t12`), flaky 13 (`c05`
  in 2 of 4, `c19` in 3 of 4, `c26` in 3 of 4, `c29` in 3 of 4, `c30` in 3 of 4, `f07` in 3
  of 4, `f15` in 3 of 4, `t05` in 2 of 4, `t09` in 2 of 4, `t10` in 2 of 4, `t11` in 3 of 4,
  `t13` in 2 of 4, `t15` in 3 of 4).
- **Token cost, descriptive**: 2 052 on seed 44 (172 365 ÷ 84) and 2 158 on seed 45 (183 418
  ÷ 85) completion tokens per passed item; the four passes give 2 097 on average against
  540–855 for the eight 06/12 reference passes (mean 712): ×2.9 at 84.5 items passed on
  average for Alpie Seed, 84.6 for the references. By section, per item (seed 44 / seed 45):
  `code` 3 548 / 3 728 (references 654–1 472), `tools` 185 / 183 (references 243–541), `fr`
  2 463 / 2 878 (references 812–1 895), `qa` 835 / 746 (references 164–272), `niah` 864 /
  975 (references 67–679).
- **Host during the launch** (one reading per minute, 2026-12-30T17:45:52Z →
  2026-12-30T18:00:59Z, 16 readings; the first 66 minutes of the launch, 16:39Z → 17:45Z,
  are not sampled): RAM available 2,09–4,01 GiB, commit 85,03–86,32 % of the limit, GPU used
  13 410–13 454 MiB with both instances on the card; before the launch (16:13:03): 14,60 GiB
  available, commit 74,04 %.

Section scores, descriptive (mean and range of ok counts):

| section | Alpie Seed (four readable passes, seeds 42, 43, 44, 45) | MiniCPM5 (4 passes of 06/12) | Mellum (4 passes of 06/12) |
| --- | --- | --- | --- |
| code /30 | 27.5 (26–29) | 28.5 (28–29) | 29.5 (28–30) |
| tools /15 | 11.5 (9–13) | 13.75 (13–14) | 11.5 (11–12) |
| French /15 | 14.5 (14–15) | 12.5 (12–13) | 12.5 (12–13) |
| question answering /20 | 20 (20) | 20 (20) | 19.75 (19–20) |
| long context /11 | 11 (11) | 11 (11) | 10.25 (9–11) |

Exported with `bench_pass_export.py` (verdicts only, no model text; the full passes stay in
the lane's scratch, `.tmp/alpie91c/`, git-ignored). Full reading: `../NOTES.md`, section
« Replay 7c, seeds 44 and 45 ».
