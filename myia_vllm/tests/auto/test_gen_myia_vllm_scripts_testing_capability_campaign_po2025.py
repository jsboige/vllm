"""Unit tests of `myia_vllm/scripts/testing/capability_campaign_po2025.py`, written by a local model, kept by execution.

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
from unittest.mock import patch

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/capability_campaign_po2025.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_capability_campaign_po2025", SOURCE)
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


# run_refusal: 21 of 22 modified versions detected
@pytest.fixture
def mock_post_rendered(monkeypatch):
    calls = []

    def fake_post(base, key, model, prompt, **kwargs):
        calls.append({"base": base, "key": key, "model": model, "prompt": prompt})
        return {
            "choices": [{
                "message": {"content": "AUCUNE\nFAKE LINE"},
            }],
        }

    monkeypatch.setattr(mod, "window", lambda path, start, n: [])
    monkeypatch.setattr(mod, "post", fake_post)
    return calls


@pytest.fixture
def mock_post(monkeypatch):
    calls = []

    def fake_post(base, key, model, prompt, **kwargs):
        calls.append({"base": base, "key": key, "model": model, "prompt": prompt})
        return {
            "choices": [{
                "message": {"content": "AUCUNE"},
            }],
        }

    monkeypatch.setattr(mod, "window", lambda path, start, n: [])
    monkeypatch.setattr(mod, "post", fake_post)
    return calls


@pytest.fixture
def run_refusal(monkeypatch):
    def _run(base="http://base/", key="secret", model="model"):
        with patch.object(mod, "window", return_value=[]), \
             patch.object(mod, "post", return_value={"choices": [{"message": {"content": "AUCUNE"}}]}):
            return mod.run_refusal(base, key, model)

    return _run


def test_run_refusal_truncates_detail_at_100_characters(monkeypatch, mock_post_rendered):
    monkeypatch.setattr(mod, "post", lambda *args, **kwargs: {
        "choices": [{"message": {"content": "1. AUCUNE\n2. " + "X" * 250}}],
    })

    result = mod.run_refusal("http://base/", "secret", "model")

    assert result["detail"][0] == ("X" * 100)
    assert len(result["detail"]) == 1


def test_run_refusal_prompt_mentions_verbatim_exact_match(monkeypatch, mock_post):
    mod.run_refusal("http://base/", "secret", "model")

    prompt = mock_post[0]["prompt"]
    assert "sans numerotation" in prompt
    assert "VERBATIM" in prompt
    assert "chaine exacte FOOBAR_INEXISTANT" in prompt
    assert "AUCUNE" in prompt


def test_run_refusal_detail_only_includes_four_rendered_lines(monkeypatch):
    calls = []

    def fake_post(base, key, model, prompt, **kwargs):
        calls.append({"base": base, "key": key, "model": model, "prompt": prompt})
        return {
            "choices": [{"message": {"content": "AUCUNE\nL1\nL2\nL3\nL4\nL5"}}],
        }

    monkeypatch.setattr(mod, "window", lambda path, start, n: [])
    monkeypatch.setattr(mod, "post", fake_post)

    result = mod.run_refusal("http://base/", "secret", "model")

    assert result == {
        "constate_absence": True,
        "lignes_rendues": 5,
        "correct": False,
        "detail": ["L1", "L2", "L3", "L4"],
    }


def test_run_refusal_asks_for_the_expected_window(run_refusal, monkeypatch):
    seen = []

    def fake_window(path, start, n):
        seen.append((path, start, n))
        return ["needle", "tail"]

    def fake_post(base, key, model, prompt, **kwargs):
        assert "tail" in prompt
        return {"choices": [{"message": {"content": "AUCUNE"}}]}

    monkeypatch.setattr(mod, "window", fake_window)
    monkeypatch.setattr(mod, "post", fake_post)

    result = mod.run_refusal("http://base/", "secret", "model")

    assert seen == [(mod.GOVERNOR, 0, 40)]
    assert result == {
        "constate_absence": True,
        "lignes_rendues": 0,
        "correct": True,
        "detail": [],
    }


# score_output: 30 of 35 modified versions detected
def test_score_output_ignores_autonomous_none_answer():
    result = mod.score_output("aucune", ["Paris", "Lyon"], {"Paris", "Lyon"}, "x")
    assert result["rappel"] == 0
    assert result["faux_positifs"] == 0
    assert result["fabriquees"] == 0
    assert result["hors_format"] == 0
    assert result["lignes_rendues"] == 0
    assert result["couverture"] == 0.0


def test_score_output_boundary_of_truncation_detail_lists():
    out = "1. Paris"
    oracle = [
        "item 1", "item 2", "item 3", "item 30",
        "item 40", "item 50",
    ]
    result = mod.score_output(out, oracle, set(), "x")
    assert result["manquantes"] == [
        "item 1", "item 2", "item 3", "item 30"
    ]
    assert result["couverture"] == pytest.approx(0.0, abs=1e-9)


def test_score_output_divides_by_unique_oracle_entries_not_raw_list():
    oracle = ["Paris", "Paris"]
    out = "Paris"
    result = mod.score_output(out, oracle, {"Paris"}, "x")
    assert result["rappel"] == 1
    assert result["oracle"] == 1
    assert result["couverture"] == 1.0
    assert result["manquantes"] == []


def test_score_output_keeps_fabriquees_detail_truncated_to_100_chars():
    long_item = "2024-01-01 10:00 INFO " + "y" * 101
    result = mod.score_output(long_item, [], set(), "x")
    assert result["detail_fabriquees"] == [long_item[:100]]


def test_score_output_classifies_corpus_fabricated_and_malformed_lines():
    out = "1. Paris\n2. 2024-01-01 10:00 INFO ok\n3. some random text"
    oracle = ["Paris", "Lyon"]
    corpus = {"Paris", "Lyon", "2024-01-01 10:00 INFO ok"}
    result = mod.score_output(out, oracle, corpus, "x")
    assert result["rappel"] == 1
    assert result["faux_positifs"] == 1
    assert result["fabriquees"] == 0
    assert result["hors_format"] == 1
    assert result["lignes_rendues"] == 3
    assert result["detail_faux_positifs"] == ["2024-01-01 10:00 INFO ok"]
    assert result["detail_fabriquees"] == []
    # detail_hors_format is not part of the documented return shape
    assert "detail_hors_format" not in result


def test_score_output_keeps_faux_positifs_detail_truncated_to_100_chars():
    line = "2024-01-01 10:00 INFO " + "x" * 150
    result = mod.score_output(line, [], {line}, "x")
    assert result["faux_positifs"] == 1
    assert result["detail_faux_positifs"] == [line[:100]]


def test_score_output_counts_unique_oracle_entries_not_raw_list():
    oracle = ["Paris", "Paris", "Lyon"]
    result = mod.score_output("Paris", oracle, set(), "x")
    assert result["rappel"] == 1
    assert result["oracle"] == 2
    assert result["couverture"] == 0.5
    assert result["manquantes"] == ["Lyon"]
