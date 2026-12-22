"""Unit tests of `myia_vllm/scripts/testing/voltron_harness_server.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/voltron_harness_server.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_voltron_harness_server", SOURCE)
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


# _caller_key: 7 of 7 modified versions detected
def test_caller_key_collisions_are_impossible_for_one_char_input():
    one_chars = [chr(code) for code in range(0x20, 0x80)]
    keys = {mod._caller_key(ch) for ch in one_chars}
    assert len(keys) == len(one_chars)


def test_caller_key_escaped_middle_is_no_extra_separator():
    assert mod._caller_key("_") == "_5f_"
    assert mod._caller_key("__") == "_5f__5f_"
    assert mod._caller_key("_5f_") == "_5f_5f_5f_"


# _cap_note: 6 of 6 modified versions detected
@pytest.mark.parametrize(
    "cap,expected",
    [
        ("a",
         " (plafond max_stage='a' demandé : second lecteur et "
         "coordinateur non appelés)"),
        ("b",
         " (plafond max_stage='b' demandé : coordinateur non appelé)"),
        ("c",
         " (plafond max_stage='b' demandé : coordinateur non appelé)"),
        ("",
         " (plafond max_stage='b' demandé : coordinateur non appelé)"),
        ("max_stage",
         " (plafond max_stage='b' demandé : coordinateur non appelé)"),
        (None,
         " (plafond max_stage='b' demandé : coordinateur non appelé)"),
    ],
)
def test_cap_note_matches_requested_stage(cap, expected):
    assert mod._cap_note(cap) == expected


def test_cap_note_a_is_exactly_one_string():
    note = mod._cap_note("a")

    assert isinstance(note, str)
    assert note.startswith(" (plafond max_stage='a'")
    assert note.endswith("coordinateur non appelés)")


# _enum_reachable: 11 of 11 modified versions detected
def test_enum_reachable_bool_always_reachable():
    assert mod._enum_reachable(True, "") is True
    assert mod._enum_reachable(False, "") is True


def test_enum_reachable_empty_input():
    assert mod._enum_reachable(True, "") is True
    assert mod._enum_reachable(None, "") is True
    assert mod._enum_reachable("x", "") is False
    assert mod._enum_reachable(1, "") is False
    assert mod._enum_reachable({}, "") is True


# _fallback_budget: 16 of 16 modified versions detected
@pytest.fixture
def restore_cap(monkeypatch):
    original = mod.FALLBACK_JOB_CAP
    monkeypatch.setattr(mod, "FALLBACK_JOB_CAP", 64)
    yield
    monkeypatch.setattr(mod, "FALLBACK_JOB_CAP", original)


def test_fallback_budget_zero_cap_always_allows(restore_cap):
    with patch.dict(mod.__dict__, {"FALLBACK_JOB_CAP": 0}):
        job = {"fallback_used": 1000}
        assert mod._fallback_budget(job) is True
        assert job["fallback_used"] == 1001


def test_fallback_budget_cap_one_allows_each_new_dict(restore_cap, monkeypatch):
    monkeypatch.setattr(mod, "FALLBACK_JOB_CAP", 1)
    assert mod._fallback_budget({}) is True
    assert mod._fallback_budget({}) is True
    assert mod._fallback_budget({}) is True


def test_fallback_budget_cap_one_allows_non_dict(restore_cap, monkeypatch):
    monkeypatch.setattr(mod, "FALLBACK_JOB_CAP", 1)
    assert mod._fallback_budget("job") is True


def test_fallback_budget_cap_one_rejects_used_count_one(restore_cap, monkeypatch):
    monkeypatch.setattr(mod, "FALLBACK_JOB_CAP", 1)
    job = {"fallback_used": 1, "name": "x"}
    assert mod._fallback_budget(job) is False
    assert job == {"fallback_used": 1, "name": "x"}


# _first_json_value: 4 of 4 modified versions detected
def test_empty_text_returns_none():
    assert mod._first_json_value("", "{") is None
    assert mod._first_json_value("", "[") is None


def test_brace_opener_skips_unparseable_candidates_until_valid():
    text = '{not json} {"a": 1}'
    assert mod._first_json_value(text, "{") == {"a": 1}


# _header: 7 of 7 modified versions detected
def test_header_none_returns_empty_string():
    assert mod._header(None, "X-Foo") == ""


def test_header_case_insensitive_mapping():
    headers = {"x-foo": "bar"}
    assert mod._header(headers, "X-Foo") == "bar"
    assert mod._header(headers, "x-foo") == "bar"
    assert mod._header(headers, "X-FoO") == "bar"


def test_header_empty_mapping_returns_empty_string():
    assert mod._header({}, "X-Foo") == ""


# _motifs_milliers: 30 of 38 modified versions detected
@pytest.mark.parametrize(
    "v",
    [
        "1e3",
        "1E3",
        "1.25e4",
        "1 250e3",
        "1250E-3",
        "1e+3",
    ],
)
def test_motifs_milliers_rejects_scientific_notation(v):
    assert mod._motifs_milliers(v) == []


def test_motifs_milliers_rejects_negative_sign_for_small_value():
    assert mod._motifs_milliers(-999) == []


def test_motifs_milliers_formats_decimal_without_trailing_zeroes():
    assert mod._motifs_milliers(1250.500) == ["1[\\ \xa0\u202f\u2009]+250[.,]5"]
    assert mod._motifs_milliers(1234.5678) == ["1[\\ \xa0\u202f\u2009]+234[.,]5678"]


# _number_in_data: 7 of 7 modified versions detected
@pytest.fixture
def matcher():
    return mod._bornes_nombre


def test_decimal_separator_dot_and_comma(matcher):
    assert mod._number_in_data(1250.5, "Le montant est 1250,5 euros.")
    assert mod._number_in_data(1250.5, "Le montant est 1250.5 euros.")
    assert not mod._number_in_data(1250.5, "Le montant est 12505 euros.")
    assert not mod._number_in_data(1250.5, "Le montant est 125050 euros.")


def test_comma_not_million_separator(matcher):
    assert mod._number_in_data(1250, "Le montant est 1 250 euros.")
    assert not mod._number_in_data(1250, "Le montant est 1,250 euros.")


# _spec_ok: 39 of 40 modified versions detected
def test_spec_ok_empty_spec_returns_true():
    assert mod._spec_ok({}, "anything") is True


def test_spec_ok_rejects_non_integer_type_for_integer():
    assert mod._spec_ok({"type": "integer"}, "3") is False


def test_spec_ok_rejects_wrong_types_for_number_boolean_and_string():
    assert mod._spec_ok({"type": "number"}, "1") is False
    assert mod._spec_ok({"type": "boolean"}, 1) is False
    assert mod._spec_ok({"type": "string"}, 1) is False


def test_spec_ok_accepts_enum_bool_and_number_equivalence():
    assert mod._spec_ok({"enum": [True]}, 1) is False
    assert mod._spec_ok({"enum": [True]}, True) is True
    assert mod._spec_ok({"enum": [1]}, 1.0) is True


def test_spec_ok_non_string_value_cannot_match_pattern():
    assert mod._spec_ok({"pattern": "3"}, 3) is False
    assert mod._spec_ok({"pattern": "3"}, None) is False


# extract_spec: 40 of 40 modified versions detected
def test_extract_spec_unknown_field_returns_error_message():
    assert mod.extract_spec({"other": {"type": "string"}}, {"spec"}) == (
        None,
        "spec: champ 'other' absent de 'fields'",
    )


def test_extract_spec_empty_field_value_returns_error_message():
    assert mod.extract_spec({"spec": {}}, {"spec"}) == (
        None,
        "spec['spec'] = objet non vide {type|enum|pattern} requis",
    )


def test_extract_spec_rejects_unknown_keys_inside_field():
    assert mod.extract_spec(
        {"spec": {"type": "string", "unknown": True}},
        {"spec"},
    ) == (
        None,
        "spec['spec']: clés inconnues ['unknown']",
    )


def test_extract_spec_accepts_multiple_known_fields():
    raw = {
        "a": {"type": "string"},
        "b": {"enum": ["x"]},
        "c": {"pattern": "^y$"},
    }
    spec, error = mod.extract_spec(raw, {"a", "b", "c"})
    assert error is None
    assert spec["a"] == {"type": "string"}
    assert spec["b"] == {"enum": ["x"]}
    assert spec["c"]["pattern"].match("y") is not None


def test_extract_spec_rejects_invalid_type_enum_and_pattern():
    assert mod.extract_spec(
        {"spec": {"type": "object"}}, {"spec"}
    ) == (
        None,
        "spec['spec'].type doit être ['boolean', 'integer', 'number', 'string']",
    )
    assert mod.extract_spec(
        {"spec": {"enum": []}}, {"spec"}
    ) == (
        None,
        "spec['spec'].enum = liste non vide",
    )
    assert mod.extract_spec(
        {"spec": {"pattern": ""}}, {"spec"}
    ) == (
        None,
        "spec['spec'].pattern = chaîne non vide",
    )
    assert mod.extract_spec(
        {"spec": {"pattern": "["}}, {"spec"}
    ) == (
        None,
        "spec['spec'].pattern invalide: unterminated character set at position 0",
    )


def test_extract_spec_rejects_non_dict_and_accepts_none():
    assert mod.extract_spec([], {"spec"}) == (
        None,
        "'spec' = objet {champ: {type|enum|pattern}}",
    )
    assert mod.extract_spec("spec", {"spec"}) == (
        None,
        "'spec' = objet {champ: {type|enum|pattern}}",
    )
    assert mod.extract_spec(None, {"spec"}) == ({}, None)


# last_user_text: 18 of 19 modified versions detected
def test_last_user_text_returns_none_without_user_message():
    assert mod.last_user_text([]) is None
    assert mod.last_user_text([{"role": "assistant", "content": "a"}]) is None


def test_last_user_text_falls_back_to_empty_string_for_non_str_content():
    assert mod.last_user_text([{"role": "user", "content": 42}]) == ""
    assert mod.last_user_text([{"role": "user"}]) == ""


def test_last_user_text_break_does_not_skip_earlier_user_messages():
    messages = [
        {"role": "user", "content": "first"},
        {"role": "user", "content": "second"},
    ]
    assert mod.last_user_text(messages) == "second"


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ([{"type": "text", "text": "a"}, {"type": "text", "text": "b"}], "a\nb"),
        ([{"type": "text", "text": None}, {"type": "text", "text": "b"}], "\nb"),
        ([{"type": "text", "text": "a"}, {"type": "text", "text": None}], "a\n"),
        ([{"type": "text", "text": "a"}, {"type": "text", "text": ""}], "a\n"),
        ([{"type": "text", "text": "a"}, {"type": "image", "text": "x"}], "a"),
        ([{"type": "image", "text": "x"}, {"type": "text", "text": "a"}], "a"),
        ([{"type": "text", "text": "a"}, {"type": "text", "text": "b"},
          {"type": "text", "text": "c"}], "a\nb\nc"),
        ([{"type": "text", "text": "a"}, {"type": "text", "text": "b"},
          {"type": "text", "text": "c"}, {"type": "text", "text": "d"}],
         "a\nb\nc\nd"),
        ([], ""),
    ],
)
def test_last_user_text_content_list_joiner_and_fallback(content, expected):
    assert mod.last_user_text(
        [{"role": "user", "content": content}]
    ) == expected
