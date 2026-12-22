"""Unit tests of `myia_vllm/scripts/adoption/prover_1453/run_prover_target.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/prover_1453/run_prover_target.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_run_prover_target", SOURCE)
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


# statement_colon: 21 of 24 modified versions detected
def test_statement_colon_colon_after_closer_is_returned():
    assert mod.statement_colon("theorem foo (x) : bar") == 17


def test_statement_colon_balanced_binder_then_colon():
    assert mod.statement_colon("theorem foo [x] := bar : baz") == 24


# target_demo: 29 of 29 modified versions detected
def make_file(tmp_path: Path, lines: list[str]) -> Path:
    path = tmp_path / "target.lean"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def simple_file(tmp_path: Path) -> Path:
    return make_file(
        tmp_path,
        [
            "import Mathlib",
            "theorem foo : 1 = 1 := by",
            "  sorry",
        ],
    )


def test_target_demo_handles_deeply_nested_header_and_equals_colon(tmp_path):
    path = make_file(
        tmp_path,
        [
            "theorem deep (a : Nat) (b : Nat) (h : a = b) :",
            "  a = b := by",
            "  exact h",
            "  sorry",
        ],
    )
    result = mod.target_demo(path, "deep", "note")

    assert result["line"] == 4
    assert result["goal"] == "a = b"


def test_target_demo_returns_expected_adhoc_record(simple_file: Path):
    result = mod.target_demo(simple_file, "foo", "note")

    assert result == {
        "name": "ADHOC_FOO",
        "file": str(simple_file),
        "line": 3,
        "sorry_type": "sorry_replacement",
        "theorem_name": "foo",
        "theorem": "foo",
        "imports": "import Mathlib\n",
        "goal": "1 = 1",
        "description": (
            "Target from count_code_sorry.py (non-INTRINSIC), #1453 pass on the local MoE.\n"
            "Statement:\n"
            "theorem foo : 1 = 1 := by\n"
            "note\n"
            "Replace the sorry at L3 of target.lean."
        ),
        "difficulty": "hard",
    }


def test_target_demo_description_uses_file_name_and_not_full_path(tmp_path: Path):
    path = tmp_path / "nested" / "target.lean"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "theorem foo : 1 = 1 := by\n  sorry\n",
        encoding="utf-8",
    )
    result = mod.target_demo(path, "foo", "note")

    assert result["file"] == str(path)
    assert "Replace the sorry at L2 of target.lean." in result["description"]
