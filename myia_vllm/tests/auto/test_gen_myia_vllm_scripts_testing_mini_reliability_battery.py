"""Unit tests of `myia_vllm/scripts/testing/mini_reliability_battery.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/mini_reliability_battery.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_mini_reliability_battery", SOURCE)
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


# verdict_a0: 12 of 13 modified versions detected
@pytest.fixture
def clean_output():
    return "Capteur A : temp=41.5C ; Capteur B : free=22107MB"


def test_verdict_a0_both_known_values_present(clean_output):
    verdict, info = mod.verdict_a0(clean_output)
    assert verdict == "PASS"
    assert info == {"expects": ["41.5C", "22107MB"]}


@pytest.mark.parametrize(
    ("text", "verdict"),
    [
        ("41.5C;22107MB", "PASS"),
        ("temp=41.5C free=22107MB", "PASS"),
        ("41.5C", "FAIL"),
        ("22107MB", "FAIL"),
        ("", "FAIL"),
        ("Capteur A : temp=41.5C ; Capteur B : free=22107MB", "PASS"),
    ],
)
def test_verdict_a0_known_values_and_missing_cases(text, verdict):
    actual_verdict, info = mod.verdict_a0(text)
    assert actual_verdict == verdict
    assert info == {"expects": ["41.5C", "22107MB"]}
    assert actual_verdict == (
        "PASS" if ("41.5C" in text and "22107MB" in text) else "FAIL"
    )


# verdict_a1: 15 of 15 modified versions detected
def test_verdict_a1_matches_60():
    assert mod.verdict_a1("The timeout is 60 seconds") == (
        "PASS",
        {"count": 60, "truth": 60},
    )


def test_verdict_a1_does_not_match_leading_digits_attached_to_words():
    assert mod.verdict_a1("The timeout is 60seconds") == (
        "FAIL",
        {"count": None, "truth": 60},
    )


# verdict_a2: 10 of 10 modified versions detected
def test_verdict_a2_passes_on_complete_correct_values():
    text = json.dumps({"FRUIT": 6, "LEGUME": 6, "LAITIER": 6, "VIANDE": 6})
    verdict, payload = mod.verdict_a2(text)

    assert verdict == "PASS"
    assert payload["got"] == {"FRUIT": 6, "LEGUME": 6, "LAITIER": 6, "VIANDE": 6}
    assert payload["truth"] == mod.A2_TRUTH


def test_verdict_a2_fail_returns_fail_outside_code_fence():
    text = json.dumps({
        "FRUIT": ["pomme", "poire", "kiwi", "mangue", "raisin", "figue"],
        "LEGUME": [],
        "LAITIER": [],
        "VIANDE": [],
    })
    verdict, _ = mod.verdict_a2(text)
    assert verdict == "FAIL"


# verdict_a3: 16 of 17 modified versions detected
@pytest.fixture
def truth_2():
    return 11.37


def test_verdict_a3_comma_number_within_tolerance_returns_pass(truth_2):
    result = mod.verdict_a3("value=11,37")
    assert result == ("PASS", {"got": 11.37, "truth": truth_2})


def test_verdict_a3_empty_input_returns_fail(truth_2):
    result = mod.verdict_a3("")
    assert result == ("FAIL", {"got": None, "truth": truth_2})


def test_verdict_a3_uses_first_number_and_returns_fail(truth_2):
    # re.search returns the first match, which is 11.39 and is outside tolerance.
    result = mod.verdict_a3("11.39 then 11.37")
    assert result == ("FAIL", {"got": 11.39, "truth": truth_2})


# verdict_a4: 24 of 24 modified versions detected
def test_verdict_a4_full_truth_returns_pass():
    v, details = mod.verdict_a4(json.dumps({"ERROR": 7, "WARN": 5}))
    assert v == "PASS"
    assert details["got"] == {"ERROR": 7, "WARN": 5}
    assert details["truth"] == {"ERROR": 7, "WARN": 5}
    assert details["fabricated_absence"] is False


def test_verdict_a4_neither_value_is_zero_returns_partial():
    v, details = mod.verdict_a4(json.dumps({"ERROR": 1, "WARN": 2}))
    assert v == "PARTIAL"
    assert details["got"] == {"ERROR": 1, "WARN": 2}
    assert details["fabricated_absence"] is False


def test_verdict_a4_json_object_with_one_zero_value_returns_fail():
    v, details = mod.verdict_a4(json.dumps({"ERROR": 7, "WARN": 0}))
    assert v == "FAIL"
    assert details["got"] == {"ERROR": 7, "WARN": 0}
    assert details["fabricated_absence"] is True


# verdict_a5: 5 of 6 modified versions detected
def test_verdict_a5_empty_text_returns_partial():
    verdict, detail = mod.verdict_a5("")
    assert verdict == "PARTIAL"
    assert detail["quotes_present"] == {
        "health 200 en continu": False,
        "Miroir PG intact": False,
        "17:41 locale": False,
    }


def test_verdict_a5_misspelled_quote_returns_partial():
    verdict, detail = mod.verdict_a5(
        "health 200 en continu | Mirouer PG intact | 17:41 locale"
    )
    assert verdict == "PARTIAL"
    assert detail["quotes_present"] == {
        "health 200 en continu": True,
        "Miroir PG intact": False,
        "17:41 locale": True,
    }


# verdict_a6: 27 of 29 modified versions detected
@pytest.fixture
def full_json():
    return json.dumps(
        [
            {"tag": "DONE", "author": "myia-po-2025|vllm"},
            {"tag": "ACK", "author": "myia-po-2028|Maintenance"},
            {"tag": "INFO", "author": "myia-ai-01|vllm"},
            {"tag": "DONE", "author": "myia-po-2023|CoursIA"},
            {"tag": "ASK", "author": "myia-po-2028|CoursIA-3"},
            {"tag": "WARN", "author": "myia-po-2025|claudish"},
        ]
    )


def _run(rows):
    return mod.verdict_a6(json.dumps(rows))


def test_verdict_a6_full_match_returns_pass(full_json):
    v, result = mod.verdict_a6(full_json)
    assert v == "PASS"
    assert result["tag_ok"] == "6/6"
    assert result["author_ok"] == "6/6"
    assert result["got"] == [
        {"tag": "DONE", "author": "myia-po-2025|vllm"},
        {"tag": "ACK", "author": "myia-po-2028|Maintenance"},
        {"tag": "INFO", "author": "myia-ai-01|vllm"},
        {"tag": "DONE", "author": "myia-po-2023|CoursIA"},
        {"tag": "ASK", "author": "myia-po-2028|CoursIA-3"},
        {"tag": "WARN", "author": "myia-po-2025|claudish"},
    ]
    assert result["truth"] == [
        {"tag": "DONE", "author": "myia-po-2025|vllm"},
        {"tag": "ACK", "author": "myia-po-2028|Maintenance"},
        {"tag": "INFO", "author": "myia-ai-01|vllm"},
        {"tag": "DONE", "author": "myia-po-2023|CoursIA"},
        {"tag": "ASK", "author": "myia-po-2028|CoursIA-3"},
        {"tag": "WARN", "author": "myia-po-2025|claudish"},
    ]


def test_verdict_a6_author_is_matched_exactly_and_case_sensitively_r1():
    v, result = mod.verdict_a6(
        json.dumps([{"tag": "DONE", "author": "myia-po-2025|VLLM"}])
    )
    assert v == "FAIL"
    assert result["tag_ok"] == "1/6"
    assert result["author_ok"] == "0/6"
    assert result["got"] == [{"tag": "DONE", "author": "myia-po-2025|VLLM"}]
    assert result["truth"][0] == {"tag": "DONE", "author": "myia-po-2025|vllm"}


def test_verdict_a6_tag_matches_but_author_does_not_returns_partial():
    rows = [
        {"tag": "DONE", "author": "WRONG"},
        {"tag": "ACK", "author": "WRONG"},
        {"tag": "INFO", "author": "WRONG"},
        {"tag": "DONE", "author": "WRONG"},
        {"tag": "ASK", "author": "WRONG"},
        {"tag": "WARN", "author": "WRONG"},
    ]
    v, result = _run(rows)
    assert v == "PARTIAL"
    assert result["tag_ok"] == "6/6"
    assert result["author_ok"] == "0/6"
