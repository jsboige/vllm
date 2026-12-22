"""Unit tests of `myia_vllm/scripts/testing/capability_bench/compare.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import math
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/capability_bench/compare.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_compare", SOURCE)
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


# mcnemar_exact: 11 of 12 modified versions detected
def test_mcnemar_exact_empty_input():
    assert mod.mcnemar_exact(0, 0) == 1.0


def test_mcnemar_exact_matches_manual_binomial_calculation():
    # n=8, k=2: (C(8,0)+C(8,1)+C(8,2))/256*2 = 37/256*2
    assert mod.mcnemar_exact(5, 3) == 0.7265625


# stats_single: 21 of 21 modified versions detected
@pytest.fixture
def empty_records():
    return {}


def test_stats_single_empty_records(empty_records):
    assert mod.stats_single(empty_records) == {
        "n": 0,
        "ok": 0,
        "acc": 0.0,
        "lo": 0.0,
        "hi": 0.0,
        "trunc": 0,
        "med_ctok": 0,
    }


def test_stats_single_single_record():
    records = {"one": {"ok": True, "finish_reason": "length", "completion_tokens": 10}}
    assert mod.stats_single(records) == {
        "n": 1,
        "ok": 1,
        "acc": 1.0,
        "lo": 0.20654329147389294,
        "hi": 1.0,
        "trunc": 1,
        "med_ctok": 10,
    }


def test_stats_single_counts_ok_and_truncation():
    records = {
        "a": {"ok": True, "finish_reason": "length", "completion_tokens": 2},
        "b": {"ok": False, "finish_reason": "length", "completion_tokens": 4},
        "c": {"ok": True, "finish_reason": "stop", "completion_tokens": 1},
        "d": {"ok": False, "finish_reason": "stop", "completion_tokens": 8},
    }
    assert mod.stats_single(records) == {
        "n": 4,
        "ok": 2,
        "acc": 0.5,
        "lo": 0.15003570882017148,
        "hi": 0.8499642911798285,
        "trunc": 2,
        "med_ctok": 4,
    }


# wilson: 29 of 29 modified versions detected
def test_wilson_empty_sample():
    assert mod.wilson(0, 0) == (0.0, 0.0, 0.0)


def test_wilson_center_and_half_width_match_manual_formula():
    k, n, z = 3, 10, 2.0
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    assert mod.wilson(k, n, z) == pytest.approx(
        (p, max(0.0, center - half), min(1.0, center + half))
    )
