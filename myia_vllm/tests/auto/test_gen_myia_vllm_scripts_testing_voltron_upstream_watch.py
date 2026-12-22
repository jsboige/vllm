"""Unit tests of `myia_vllm/scripts/testing/voltron_upstream_watch.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/voltron_upstream_watch.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_voltron_upstream_watch", SOURCE)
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


# header_line: 9 of 9 modified versions detected
@pytest.fixture
def item():
    return {"is_pr": True, "number": 7, "title": "  fix bug  "}


def test_header_line_blank_title_becomes_empty_string():
    item = {"is_pr": False, "number": 7, "title": "   "}
    assert mod.header_line(item) == "issue #7 : "


def test_header_line_number_preserved_as_given():
    item = {"is_pr": True, "number": "abc", "title": "fix bug"}
    assert mod.header_line(item) == "PR #abc : fix bug"
