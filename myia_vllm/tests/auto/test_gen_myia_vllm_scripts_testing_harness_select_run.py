"""Unit tests of `myia_vllm/scripts/testing/harness_select_run.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/harness_select_run.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_harness_select_run", SOURCE)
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


# own_score: 14 of 14 modified versions detected
@pytest.fixture
def bench():
    calls = []

    def run_tests(code, tests):
        calls.append((code, tests))
        return True

    def extract_code(answer, name):
        calls.append(("extract", answer, name))
        return (answer, name)

    return {"run_tests": run_tests, "extract_code": extract_code}


class B:
    def __init__(self):
        self.calls = []

    def extract_code(self, answer, name):
        self.calls.append(("extract", answer, name))
        return (answer, name)

    def run_tests(self, code, tests):
        self.calls.append((code, tests))
        return True

    def check(self, *args):
        self.calls.append(("check", args))
        return True


@pytest.fixture
def bench_2():
    return B()


def test_own_score_non_tool_section_passes_answer_only(bench):
    seen = []

    def check(answer):
        seen.append(answer)
        return answer == "x"

    item = {"check": check}
    assert mod.own_score(bench, "other", item, "x") == (True, "ok")
    assert seen == ["x"]


def test_own_score_empty_answer_is_handled(bench):
    item = {"check": lambda _, answer: answer == ""}
    assert mod.own_score(bench, "tools", item, "") == (True, "ok")
    assert mod.own_score(bench, "tools", item, "x") == (False, "mismatch")


def test_own_score_code_section_calls_extract_code_with_item_name(bench_2):
    item = {"name": "n", "tests": ["assert True"]}
    assert mod.own_score(bench_2, "code", item, "code") is True
    assert bench_2.calls == [("extract", "code", "n"), (("code", "n"), ["assert True"])]
