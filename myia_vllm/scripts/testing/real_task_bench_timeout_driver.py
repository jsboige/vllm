#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Seat real-task bench with a longer HTTP client timeout, the bench script left unmodified.

`real_task_bench.py` calls the model with a fixed client timeout of 120 s. On a CPU-only arm that limit
ended two calls of pass 1 (po-2026, 2026-12-20) before the model had answered. This driver loads the
bench script as a module, replaces its `chat` by a wrapper that forces the timeout given on the command
line, then runs the bench's `main()` with the remaining arguments. Pack, oracles, regime, result file:
all the bench script's. The first line printed carries the effective timeout and the bench script's
sha256, so a run log keeps the proof of what was run.

Usage (arguments after --timeout-s are those of the bench script):
    python -I myia_vllm/scripts/testing/real_task_bench_timeout_driver.py --timeout-s 900 \
        --url http://127.0.0.1:5031 --model <model> --label <label> \
        --pack myia_vllm/scripts/testing/corpus/real_tasks_pack.json \
        --thinking off --max-tokens 400 --strip-thinking
"""
import argparse
import hashlib
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.join(HERE, "real_task_bench.py")
MIN_S, MAX_S = 121, 3600


def main():
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--timeout-s", type=int, required=True)
    ns, rest = ap.parse_known_args()
    if not MIN_S <= ns.timeout_s <= MAX_S:
        raise SystemExit(f"--timeout-s : attendu entre {MIN_S} et {MAX_S}")
    with open(BENCH, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    spec = importlib.util.spec_from_file_location("real_task_bench", BENCH)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    original = bench.chat

    def chat(url, model, prompt, timeout=120, **kwargs):
        return original(url, model, prompt, timeout=ns.timeout_s, **kwargs)

    bench.chat = chat
    print(f"[driver] client timeout = {ns.timeout_s} s (bench default {original.__defaults__[0]} s) ; "
          f"bench sha256 = {digest}", flush=True)
    sys.argv = [BENCH] + rest
    return bench.main()


if __name__ == "__main__":
    sys.exit(main() or 0)
