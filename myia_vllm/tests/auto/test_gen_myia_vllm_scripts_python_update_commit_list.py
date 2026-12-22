"""Unit tests of `myia_vllm/scripts/python/update_commit_list.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import pytest
import sys
from datetime import datetime
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/python/update_commit_list.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_update_commit_list", SOURCE)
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


# parse_date: 7 of 7 modified versions detected
def test_parse_date_empty_returns_datetime_min():
    assert mod.parse_date("") == datetime.min


def test_parse_date_falls_back_to_slash_format():
    assert mod.parse_date("05/12/2023 10:30:00") == datetime(2023, 5, 12, 10, 30)


def test_parse_date_fallback_failure_prints_warning(capsys):
    result = mod.parse_date("2023-13-45")
    assert result == datetime.min
    captured = capsys.readouterr()
    assert (
        "Warning: Could not parse date '2023-13-45'.\n"
        in captured.out
    )
