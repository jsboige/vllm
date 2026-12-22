"""Unit tests of `myia_vllm/scripts/testing/real_task_bench.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/real_task_bench.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_real_task_bench", SOURCE)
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


# check_classify: 21 of 24 modified versions detected
@pytest.fixture
def expected_ok_markers():
    return {
        "famille": "famille X",
        "markers": ["marqueur"],
        "source": "source text",
    }


@pytest.fixture
def expected_ok_verbatim():
    return {
        "famille": "famille X",
        "markers": ["marqueur"],
        "source": "source assert result == loaded_weight.shape text",
    }


def test_check_classify_famille_mismatch_message():
    out = '{"famille": "famille Y", "ligne_cle": "marqueur"}'
    expected = {"famille": "famille X", "markers": ["marqueur"]}
    assert mod.check_classify(out, expected) == (
        False,
        "famille attendue famille X / lue famille Y",
    )


def test_check_classify_marker_can_be_substring_of_key(
    expected_ok_markers,
):
    out = '{"famille": "famille X", "ligne_cle": "autre marqueur"}'
    assert mod.check_classify(out, expected_ok_markers) == (True, "")


def test_check_classify_verbatim_line_must_be_exact_and_present(expected_ok_verbatim):
    line = "assert result == loaded_weight.shape"
    out = f'{{"famille": "famille X", "ligne_cle": "{line} modifié"}}'
    assert mod.check_classify(out, expected_ok_verbatim) == (False, "ligne_cle sans marqueur ['marqueur'] et non citée verbatim depuis la fenêtre")


def test_check_classify_empty_expected_markers_and_verbatim(expected_ok_verbatim):
    out = '{"famille": "famille X", "ligne_cle": "assert result == loaded_weight.shape"}'
    expected = {
        "famille": "famille X",
        "markers": [],
        "source": "source assert result == loaded_weight.shape text",
    }
    assert mod.check_classify(out, expected) == (True, "")


# check_json_eq: 18 of 18 modified versions detected
@pytest.fixture
def extract_json_objs(monkeypatch):
    calls = []
    originals = {}

    def fake_extract_json_objs(s):
        calls.append(s)
        return originals.get(s, [])

    monkeypatch.setattr(mod, "extract_json_objs", fake_extract_json_objs)
    yield calls, originals

    for s, value in originals.items():
        monkeypatch.setattr(mod, "extract_json_objs", lambda s, value=value: value)


def test_check_json_eq_exact_object_found(extract_json_objs):
    calls, originals = extract_json_objs
    originals["[{'a': 1}]"] = [{"a": 1}]
    assert mod.check_json_eq("[{'a': 1}]", {"a": 1}) == (True, "")
    assert calls == ["[{'a': 1}]"]


def test_check_json_eq_no_json(extract_json_objs):
    calls, originals = extract_json_objs
    originals[""] = []
    assert mod.check_json_eq("", {}) == (
        False,
        "pas de JSON dans la réponse",
    )


def test_check_json_eq_expected_message_uses_non_ascii(extract_json_objs):
    calls, originals = extract_json_objs
    originals["response"] = [{"é": "é"}]
    assert mod.check_json_eq("response", {"à": "à"}) == (
        False,
        "attendu "
        + json.dumps({"à": "à"}, ensure_ascii=False)[:160]
        + " / lu "
        + json.dumps({"é": "é"}, ensure_ascii=False)[:160],
    )


def test_check_json_eq_merged_last_object_wins_r2(extract_json_objs):
    calls, originals = extract_json_objs
    originals["response"] = [{"a": 1, "b": 2}, {"b": 3, "c": 4}]
    assert mod.check_json_eq("response", {"a": 1, "b": 3, "c": 4}) == (True, "")


def test_check_json_eq_expected_text_truncated_to_160_characters_r2(extract_json_objs):
    calls, originals = extract_json_objs
    expected = {"x": "y" * 200}
    originals["response"] = [{"x": "z" * 200}]
    assert mod.check_json_eq("response", expected) == (
        False,
        "attendu "
        + json.dumps(expected, ensure_ascii=False)[:160]
        + " / lu "
        + json.dumps({"x": "z" * 200}, ensure_ascii=False)[:160],
    )


# check_num_fidelity: 12 of 12 modified versions detected
def test_check_num_fidelity_rejects_missing_field():
    payload = {
        "must_contain": ["3", "7"],
        "source": "lfm3-2xmerge",
    }
    out = "lfm3-2xmerge"

    ok, message = mod.check_num_fidelity(out, payload)

    assert ok is False
    assert message == "champs manquants: ['7']"


def test_check_num_fidelity_rejects_invented_number():
    payload = {
        "must_contain": ["3"],
        "source": "lfm3-2xmerge",
    }
    out = "lfm3-2xmerge 9"

    ok, message = mod.check_num_fidelity(out, payload)

    assert ok is False
    assert message == "nombres absents de la source (invention): ['9']"


def test_check_num_fidelity_accepts_empty_inputs():
    payload = {
        "must_contain": [],
        "source": "",
    }
    out = ""

    ok, message = mod.check_num_fidelity(out, payload)

    assert ok is True
    assert message == ""
