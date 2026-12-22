"""Unit tests of `myia_vllm/scripts/testing/voltron_harness.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/voltron_harness.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_voltron_harness", SOURCE)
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


# regate: 10 of 10 modified versions detected
def test_regate_sort_accepts_exactly_sorted_want():
    task = {"prompt": "sort these: 3, 1, 2"}
    assert mod.regate("sort", "1 2 3", task) is True


def test_regate_transform_matches_uppercased_target():
    task = {"prompt": "replace «hello world» with the token"}
    assert mod.regate("transform", "HELLO WORLD", task) is True


def test_regate_constraint_matches_oracle_word_count():
    task = {"prompt": "constraint", "oracle": 2}
    assert mod.regate("constraint", "one two", task) is True


# run_ok: 38 of 40 modified versions detected
@pytest.fixture
def sort_task():
    return {"cat": "sort", "prompt": "Triez : 3 1 2"}


def test_run_ok_sort_all_pass_no_repair(sort_task):
    outs = ["1 2 3", "1 2 3", "1 2 3"]
    raw, info = mod.run_ok(sort_task, lambda s, p: outs.pop(0))

    assert raw == "1 2 3"
    assert info == {
        "route": "ok",
        "calls": 3,
        "rounds": 0,
        "agree": 3,
        "gated": True,
        "sibling_norms": ["1 2 3", "1 2 3", "1 2 3"],
    }


def test_run_ok_sort_no_passers_after_repair_refuses(sort_task):
    outs = ["3 2 1", "3 2 1", "3 2 1", "3 2 1"]

    raw, info = mod.run_ok(sort_task, lambda s, p: outs.pop(0))

    assert raw == "REFUS: gate échouée après repair — « 3 2 1 »"
    assert info == {
        "route": "ok",
        "calls": 4,
        "rounds": 1,
        "agree": 0,
        "gated": True,
        "sibling_norms": ["3 2 1", "3 2 1", "3 2 1", "3 2 1"],
    }


def test_run_ok_sort_repair_passes_without_initial_passer(sort_task):
    outs = ["3 2 1", "3 2 1", "3 2 1", "1 2 3"]

    raw, info = mod.run_ok(sort_task, lambda s, p: outs.pop(0))

    assert raw == "1 2 3"
    assert info == {
        "route": "ok",
        "calls": 4,
        "rounds": 0,
        "agree": 1,
        "gated": True,
        "sibling_norms": ["3 2 1", "3 2 1", "3 2 1", "1 2 3"],
    }


def test_run_ok_sort_repair_call_uses_neutral_s1(sort_task, monkeypatch):
    outs = ["3 2 1", "3 2 1", "3 2 1", "1 2 3"]
    calls = []

    def ask_with(s, prompt):
        calls.append((s, prompt))
        return outs.pop(0)

    raw, info = mod.run_ok(sort_task, ask_with)

    assert raw == "1 2 3"
    assert calls[3][0] == mod.SIBLINGS[0]
    assert calls[3][1] == sort_task["prompt"] + (
        "\nAttention : ta liste doit être EXACTEMENT les mêmes nombres que ceux donnés, "
        "triés du plus petit au plus grand. Réponds uniquement la liste."
    )


# safe_eval: 26 of 27 modified versions detected
def test_safe_eval_len_branch_boundaries():
    assert mod.safe_eval("len('abc')", {}) == 3
    assert mod.safe_eval("len('')", {}) == 0
    with pytest.raises(ValueError):
        mod.safe_eval("len()", {})
    with pytest.raises(ValueError):
        mod.safe_eval("len('a', 'b')", {})
    with pytest.raises(ValueError):
        mod.safe_eval("notlen('a')", {})


def test_safe_eval_unary_and_nested_expressions():
    assert mod.safe_eval("-5 + 3", {}) == -2
    assert mod.safe_eval("+7 * 2", {}) == 14
    assert mod.safe_eval("x - 1", {"x": 10}) == 9
    assert mod.safe_eval("x % 3", {"x": 10}) == 1
    assert mod.safe_eval("x // 3", {"x": 10}) == 3
    assert mod.safe_eval("(x + 1) * 2", {"x": 3}) == 8
    assert mod.safe_eval("x.count('a')", {"x": "banana"}) == 3
    assert mod.safe_eval("x.find('a')", {"x": "banana"}) == 1
    with pytest.raises(ValueError):
        mod.safe_eval("x ** 2", {"x": 2})
    with pytest.raises(ValueError):
        mod.safe_eval("x.__len__()", {"x": "abc"})


# sort_gate: 4 of 4 modified versions detected
def test_sort_gate_does_not_match_reordered_numbers():
    assert mod.sort_gate("200 100", [100, 200]) is False


def test_sort_gate_exact_match_of_three_numbers():
    assert mod.sort_gate("100 200 300", [100, 200, 300]) is True


# transform_gate: 4 of 4 modified versions detected
@pytest.fixture
def qb_norm(monkeypatch):
    calls = []

    def fake_norm(value):
        calls.append(value)
        return value.lower()

    monkeypatch.setattr(mod.qb, "norm", fake_norm)
    return calls


def test_transform_gate_returns_false_when_value_does_not_match(
    qb_norm
):
    assert mod.transform_gate("Foo", "bar") is False
    assert qb_norm == ["Foo"]


def test_transform_gate_does_not_match_trailing_newline(
    qb_norm,
):
    assert mod.transform_gate("Foo\n", "Foo") is False
    assert qb_norm == ["Foo\n"]
