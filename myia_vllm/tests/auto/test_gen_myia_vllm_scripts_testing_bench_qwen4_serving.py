"""Unit tests of `myia_vllm/scripts/testing/bench_qwen4_serving.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/bench_qwen4_serving.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_bench_qwen4_serving", SOURCE)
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


# cached_tokens: 5 of 5 modified versions detected
@pytest.mark.parametrize(
    ("usage", "expected"),
    [
        ({"prompt_tokens_details": {"cached_tokens": 10}}, 10),
        ({"prompt_tokens_details": {}}, None),
        ({"prompt_tokens_details": None}, None),
        ({}, None),
        (None, None),
        ({"prompt_tokens_details": {"other": 5}}, None),
        ({"cached_tokens": 7}, None),
        ([], None),
    ],
)
def test_cached_tokens_retrieves_nested_value(usage, expected):
    assert mod.cached_tokens(usage) == expected


def test_cached_tokens_handles_falsy_cached_value():
    assert mod.cached_tokens({"prompt_tokens_details": {"cached_tokens": 0}}) == 0


# load_key: 9 of 13 modified versions detected
def write_env(tmp_path, text):
    env_file = tmp_path / "env"
    env_file.write_text(text, encoding="utf-8")
    return env_file


def test_load_key_handles_empty_lines(tmp_path):
    env_file = write_env(tmp_path, "\n\n")
    with pytest.raises(KeyError, match="VLLM_API_KEY_MEDIUM"):
        mod.load_key(str(env_file))


def test_load_key_parses_double_quoted_value_with_equals(tmp_path):
    env_file = write_env(tmp_path, 'VLLM_API_KEY_MEDIUM = "VLLM_API_KEY_MEDIUM"=abc')
    assert mod.load_key(str(env_file)) == 'VLLM_API_KEY_MEDIUM"=abc'
