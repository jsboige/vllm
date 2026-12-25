#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Key order of the `diff` contract.

The keys used to come out of a `set`, so the prompt sent for one same request
changed from one process to the next (string hashing is randomised). Document
order fixed that but measured worse on real changes (refusals out of 124, five
replays: 19.4 against 14.4 for the set order). The order is now the one of the
sha256 of each key name: fixed, and unrelated to how the document groups keys.

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_diff_order.py -v
"""
import json
import tempfile

from test_voltron_extract_spec import load_module


def test_diff_keys_come_in_the_order_of_their_digest():
    mod = load_module(tempfile.mkdtemp(prefix="vhs_"))
    a = {f"k{i:02d}": i for i in (7, 3, 11, 1, 9, 5, 2, 8)}
    b = {"new_z": 1, "new_a": 2, **{k: v + 1 for k, v in a.items()}, "k11": 11}
    # written out: sha256 of the names, smallest first; k11 is unchanged
    expected = ["k09", "k08", "k02", "new_a", "k03", "k07", "k01", "k05", "new_z"]
    assert list(mod.top_diff(a, b)) == expected
    # the order the two documents list their keys in plays no part
    assert list(mod.top_diff(dict(reversed(list(a.items()))),
                             dict(reversed(list(b.items()))))) == expected
    prompt = mod.build_contract({"type": "diff", "a": json.dumps(a),
                                 "b": json.dumps(b)})[1]
    cited = [line.split()[1] for line in prompt.splitlines() if line.startswith("- ")]
    assert cited == expected
