"""Unit tests of `myia_vllm/scripts/monitoring/gateway_probe.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/monitoring/gateway_probe.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_gateway_probe", SOURCE)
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


# result_text: 5 of 5 modified versions detected
def test_result_text_returns_empty_string_for_non_dict():
    assert mod.result_text(42) == ""
    assert mod.result_text(None) == ""


def test_result_text_concatenates_only_text_of_dict_items():
    result = {
        "content": [
            {"text": "abc"},
            {"other": "ignored"},
            "ignored",
            None,
            12,
            {"text": "def"},
            {"text": ""},
        ]
    }
    assert mod.result_text(result) == "abcdef"
