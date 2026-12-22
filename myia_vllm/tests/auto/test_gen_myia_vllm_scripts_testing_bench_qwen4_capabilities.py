"""Unit tests of `myia_vllm/scripts/testing/bench_qwen4_capabilities.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/bench_qwen4_capabilities.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_bench_qwen4_capabilities", SOURCE)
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


# grade_json: 39 of 40 modified versions detected
@pytest.fixture
def r_factory():
    def make(content):
        return {"content": content}

    return make


def test_grade_json_obj2_accepts_exact_object(r_factory):
    r = r_factory(json.dumps({"nom": "Alice", "age": 30}))
    assert mod.grade_json("obj2", r) is True


def test_grade_json_obj2_rejects_bool_as_age(r_factory):
    r = r_factory(json.dumps({"nom": "Alice", "age": True}))
    assert mod.grade_json("obj2", r) is False


def test_grade_json_arr3_accepts_three_valid_items(r_factory):
    payload = [
        {"id": 1, "tag": "a", "ok": True},
        {"id": 2, "tag": "b", "ok": False},
        {"id": 3, "tag": "c", "ok": True},
    ]
    r = r_factory(json.dumps(payload))
    assert mod.grade_json("arr3", r) is True


def test_grade_json_arr3_rejects_wrong_length(r_factory):
    r = r_factory(json.dumps([{"id": 1, "tag": "a", "ok": True}]))
    assert mod.grade_json("arr3", r) is False


def test_grade_json_nested_accepts_full_structure(r_factory):
    payload = {
        "user": {"name": "Alice", "roles": ["a", "b", "c"]},
        "active": True,
    }
    r = r_factory(json.dumps(payload))
    assert mod.grade_json("nested", r) is True


def test_grade_json_nested_rejects_active_not_true(r_factory):
    payload = {
        "user": {"name": "Alice", "roles": ["a", "b", "c"]},
        "active": "yes",
    }
    r = r_factory(json.dumps(payload))
    assert mod.grade_json("nested", r) is False


def test_grade_json_exact_accepts_ok_true(r_factory):
    r = r_factory(json.dumps({"ok": True}))
    assert mod.grade_json("exact", r) is True


def test_grade_json_unknown_kind_returns_false(r_factory):
    r = r_factory(json.dumps({"ok": True}))
    assert mod.grade_json("unknown", r) is False


# grade_long: 13 of 13 modified versions detected
@pytest.mark.parametrize(
    ("kind", "content", "expected"),
    [
        ("l1", "ZX-4471", True),
        ("l1", "zx-4471", False),
        ("l1", "ZX-4472", False),
        ("l1", "", False),
        ("l2", "The value is 262.", True),
        ("l2", "262", True),
        ("l2", "2620", False),
        ("l2", "2622", False),
        ("l2", "1262", False),
        ("l2", "262,262", True),
        ("l2", "", False),
        ("l3", "ZX-4471 and 262", False),
        ("l2", "262", True),
    ],
)
def test_grade_long(kind, content, expected):
    assert mod.grade_long(kind, {"content": content}) is expected


def test_grade_long_rejects_non_string_content():
    with pytest.raises(TypeError):
        mod.grade_long("l1", {"content": None})


# grade_num: 40 of 40 modified versions detected
@pytest.fixture
def responses():
    return {
        "r1": {"content": "answer is 103"},
        "r1_no": {"content": "answer is 1030"},
        "r2": {"content": "the number 24"},
        "r2_240": {"content": "the number 240"},
        "r2_124": {"content": "the number 124"},
        "r3": {"content": "FRIDAY"},
        "r3_vendredi": {"content": "vendredi"},
        "r3_monday": {"content": "monday"},
        "r4": {"content": "score is 8.05"},
        "r4_comma": {"content": "score is 8,05"},
        "r4_precise": {"content": "score is 8.04672"},
        "r4_other": {"content": "score is 8.0"},
        "r5": {"content": "the answer is non"},
        "r5_no": {"content": "the answer is no"},
        "r5_nope": {"content": "the answer is nope"},
        "r6": {"content": "the value is 27"},
        "r6_270": {"content": "the value is 270"},
        "unknown": {"content": "some content"},
    }


def test_grade_num_r1_true(responses):
    assert mod.grade_num("r1", responses["r1"]) is True


def test_grade_num_r2_boundary(responses):
    assert mod.grade_num("r2", responses["r2"]) is True
    assert mod.grade_num("r2", responses["r2_240"]) is False
    assert mod.grade_num("r2", responses["r2_124"]) is False


def test_grade_num_r3_case_insensitive(responses):
    assert mod.grade_num("r3", responses["r3"]) is True
    assert mod.grade_num("r3", responses["r3_vendredi"]) is True
    assert mod.grade_num("r3", responses["r3_monday"]) is False


def test_grade_num_r4_forms(responses):
    assert mod.grade_num("r4", responses["r4"]) is True
    assert mod.grade_num("r4", responses["r4_comma"]) is True
    assert mod.grade_num("r4", responses["r4_precise"]) is True
    assert mod.grade_num("r4", responses["r4_other"]) is False


def test_grade_num_r5_non_no(responses):
    assert mod.grade_num("r5", responses["r5"]) is True
    assert mod.grade_num("r5", responses["r5_no"]) is True
    assert mod.grade_num("r5", responses["r5_nope"]) is False


def test_grade_num_r6_boundary(responses):
    assert mod.grade_num("r6", responses["r6"]) is True
    assert mod.grade_num("r6", responses["r6_270"]) is False


def test_grade_num_unknown_kind_false(responses):
    assert mod.grade_num("r7", responses["unknown"]) is False


# has_city: 4 of 4 modified versions detected
@pytest.fixture
def calls():
    return [
        {"args": {"city": "Shanghai"}},
        {"args": {"q": "Paris"}},
    ]


def test_has_city_true_when_json_contains_city(calls):
    assert mod.has_city(calls, "shanghai") is True


def test_has_city_handles_escaped_unicode_city():
    calls = [{"args": {"city": "北京"}}]
    assert mod.has_city(calls, "北京") is True
    assert mod.has_city(calls, "beijing") is False


# load_key: 10 of 13 modified versions detected
@pytest.fixture
def env_file(tmp_path):
    return tmp_path / "env"


def test_load_key_handles_single_quotes_and_equals_in_value(env_file):
    env_file.write_text(
        "VLLM_API_KEY_MEDIUM='a=b'\n",
        encoding="utf-8",
    )
    assert mod.load_key(env_file) == "a=b"


def test_load_key_skips_empty_and_blank_lines(env_file):
    env_file.write_text(
        "\n\n"
        "   \n"
        "VLLM_API_KEY_MEDIUM=secret\n"
        "\n",
        encoding="utf-8",
    )
    assert mod.load_key(env_file) == "secret"


def test_load_key_handles_replacement_for_invalid_utf8(env_file):
    env_file.write_bytes(
        b'VLLM_API_KEY_MEDIUM=secret\xff\xff\n',
    )
    assert mod.load_key(env_file) == "secret\ufffd\ufffd"
