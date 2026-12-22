"""Unit tests of `myia_vllm/scripts/testing/quality_bench_po2025.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/quality_bench_po2025.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_quality_bench_po2025", SOURCE)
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


# extract_json: 5 of 5 modified versions detected
def test_extract_json_returns_parsed_json_from_wrapped_text():
    s = 'prefix {"a": 1} suffix'
    assert mod.extract_json(s) == {"a": 1}


def test_extract_json_accepts_minified_json():
    s = '{"a":1,"b":[1,2],"c":{"d":null}}'
    assert mod.extract_json(s) == {"a": 1, "b": [1, 2], "c": {"d": None}}


# first_int: 5 of 5 modified versions detected
def test_first_int_empty_or_none_returns_none():
    assert mod.first_int("") is None
    assert mod.first_int(None) is None


def test_first_int_first_number_in_string_is_returned():
    assert mod.first_int("version 3.14") == 3
    assert mod.first_int("no number here") is None
    assert mod.first_int("12 and 99") == 12
