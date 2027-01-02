# Paired mechanical bench: v3b (frozen) and v3c (one-line fix)

Ninety-one items with an executable or an exact-match oracle, frozen by the seat `myia-po-2025:vllm` (SenseNova-Loop-9B served on `:5003`): `code` 30 (tests run in an isolated subprocess), `tools` 15 (simulated tools, several turns), `fr` 15, `qa` 20, `niah` 11 (4K/12K/24K), and `perf` (three loads, N=1/4/8). The decision rule against an incumbent is in the docstring of each file.

| file | sha256 | lines |
|---|---|---|
| `mech_bench_v3b_20261203.py` | `5f165ea4f5f06df3e04d6403aac8a4d80c8bd86684047448791e4132de5bdc1c` | 1349 |
| `mech_bench_v3c_20261203.py` | `21c1a2ad6178c170a8ed4ea6de3f1d75758ab3afa8dd2ff97e27123367c6c162` | 1349 |

**The only difference between the two is line 1323**: the per-item print line, which raised `KeyError: 'seconds'` on the first record skipped for budget (exit 1, no summary line, the following sections never played).

```python
-  print(name, rec['id'], rec.get('ok'), rec['seconds'], rec.get('finish'), rec.get('detail', rec.get('error')), flush=True)
+  print(name, rec['id'], rec.get('ok'), rec.get('seconds'), rec.get('finish'), rec.get('detail', rec.get('error')), flush=True)
```

`v3b` is the bench as it stands on the seat, the file another lane pinned on 29 Dec 2026 (same fingerprint). It lived only in a scratch folder of the seat, so it was not a reference: both files are versioned here, with their fingerprints.

## Use

```bash
python -I myia_vllm/scripts/testing/bench/mech_bench_v3c_20261203.py \
    --profile <profile> --seed <seed> --budget-minutes 75 --out <pass.jsonl>
```

The engine is read from `BENCH_HTTP_URL` (default `http://127.0.0.1:5023/v1/chat/completions`). For an authenticated engine, `BENCH_API_KEY_ENV` names the variable of `myia_vllm/.env` that holds the bearer: the key is never passed on the command line.

**Where that file is looked up (measured 2027-01-02, no call): two levels above the bench file.** The bench reads `<two levels up>/myia_vllm/.env`. Run from this folder, it looks for `scripts/testing/myia_vllm/.env`, which does not exist: `auth_headers()` raises `FileNotFoundError` and every item is recorded with an error. For an authenticated engine, run a byte-identical copy of the file (same sha256, checked by `bench91_wrap_v3c.py`) placed directly under a folder of the clone's root — the seat's `.tmp/` — as `h8_trio_live.py` does (`myia_vllm/_iteration_log/mini_bench91_po2025/scripts/`). The bench is not edited: its identity is its fingerprint.

The output of a pass is JSONL: one `meta` line (profile, served name, sampling, chat-template arguments, seed, ceilings), one line per item (`id`, `section`, `profile`, `ok`, `finish`, `completion_tokens`, `prompt_tokens`, `seconds`, …, and the first 4 000 characters of the model's answer), then one `summary` line. **A pass file therefore holds model text: it stays in a seat's scratch.** What is versioned is its export by `bench_pass_export.py` (`myia_vllm/scripts/testing/`): a header, the verdicts and counts, no model text. A reader needs only `id`, `section` and `ok is True`. A record with `ok: null` is neither a pass nor a fail: the item was skipped for budget, truncated, or its call failed.

## Two things to know

- **`--selftest` exits 1 on both files.** The `qa_good` fixture of the self-test still carries the answer `2` for `q07`, while the oracle (corrected on 5 Dec) expects `1`: a sister of Pierre has one sister. The oracle is right (`1` accepted, `2` and `3` refused); the fixture of the self-test is stale. It is not corrected here, so that `v3c` differs from `v3b` by exactly one line. A pass does not read the self-test.
- **`.gitattributes`: `*.py -text` in this folder.** The identity of the instrument is its sha256: no line-ending conversion, on any platform, so that the fingerprint survives a clone.
