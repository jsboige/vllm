"""Unit tests of `myia_vllm/scripts/testing/run_full_test_suite.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import json
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/run_full_test_suite.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_run_full_test_suite", SOURCE)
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


# check_model_files: 19 of 28 modified versions detected
def _make_dir(tmp_path, *, config=False, tokenizer=False, weights=False):
    model_dir = tmp_path / "models" / "Qwen3-Coder-Next-W4A16"
    model_dir.mkdir(parents=True)
    if config:
        (model_dir / "config.json").write_text(json.dumps({"a": 1}))
    if tokenizer:
        (model_dir / "tokenizer").mkdir(parents=True, exist_ok=True)
    if weights:
        (model_dir / "model.safetensors").write_bytes(b"x" * 100)
    return model_dir


@pytest.mark.parametrize(
    ("config", "tokenizer", "weights", "expected"),
    [
        (False, False, False, {"has_config": False, "has_tokenizer": False, "has_weights": False, "valid": False}),
        (True, False, False, {"has_config": True, "has_tokenizer": False, "has_weights": False, "valid": False}),
        (False, True, False, {"has_config": False, "has_tokenizer": True, "has_weights": False, "valid": False}),
        (False, False, True, {"has_config": False, "has_tokenizer": False, "has_weights": True, "valid": False}),
        (True, True, False, {"has_config": True, "has_tokenizer": True, "has_weights": False, "valid": False}),
        (True, False, True, {"has_config": True, "has_tokenizer": False, "has_weights": True, "valid": False}),
        (False, True, True, {"has_config": False, "has_tokenizer": True, "has_weights": True, "valid": False}),
        (True, True, True, {"has_config": True, "has_tokenizer": True, "has_weights": True, "valid": True}),
    ],
)
def test_component_checks(tmp_path, config, tokenizer, weights, expected):
    model_dir = _make_dir(tmp_path, config=config, tokenizer=tokenizer, weights=weights)
    result = mod.check_model_files(str(model_dir))
    assert {key: result[key] for key in expected} == expected


def test_default_model_path_does_not_exist():
    result = mod.check_model_files()
    assert result["exists"] is False
    assert result["path"] == Path("./models/Qwen3-Coder-Next-W4A16").absolute().__str__()
    assert result["files"] == []
    assert result["total_size_gb"] == 0
