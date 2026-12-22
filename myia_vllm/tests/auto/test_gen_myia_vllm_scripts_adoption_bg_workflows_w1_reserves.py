"""Unit tests of `myia_vllm/scripts/adoption/bg_workflows/w1_reserves.py`, written by a local model, kept by execution.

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
from unittest.mock import patch

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/bg_workflows/w1_reserves.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_w1_reserves", SOURCE)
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


# _glyph_points: 6 of 7 modified versions detected
def test_glyph_points_handles_multiple_lines_and_filters_short():
    body = "\n".join(
        [
            "   🟡 *• - a very long review line with decorators",
            "🔴 a very long review line",
            "",
            "   a short line",
        ]
    )
    assert mod._glyph_points(body) == [
        "🟡 *• - a very long review line with decorators",
    ]


def test_glyph_points_excludes_lines_without_glyphs():
    body = "   " + "a" * 40 + "\n" + "🟡 " + "b" * 30
    assert mod._glyph_points(body) == ["🟡 " + "b" * 30]


def test_glyph_points_len_26_is_included():
    line = "🟡 " + "x" * 24
    assert mod._glyph_points(line) == [line]


# balle_point: 8 of 8 modified versions detected
@pytest.fixture
def candidate() -> mod.Candidate:
    return mod.Candidate(
        pr=1,
        kind="review",
        comment_id="cid",
        auteur="auteur",
        date="date",
        body="body",
        url="url",
    )


def test_balle_point_lifted_takes_precedence_over_empty_lane_reply(candidate: mod.Candidate) -> None:
    candidate.lifted = "some-lifted"
    assert mod.balle_point(candidate) == "FERMÉ"


def test_balle_point_empty_lifted_still_evaluates_lane_reply(candidate: mod.Candidate) -> None:
    candidate.lifted = ""
    candidate.lane_reply = "some-lane-reply"
    assert mod.balle_point(candidate) == "COORDINATEUR"


def test_balle_point_all_empty_values_returns_lane(candidate: mod.Candidate) -> None:
    assert mod.balle_point(candidate) == "LANE"


# directeur_gates: 38 of 40 modified versions detected
@pytest.fixture
def facts():
    return (
        "PR 1 | le ticket a été reçu\n"
        "PR 2 | le ticket a été traité\n"
    )


def test_directeur_gates_rejects_non_json_input():
    assert mod.directeur_gates("not json", {1}, "PR 1 | le ticket a été reçu") == {
        "json": False,
        "permutation": False,
        "verbatim": 0,
        "verbatim_total": 0,
        "interdits": [],
        "ordre": [],
    }


def test_directeur_gates_rejects_extra_key():
    reply = json.dumps({"ordre": [], "extra": 1})
    assert mod.directeur_gates(reply, {1}, "PR 1 | le ticket a été reçu")["json"] is False


def test_directeur_gates_records_multiple_forbidden_words_in_order():
    reply = json.dumps(
        {"ordre": [{"pr": 1, "raison": "non traité, prêt pour merge"}]}
    )
    assert mod.directeur_gates(reply, {1}, "PR 1 | le ticket a été reçu") == {
        "json": True,
        "permutation": True,
        "verbatim": 0,
        "verbatim_total": 1,
        "interdits": ["prêt pour merge", "traité", "non traité"],
        "ordre": [1],
    }


def test_directeur_gates_passes_exact_permutation_with_verbatim_evidence_r2(facts):
    reply = json.dumps(
        {
            "ordre": [
                {"pr": 2, "raison": "`le ticket a été traité`"},
                {"pr": 1, "raison": "`le ticket a été reçu`"},
            ]
        }
    )
    assert mod.directeur_gates(reply, {1, 2}, facts) == {
        "json": True,
        "permutation": True,
        "verbatim": 2,
        "verbatim_total": 2,
        "interdits": ["traité"],
        "ordre": [2, 1],
    }


def test_directeur_gates_records_forbidden_word_when_evidence_does_not_match_and_does_not_match_plain_text(facts):
    reply = json.dumps(
        {
            "ordre": [
                {"pr": 1, "raison": "`le ticket a été reçu`"},
                {"pr": 2, "raison": "la réservation doit être levée"},
            ]
        }
    )
    assert mod.directeur_gates(reply, {1, 2}, facts) == {
        "json": True,
        "permutation": True,
        "verbatim": 1,
        "verbatim_total": 2,
        "interdits": ["doit être levée"],
        "ordre": [1, 2],
    }


def test_directeur_gates_rejects_non_int_pr(facts):
    reply = json.dumps({"ordre": [{"pr": "1", "raison": "x"}]})
    assert mod.directeur_gates(reply, {1}, facts) == {
        "json": True,
        "permutation": False,
        "verbatim": 0,
        "verbatim_total": 0,
        "interdits": [],
        "ordre": [],
    }


def test_directeur_gates_original_leavable_word_is_forbidden(facts):
    reply = json.dumps({"ordre": [{"pr": 1, "raison": "levable"}]})
    assert mod.directeur_gates(reply, {1}, facts)["interdits"] == ["levable"]


def test_directeur_gates_original_blocked_word_is_forbidden(facts):
    reply = json.dumps({"ordre": [{"pr": 1, "raison": "blocked"}]})
    assert mod.directeur_gates(reply, {1}, facts)["interdits"] == ["blocked"]


def test_directeur_gates_original_approuve_word_is_forbidden(facts):
    reply = json.dumps({"ordre": [{"pr": 1, "raison": "approuve"}]})
    assert mod.directeur_gates(reply, {1}, facts)["interdits"] == ["approuve"]


# directeur_order: 37 of 40 modified versions detected
def row(pr, date="2025-01-01", gate=None, verdict="0/1", lifted=False, lane_reply=""):
    return mod.Candidate(pr=pr, kind="review", comment_id="c", auteur="a", date=date,
                         body="body", verdict=verdict, lifted=lifted, lane_reply=lane_reply,
                         gate=gate)


def row_2(pr, date="2025-01-01", gate=None, verdict="0/1", lifted=False, lane_reply=""):
    return mod.Candidate(pr=pr, kind="review", comment_id="c", auteur="a",
                         date=date, body="body", verdict=verdict,
                         lifted=lifted, lane_reply=lane_reply, gate=gate)


def test_directeur_order_off():
    rows = [row(1), row(2)]
    assert mod.directeur_order(rows, {1: "h1", 2: "h2"}, "off") == ([], "off")


def test_directeur_order_llm_passes_and_reports_metadata():
    reply = json.dumps({"ordre": [{"pr": 1, "raison": "`jetons pire point 0/1`"}]})
    meta = {"model_used": "m", "hub": "h", "def_sha256": "sha", "lat_s": 1.5,
            "usage": {"total_tokens": 12}}

    def fake_llm(facts):
        assert facts == facts
        return reply, meta

    with patch.object(mod, "directeur_llm", fake_llm):
        order, note = mod.directeur_order([row(1, gate={"schema": True,
                                                       "verbatim": 5,
                                                       "verbatim_total": 5,
                                                       "missing": []})],
                                          {"1": "abc"}, "llm")
    assert order == [1]
    assert note == (
        "directeur: model=m hub=h def_sha256=sha lat=1.5s "
        "tokens=12 portes=PASS")


def test_directeur_order_mock_mechanical_order():
    rows = [
        row_2(1, "2025-01-02", {"schema": True, "verbatim": 5,
                              "verbatim_total": 5, "missing": []}),
        row_2(2, "2025-01-01", {"schema": True, "verbatim": 5,
                              "verbatim_total": 5, "missing": []}),
        row_2(3, "2025-01-03", {"schema": True, "verbatim": 5,
                              "verbatim_total": 5, "missing": []}, lifted=True),
    ]
    order, note = mod.directeur_order(rows, {1: "h1", 2: "h2", 3: "h3"}, "mock")
    assert order == [2, 1, 3]
    assert note.startswith("directeur=mock")
    assert "def_sha256=" in note
    assert "ordre=mécanique" in note


def test_directeur_order_llm_failure_falls_back_with_warning():
    rows = [
        row_2(1, "2025-01-01", gate={"schema": True, "verbatim": 5,
                                   "verbatim_total": 5, "missing": []}),
        row_2(2, "2025-01-02", gate={"schema": True, "verbatim": 5,
                                   "verbatim_total": 5, "missing": []}),
    ]
    with patch.object(mod, "directeur_llm", side_effect=RuntimeError("boom")):
        order, note = mod.directeur_order(rows, {}, "llm")
    assert order == [1, 2]
    assert note.startswith("⚠️ DIRECTEUR INDISPONIBLE")
    assert "fallback ordre mécanique" in note


def test_directeur_order_llm_non_verbatim_reason_falls_back():
    rows = [
        row_2(1, gate={"schema": True, "verbatim": 5,
                     "verbatim_total": 5, "missing": []}),
        row_2(2, gate={"schema": True, "verbatim": 5,
                     "verbatim_total": 5, "missing": []}),
    ]
    reply = json.dumps({"ordre": [
        {"pr": 1, "raison": "priorité : FERMÉ, 5/5 jetons encore présents au tête"},
        {"pr": 2, "raison": "priorité : FERMÉ, 5/5 jetons encore présents au tête"},
    ]})
    meta = {
        "model_used": "swift",
        "hub": "http://hub",
        "def_sha256": "abc",
        "lat_s": 0.5,
    }
    with patch.object(mod, "directeur_llm", return_value=(reply, meta)):
        order, note = mod.directeur_order(rows, {}, "llm")
    assert order == [1, 2]
    assert note.startswith("⚠️ DIRECTEUR ÉCHUE portes=")
    assert "model=swift" in note
    assert "def_sha256=abc" in note
    assert "lat=0.5s" in note


def test_directeur_order_empty_input_returns_note():
    order, note = mod.directeur_order([], {}, "mock")
    assert order == []
    assert note == "Aucune PR classable : fiches échouées ou non vérifiées."


def test_directeur_order_excludes_pr_with_zero_verbatim_total():
    rows = [
        row_2(1, "2025-01-01", gate={"schema": True, "verbatim": 0,
                                     "verbatim_total": 0, "missing": []}),
        row_2(2, "2025-01-02", gate={"schema": True, "verbatim": 5,
                                     "verbatim_total": 5, "missing": []}),
    ]
    with patch.object(mod, "directeur_llm", return_value=("nope", {})):
        order, note = mod.directeur_order(rows, {}, "llm")
    assert order == [2]
    assert note.startswith("⚠️ DIRECTEUR MÉTADONNÉES INVALIDES")


# directeur_passes: 12 of 12 modified versions detected
def test_directeur_passes_verbatim_boundary_of_one():
    rep = {"json": True, "permutation": True, "verbatim": 1, "verbatim_total": 1, "interdits": False}
    assert mod.directeur_passes(rep) is True


def test_directeur_passes_truthy_non_boolean_values():
    rep = {"json": 1, "permutation": 1, "verbatim": 2, "verbatim_total": 2, "interdits": 0}
    assert mod.directeur_passes(rep) is True


# mechanical_verdict: 29 of 40 modified versions detected
@pytest.fixture
def cache():
    return {}


def make_candidate_2_2(body: str, path: str = "", pr: int = 1, **extra):
    c = mod.Candidate(pr=pr, kind="review", comment_id="cid", auteur="a", date="d",
                      body=body, url="", path=path)
    c.__dict__.update(extra)
    return c


@pytest.fixture
def readable_cache():
    return {
        ("sub/dir/file.py", "sha"): "le `token` est présent",
        ("other/file.py", "sha"): "le `token` est présent",
    }


def test_empty_body_with_empty_fallback_and_no_pr_body_r2(cache):
    c = make_candidate_2_2("", path="", fallback=[])
    out = mod.mechanical_verdict(c, "repo", "sha", cache)
    assert out == ("—",
                   "aucun jeton cité : rien de vérifiable mécaniquement",
                   "—",
                   "—")


def test_no_file_read_but_tokens_exist_reports_uncertain(readable_cache):
    c = make_candidate_2_2("`token`", path="sub/dir/file.py")
    readable_cache[("sub/dir/file.py", "sha")] = None
    out = mod.mechanical_verdict(c, "repo", "sha", readable_cache,
                                 fallback=["sub/dir/file.py", "other/file.py"])
    assert out == ("?",
                   "aucun fichier de la tête lisible pour ce point",
                   "—",
                   "0/1 jeton(s) dans le body de PR, dont 0 absent(s) de la tête")


def test_body_column_shows_longest_stale_token_r3(readable_cache):
    c = make_candidate_2_2("`gone` `still`", path="sub/dir/file.py")
    readable_cache[("sub/dir/file.py", "sha")] = "le `gone` est présent"
    out = mod.mechanical_verdict(c, "repo", "sha", readable_cache,
                                 pr_body="le `gone` et le `still` apparaissent")
    assert out == ("1/2",
                   "jetons cités encore présents à la tête : 1/2 (1 fichier(s) lus) ; ex. `gone`",
                   "file.py @ sha",
                   "2/2 jeton(s) dans le body de PR, dont 1 absent(s) de la tête ; "
                   "ex. `still`")


# pull_files: 6 of 6 modified versions detected
def test_pull_files_skips_removed_files():
    with patch.object(mod, "gh_api", return_value=[
        {"filename": "gone.txt", "status": "removed"},
        {"filename": "kept.txt", "status": "added"},
    ]):
        assert mod.pull_files("repo", 3) == ["kept.txt"]


def test_pull_files_returns_empty_on_gh_api_error():
    with patch.object(mod, "gh_api", side_effect=RuntimeError("boom")):
        assert mod.pull_files("repo", 3) == []


# still_there: 8 of 8 modified versions detected
@pytest.mark.parametrize(
    ("verdict", "expected"),
    [
        ("", -1.0),
        ("none", -1.0),
        ("1", -1.0),
        ("1/", -1.0),
        ("/4", -1.0),
        ("1//2", -1.0),
        ("a/b", -1.0),
        ("1/2/3", -1.0),
        (" 1/4 ", -1.0),
        ("1 /4", -1.0),
        ("1/4 ", -1.0),
        ("1.5/4", -1.0),
        ("-1/4", -1.0),
        ("1/+4", -1.0),
        ("1/-4", -1.0),
        ("1/0", -1.0),
        ("0/0", -1.0),
        ("00/00", -1.0),
    ],
)
def test_still_there_invalid_or_denominator_zero(verdict: str, expected: float) -> None:
    assert mod.still_there(verdict) == expected


def test_still_there_fraction_values() -> None:
    assert mod.still_there("5/5") == 1.0
    assert mod.still_there("0/5") == 0.0
    assert mod.still_there("1/5") == 0.2
