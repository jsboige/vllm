"""Unit tests of `myia_vllm/scripts/testing/capability_bench/run_tools.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/capability_bench/run_tools.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_run_tools", SOURCE)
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


# load_done: 4 of 4 modified versions detected
@pytest.fixture
def out_file(tmp_path):
    return tmp_path / "out.jsonl"


def test_load_done_missing_file_returns_empty(out_file):
    assert mod.load_done(out_file) == {}


def test_load_done_accepts_utf8_text(out_file):
    out_file.write_text(
        '{"id": "\\u00e9", "v": "\\u00fc"}\n',
        encoding="utf-8",
    )
    assert mod.load_done(out_file) == {"\u00e9": {"id": "\u00e9", "v": "\u00fc"}}


# score_call: 25 of 28 modified versions detected
@pytest.fixture
def calls():
    return [{"name": "search", "args": {"query": "alpha beta"}}]


def test_score_call_any_returns_true_regardless_of_calls(calls):
    expect = {"name": "any"}
    assert mod.score_call(expect, [], "no call") is True
    assert mod.score_call(expect, [{"name": "other", "args": {}}], "call") is True


def test_score_call_specific_arg_substring_match_is_true(calls):
    expect = {"name": "search", "required_args": {"query": "beta"}}
    assert mod.score_call(expect, calls, "response") is True


def test_score_call_specific_missing_required_arg_is_false(calls):
    calls2 = [{"name": "search", "args": {"query": "alpha beta"}}]
    expect = {"name": "search", "required_args": {"query": "beta", "limit": "1"}}
    assert mod.score_call(expect, calls2, "response") is False


def test_score_call_specific_bad_value_falls_through_to_other_call_false():
    expect = {"name": "get_weather", "required_args": {"location": "Paris"}}
    calls = [
        {"name": "get_weather", "args": {"location": "Lyon"}},
        {"name": "get_weather", "args": {"location": "Berlin"}},
    ]
    assert mod.score_call(expect, calls, "Paris is nice") is False


def test_score_call_none_with_empty_calls_is_true():
    expect = {"name": "none"}
    assert mod.score_call(expect, [], "no tool needed") is True
