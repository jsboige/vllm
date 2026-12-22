"""Unit tests of `myia_vllm/scripts/testing/voltron_harness_v2.py`, written by a local model, kept by execution.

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
from types import SimpleNamespace

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/voltron_harness_v2.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_voltron_harness_v2", SOURCE)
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


# build_feedback: 16 of 16 modified versions detected
def test_build_feedback_num_fidelity_ignores_output_and_oracle():
    task = {"checker": "num_fidelity", "oracle": {"a": 1}}
    out = "anything"
    ok = True
    detail = "some gate detail"

    assert mod.build_feedback(task, out, ok, detail) == (
        "Le vérificateur a rejeté ta réponse : some gate detail. "
        "Recite exactement les champs demandés depuis les DONNÉES, et "
        "supprime tout nombre qui n'y figure pas. Réponds uniquement le rapport corrigé."
    )


def test_build_feedback_json_eq_exact_oracle():
    task = {"checker": "json_eq", "oracle": {"a": 1, "b": "x"}}
    out = '{"a": 1, "b": "x"}'
    ok = False
    detail = "json_eq gate detail"

    assert mod.build_feedback(task, out, ok, detail) == (
        "Le vérificateur a rejeté ton JSON : valeurs à corriger. "
        "Relis les DONNÉES et renvoie uniquement le JSON corrigé, exact au format demandé."
    )


def test_build_feedback_classify_ignores_output_and_oracle():
    task = {"checker": "classify", "oracle": {"family": "benign-boot"}}
    out = "whatever"
    ok = False
    detail = "classify gate detail"

    assert mod.build_feedback(task, out, ok, detail) == (
        "La famille indiquée est incorrecte ou ta ligne_cle ne cite pas la ligne "
        "diagnostique. Re-examine le LOG : weight-shape = forme de tenseurs au "
        "chargement, engine-init = échec d'initialisation du moteur, path-mangling = "
        "chemin Unix réécrit en chemin Windows, benign-boot = démarrage normal, "
        "bench-fail = échec d'une tâche de banc, container-died = conteneur mort. "
        "Renvoie uniquement le JSON corrigé."
    )


def test_build_feedback_unknown_checker_uses_generic_fallback():
    task = {"checker": "other", "oracle": {"a": 1}}
    out = "whatever"
    ok = False
    detail = "other gate detail"

    assert mod.build_feedback(task, out, ok, detail) == (
        "Réponse rejetée : other gate detail. Corrige et renvoie uniquement la réponse."
    )


# json_diff_hint: 14 of 14 modified versions detected
def test_json_diff_hint_non_dict_get_returns_french_instruction():
    assert (
        mod.json_diff_hint("nope", SimpleNamespace(items={"a": 1}))
        == "ta réponse n'était pas un objet JSON parsable ; réponds uniquement le JSON."
    )


def test_json_diff_hint_empty_dict_returns_placeholder():
    assert (
        mod.json_diff_hint({}, {})
        == "valeurs à corriger"
    )


def test_json_diff_hint_all_hints_are_separated_by_semicolon_space():
    got = {"wrong": 0, "extra": 1}
    expected = {"a": 1, "b": 2, "wrong": 3}
    assert (
        mod.json_diff_hint(got, expected)
        == (
            "corrections : clé manquante : 'a' ; "
            "clé manquante : 'b' ; "
            "clé 'wrong' : valeur erronée ; "
            "clé en trop : 'extra'"
        )
    )


# run_phase_b: 38 of 40 modified versions detected
@pytest.fixture
def tasks(monkeypatch):
    monkeypatch.setattr(mod.rb, "build_tasks", lambda: {
        "a": {"cat": "cfg-diff", "prompt": "P", "report_prompt": "R",
              "report_oracle": "ok"},
        "b": {"cat": "cfg-diff", "prompt": "P", "report_prompt": "R",
              "report_oracle": "ok"},
    })
    return {"a": {"cat": "cfg-diff", "prompt": "P", "report_prompt": "R",
                  "report_oracle": "ok"},
            "b": {"cat": "cfg-diff", "prompt": "P", "report_prompt": "R",
                  "report_oracle": "ok"}}


def test_run_phase_b_uses_report_prompt_and_max_tokens_1000(tasks, monkeypatch):
    calls = []
    monkeypatch.setattr(mod, "chat", lambda *a, **k: calls.append((a, k)) or "OK")
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"}])

    mod.run_phase_b("http://url", "m", "res")

    assert calls[0][0] == ("http://url", "m",
                           [{"role": "user", "content":
                              "R\n\n=== RAPPORT REJETÉ DU WORKER ===\nbad"
                              "\n\n=== ERREUR DU VÉRIFICATEUR ===\nwrong"
                              "\n\nRédige le rapport CORRIGÉ."}])
    assert calls[0][1] == {"max_tokens": 1000}


def test_run_phase_b_report_output_truncated_to_400_chars(tasks, monkeypatch):
    monkeypatch.setattr(mod.rb, "CHECKERS", {"report": lambda o, oracle: (
        True, "ok")})
    monkeypatch.setattr(mod, "chat", lambda *a, **k: "X" * 500)
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"}])

    result = mod.run_phase_b("http://url", "m", "res")

    assert result == [{"i": "a", "cat": "cfg-diff", "ok": True,
                       "detail": "ok", "out": "X" * 400}]


def test_run_phase_b_chat_failure_records_failure(tasks, monkeypatch, capsys):
    monkeypatch.setattr(mod, "chat", lambda *a, **k: (_ for _ in ()).throw(ValueError("boom")))
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "old"}])

    result = mod.run_phase_b("http://url/", "m", "res")

    assert result == [{"i": "a", "cat": "cfg-diff", "ok": False,
                       "detail": "appel échoué: ValueError('boom')", "out": ""}]
    assert capsys.readouterr().out == \
        "[a] cfg-diff      critic FAIL appel échoué: ValueError('boom')\n"


def test_run_phase_b_report_branch_requires_both_conditions(tasks, monkeypatch):
    calls = []
    monkeypatch.setattr(mod.rb, "build_tasks", lambda: {
        "a": {"cat": "cfg-diff", "prompt": "P"},
        "b": {"cat": "other", "prompt": "P", "report_prompt": "R",
              "report_oracle": "ok"}})
    monkeypatch.setattr(mod, "chat", lambda *a, **k: calls.append((a, k)) or "OK")
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"},
        {"i": "b", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"}])

    mod.run_phase_b("http://url", "m", "res")

    assert calls[0][0][2][0]["content"] == (
        "P\n\n=== RÉPONSE REJETÉE DU WORKER ===\nbad"
        "\n\n=== ERREUR DU VÉRIFICATEUR ===\nwrong"
        "\n\nProduis la réponse CORRIGÉE, au format exact demandé, rien d'autre.")
    assert calls[1][0][2][0]["content"] == (
        "P\n\n=== RÉPONSE REJETÉE DU WORKER ===\nbad"
        "\n\n=== ERREUR DU VÉRIFICATEUR ===\nwrong"
        "\n\nProduis la réponse CORRIGÉE, au format exact demandé, rien d'autre.")


def test_run_phase_b_prints_ok_when_gate_returns_true(tasks, monkeypatch, capsys):
    monkeypatch.setattr(mod.rb, "build_tasks", lambda: {
        "a": {"cat": "cfg-diff", "prompt": "P", "report_prompt": "R",
              "report_oracle": "ok"}})
    monkeypatch.setattr(mod.rb, "CHECKERS", {"report": lambda o, oracle: (
        True, "ok")})
    monkeypatch.setattr(mod, "chat", lambda *a, **k: "ok")
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"}])

    result = mod.run_phase_b("http://url", "m", "res")

    assert result == [{"i": "a", "cat": "cfg-diff", "ok": True,
                       "detail": "ok", "out": "ok"}]
    assert capsys.readouterr().out == \
        "[a] cfg-diff      critic OK  ok\n"


def test_run_phase_b_report_oracle_used_for_report_gate_r2(tasks, monkeypatch):
    calls = []
    monkeypatch.setattr(mod, "chat", lambda *a, **k: calls.append((a, k)) or "OK")
    monkeypatch.setattr(mod.rb, "CHECKERS", {"report": lambda o, oracle: (
        True, "ok")})
    monkeypatch.setattr(mod, "load_residuals", lambda path: [
        {"i": "a", "transcript": [{"role": "assistant", "content": "bad"}],
         "detail": "wrong"}])

    result = mod.run_phase_b("http://url", "m", "res")

    assert calls[0][0][2][0]["content"] == (
        "R\n\n=== RAPPORT REJETÉ DU WORKER ===\nbad"
        "\n\n=== ERREUR DU VÉRIFICATEUR ===\nwrong"
        "\n\nRédige le rapport CORRIGÉ.")
    assert result == [{"i": "a", "cat": "cfg-diff", "ok": True,
                       "detail": "ok", "out": "OK"}]


# run_phase_c: 19 of 31 modified versions detected
@pytest.fixture
def chat_calls():
    return []


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("ZAI_API_KEY", "KEY")


@pytest.fixture
def residuals_2(tmp_path):
    path = tmp_path / "residuals.json"
    path.write_text(json.dumps([
        {"i": 0},
        {"i": 1},
        {"i": 2},
    ]), encoding="utf-8")
    return path


@pytest.fixture
def tasks_2(monkeypatch):
    """Fake rb.build_tasks() covering the cfg-diff and other branches."""
    rb_tasks = {
        0: {"cat": "cfg-diff", "report_prompt": "RA", "report_oracle": "RO",
            "prompt": "PP", "checker": "other", "oracle": "OO"},
        1: {"cat": "other", "prompt": "PP", "checker": "other", "oracle": "OO"},
        2: {"cat": "cfg-diff", "prompt": "PP", "checker": "other", "oracle": "OO"},
    }
    monkeypatch.setattr(mod.rb, "build_tasks", lambda: rb_tasks)
    return rb_tasks


@pytest.fixture
def checkers(monkeypatch):
    monkeypatch.setattr(mod.rb, "CHECKERS", {
        "report": lambda o, oracle: (o == oracle, "report detail"),
        "other": lambda o, oracle: (o == oracle, "other detail"),
    })


@pytest.fixture
def tasks_2_2(monkeypatch):
    rb_tasks = {
        0: {"cat": "cfg-diff", "report_prompt": "RA", "report_oracle": "RO",
            "prompt": "PP", "checker": "other", "oracle": "OO"},
        1: {"cat": "other", "prompt": "PP", "checker": "other", "oracle": "OO"},
        2: {"cat": "cfg-diff", "prompt": "PP", "checker": "other", "oracle": "OO"},
    }
    monkeypatch.setattr(mod.rb, "build_tasks", lambda: rb_tasks)
    return rb_tasks


def test_hub_error_is_recorded(monkeypatch, key, chat_calls,
                                           tasks_2, residuals_2):
    import unittest.mock

    monkeypatch.setattr(mod, "chat",
                        unittest.mock.Mock(side_effect=RuntimeError("boom")))
    result = mod.run_phase_c(residuals_2)

    assert result[0]["ok"] is False
    assert result[0]["out"] == ""
    assert result[0]["detail"] == "appel hub échoué: RuntimeError('boom')"
    assert result[1]["ok"] is False
    assert result[1]["out"] == ""
    assert result[1]["detail"] == "appel hub échoué: RuntimeError('boom')"
    assert result[2]["ok"] is False
    assert result[2]["out"] == ""
    assert result[2]["detail"] == "appel hub échoué: RuntimeError('boom')"
    assert result[0]["cat"] == "cfg-diff"
    assert result[1]["cat"] == "other"
    assert result[2]["cat"] == "cfg-diff"


def test_gate_failure_is_recorded_without_raising(monkeypatch, key, tasks_2,
                                                    residuals_2, checkers):
    monkeypatch.setattr(mod, "chat", lambda *a, **k: "WRONG")
    result = mod.run_phase_c(residuals_2)

    assert result[0]["ok"] is False
    assert result[0]["detail"] == "report detail"
    assert result[1]["ok"] is False
    assert result[1]["detail"] == "other detail"
    assert result[2]["ok"] is False
    assert result[2]["detail"] == "other detail"


def test_chat_max_tokens_is_passed_through(monkeypatch, key, tasks_2_2, residuals_2,
                                           checkers):
    captured = {}

    def spy(*args, **kwargs):
        captured["max_tokens"] = kwargs["max_tokens"]
        return "RO"

    monkeypatch.setattr(mod, "chat", spy)
    mod.run_phase_c(residuals_2)

    assert captured["max_tokens"] == 3000
