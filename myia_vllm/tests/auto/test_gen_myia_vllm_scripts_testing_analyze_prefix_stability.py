"""Unit tests of `myia_vllm/scripts/testing/analyze_prefix_stability.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/analyze_prefix_stability.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_analyze_prefix_stability", SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load()


@pytest.fixture(autouse=True)
def _module_as_loaded():
    """What a test replaces in the module does not outlive the test."""
    before = dict(vars(mod))
    yield
    vars(mod).clear()
    vars(mod).update(before)


# common_prefix_len: 7 of 7 modified versions detected
@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ("", "", 0),
        ("", "abc", 0),
        ("abc", "", 0),
        ("abc", "abc", 3),
        ("abc", "abd", 2),
        ("abc", "ab", 2),
        ("abc", "abcd", 3),
        ("abc", "xbc", 0),
        ("abc", "abXc", 2),
        ("hello", "hello world", 5),
        ("abc", "abcx", 3),
        ("abcd", "abc", 3),
        ("a", "a", 1),
        ("a", "b", 0),
    ],
)
def test_common_prefix_len_matches_expected(a, b, expected):
    assert mod.common_prefix_len(a, b) == expected
