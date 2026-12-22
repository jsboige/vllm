"""Unit tests of `myia_vllm/scripts/adoption/nb_coder/issue_from_finding.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/nb_coder/issue_from_finding.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_issue_from_finding", SOURCE)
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


# fmt_finding: 11 of 11 modified versions detected
def test_fmt_finding_with_cellules_note_and_extrait():
    f = {
        "cellules": [1, "2"],
        "note": "fix",
        "classe": "C",
        "pourquoi": "because",
        "extrait": "  code  ",
    }
    expected = (
        "1. **Cellule(s) 1, 2** _(attribution réparée : fix)_ — classe `C` : because\n"
        "   > `code`"
    )
    assert mod.fmt_finding(1, f) == expected


def test_fmt_finding_without_cellules_and_without_note():
    f = {
        "classe": "C",
        "pourquoi": "because",
        "extrait": "code",
    }
    expected = (
        "2. **Cellule(s) ** — classe `C` : because\n"
        "   > `code`"
    )
    assert mod.fmt_finding(2, f) == expected
