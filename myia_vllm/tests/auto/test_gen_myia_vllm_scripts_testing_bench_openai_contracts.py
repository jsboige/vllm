"""Unit tests of `myia_vllm/scripts/testing/bench_openai_contracts.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/bench_openai_contracts.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_bench_openai_contracts", SOURCE)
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


# scrub: 4 of 4 modified versions detected
def test_scrub_leaves_text_unchanged_when_secret_is_empty():
    assert mod.scrub("anything", "") == "anything"


def test_scrub_handles_empty_inputs_and_exact_match():
    assert mod.scrub("", "") == ""
    assert mod.scrub("", "x") == ""
    assert mod.scrub("x", "x") == "<key>"


# secret_of: 9 of 10 modified versions detected
def test_secret_of_ignores_non_string_authorization_values():
    assert mod.secret_of({"Authorization": 123}) == ""


def test_secret_of_ignores_non_authorization_headers():
    assert mod.secret_of({"Authorization": "Basic abc", "Cookie": "secret"}) == "abc"
