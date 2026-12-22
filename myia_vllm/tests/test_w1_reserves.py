"""Regression tests of `scripts/adoption/bg_workflows/w1_reserves.py`."""

import importlib.util
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts/adoption/bg_workflows/w1_reserves.py"


def load():
    sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("w1_reserves", SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


w1 = load()


def test_a_short_code_does_not_shift_the_pairing():
    assert w1.quoted_tokens("rename `id` to `user_id` and `x` and `account`") == ["user_id", "account"]


def test_length_bounds_order_and_duplicates():
    body = "`abc` `%s` `%s` `abc` `` `zz`" % ("a" * 80, "b" * 81)
    assert w1.quoted_tokens(body) == ["abc", "a" * 80]
    assert w1.quoted_tokens("`aaa` `bbb` `ccc`", limit=2) == ["aaa", "bbb"]


def test_an_extension_that_only_starts_like_a_known_one_is_not_a_file():
    assert w1.file_refs("ledger.jsonl, readme.txtx, page.shtml") == []
    assert w1.file_refs("see a/b.json, c.yml:42 and d.py.") == ["a/b.json", "c.yml", "d.py"]
