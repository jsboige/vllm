"""Unit tests of `myia_vllm/qwen3_benchmark/benchmarks/rescore_gsm8k.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../qwen3_benchmark/benchmarks/rescore_gsm8k.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_rescore_gsm8k", SOURCE)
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


# extract_v2: 27 of 40 modified versions detected
@pytest.mark.parametrize(
    "text,expected",
    [
        ("#### 12", "12"),
        ("#### 12.5", "12.5"),
        ("#### 1,000", "1000"),
        ("#### 12", "12"),
        ("#### 12", "12"),
        ("#### 12", "12"),
        ("No #### here", ""),
    ],
)
def test_extract_v2_hash_header_pattern(text, expected):
    assert mod.extract_v2(text) == expected


def test_extract_v2_hash_header_pattern_r1():
    assert mod.extract_v2("The answer is ####42.") == "42"


def test_extract_v2_bolded_answer_pattern():
    assert mod.extract_v2("**Answer:** the result is **42**") == "42"


def test_extract_v2_boxed_pattern_comma():
    assert mod.extract_v2(r"\boxed{1,234}") == "1234"


def test_extract_v2_bolded_answer_dollar_pattern_r2():
    assert mod.extract_v2("**Answer:** The answer is $1,234") == "1234"


def test_extract_v2_pattern_priority_bolded_answer_comma():
    assert mod.extract_v2("**Answer:** $1,234") == "1234"


def test_extract_v2_pattern_priority_last_bolded_comma():
    assert mod.extract_v2("The result is 1. **1,234**") == "1234"
