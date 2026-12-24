#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Key order of the `diff` contract.

The keys used to come out of a `set`, so the prompt sent for one same request
changed from one process to the next (string hashing is randomised).

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_diff_order.py -v
"""
import json
import tempfile

from test_voltron_extract_spec import load_module


def test_diff_keys_follow_a_then_the_new_keys_of_b():
    mod = load_module(tempfile.mkdtemp(prefix="vhs_"))
    a = {f"k{i:02d}": i for i in (7, 3, 11, 1, 9, 5, 2, 8)}
    b = {"new_z": 1, "new_a": 2, **{k: v + 1 for k, v in a.items()}, "k11": 11}
    expected = ["k07", "k03", "k01", "k09", "k05", "k02", "k08", "new_z", "new_a"]
    assert list(mod.top_diff(a, b)) == expected
    prompt = mod.build_contract({"type": "diff", "a": json.dumps(a),
                                 "b": json.dumps(b)})[1]
    cited = [line.split()[1] for line in prompt.splitlines() if line.startswith("- ")]
    assert cited == expected
