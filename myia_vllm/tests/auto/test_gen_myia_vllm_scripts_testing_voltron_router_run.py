"""Unit tests of `myia_vllm/scripts/testing/voltron_router_run.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import pytest
import sys
import types
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/voltron_router_run.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_voltron_router_run", SOURCE)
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


# items_of: 9 of 9 modified versions detected
@pytest.fixture
def fake_module():
    m = types.ModuleType("fake")
    m.CODE = "code-value"
    m.TOOLS_ITEMS = ["tool"]
    m.FR_ITEMS = ["frame"]
    m.QA_ITEMS = [{"id": 1, "q": "q1", "extra": "kept"}]
    m.NIAH_ITEMS = ["niah"]
    return m


def test_items_of_returns_expected_keys_and_literals(fake_module):
    result = mod.items_of(fake_module)
    assert result == [
        ("code", "code-value"),
        ("tools", ["tool"]),
        ("fr", ["frame"]),
        ("qa", [{"id": 1, "q": "q1", "extra": "kept"}]),
        ("niah", ["niah"]),
    ]


def test_items_of_converts_plain_tuples_to_qa_dicts(fake_module):
    fake_module.QA_ITEMS = [(2, "q2"), (3, "q3")]
    assert mod.items_of(fake_module)[3] == ("qa", [{"id": 2, "q": "q2"}, {"id": 3, "q": "q3"}])
