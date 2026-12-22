"""Unit tests of `myia_vllm/scripts/adoption/swift_capacity_gate.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/swift_capacity_gate.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_swift_capacity_gate", SOURCE)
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


# with_host_commit: 10 of 10 modified versions detected
@pytest.fixture
def restore_ceiling(monkeypatch):
    original = mod.HOST_COMMIT_MAX_PCT
    try:
        yield
    finally:
        mod.HOST_COMMIT_MAX_PCT = original


def test_explicit_zero_ceiling_disables_cap(restore_ceiling):
    verdict, reason = mod.with_host_commit("green", 95.96, max_pct=0)
    assert verdict == "green"
    assert reason is None


def test_commit_exactly_one_caps_under_explicit_one_ceiling():
    verdict, reason = mod.with_host_commit("green", 1.0, max_pct=1.0)
    assert verdict == "red"
    assert reason == "host-commit"
