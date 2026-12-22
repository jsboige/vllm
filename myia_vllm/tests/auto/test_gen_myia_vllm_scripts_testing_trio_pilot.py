"""Unit tests of `myia_vllm/scripts/testing/trio_pilot.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/trio_pilot.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_trio_pilot", SOURCE)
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


# _int: 8 of 8 modified versions detected
def test_int_rejects_non_numeric_values():
    for value in (None, True, False, [], {}, object()):
        assert mod._int(value) is None


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, 1),
        (0, 0),
        (-1, -1),
        (10**50, 10**50),
        (None, None),
        (True, None),
        (False, None),
        (1.0, 1),
        (0.0, 0),
        (-2.0, -2),
        (1.5, None),
        (-0.5, None),
        (2.5, None),
        ("1", 1),
        ("-1", -1),
        ("  -12  ", -12),
        ("+1", None),
        ("1.0", None),
        ("", None),
        (" ", None),
        ("- 1", None),
        ("1-1", None),
        ("1a", None),
        ("a1", None),
        ("\t-7\n", -7),
        ("  +7  ", None),
    ],
)
def test_int_accepts_ints_and_valid_values(value, expected):
    assert mod._int(value) == expected


# door_rows: 9 of 10 modified versions detected
@pytest.fixture
def directory(tmp_path):
    return str(tmp_path)


def test_door_rows_missing_register_is_empty(directory):
    assert mod.door_rows(directory, 0) == []


def test_door_rows_empty_file_is_empty(directory):
    path = Path(directory) / "door-1.jsonl"
    path.write_bytes(b"")
    assert mod.door_rows(directory, 1) == []


def test_door_rows_invalid_json_reports_error(directory):
    path = Path(directory) / "door-9.jsonl"
    path.write_text("é" * 300, encoding="utf-8")
    with pytest.raises(mod.TraceError) as exc:
        mod.door_rows(directory, 9)
    assert str(exc.value) == (
        "%s : ligne illisible (JSONDecodeError('Expecting value: line 1 column 1 (char 0)'))"
        % path
    )


def test_door_rows_later_non_dict_object_is_reported(directory):
    path = Path(directory) / "door-10.jsonl"
    path.write_text(
        '{"ok": true}\n'
        "[1, 2]\n"
        "\n"
        "null\n"
        '"text"\n'
        "123\n"
        "true\n"
        "7\n",
        encoding="utf-8",
    )
    with pytest.raises(mod.TraceError) as exc:
        mod.door_rows(directory, 10)
    assert str(exc.value) == (
        "%s : ligne 2 : pas un objet" % path
    )


# load_baseline: 6 of 9 modified versions detected
@pytest.fixture
def empty_trace(tmp_path):
    path = tmp_path / "stageA-1.jsonl"
    path.write_text("", encoding="utf-8")
    return path


def test_load_baseline_empty_file_returns_empty_records(tmp_path):
    directory = tmp_path / "dir"
    directory.mkdir(parents=True, exist_ok=True)
    trace_path = directory / "stageA-1.jsonl"
    trace_path.touch()

    assert mod.load_baseline("1=" + str(directory)) == (
        {"1": {}},
        0,
        0,
    )


def test_load_baseline_empty_trace_has_no_records(tmp_path, empty_trace):
    directory = tmp_path / "dir"
    directory.mkdir(parents=True, exist_ok=True)
    empty_trace.rename(directory / "stageA-1.jsonl")

    assert mod.load_baseline("1=" + str(directory)) == (
        {"1": {}},
        0,
        0,
    )


# requests_of: 6 of 6 modified versions detected
@pytest.fixture
def call():
    return {"probe": None, "response": None}


def test_requests_of_empty_input_is_zero():
    assert mod.requests_of({}) == 0


def test_requests_of_both_probes_and_response_is_two(call):
    call["probe"] = "any probe"
    call["response"] = "any response"
    assert mod.requests_of(call) == 2


# reservation_twins: 5 of 6 modified versions detected
@pytest.fixture
def path(tmp_path):
    path = tmp_path / "trace.jsonl"
    path.write_text("", encoding="utf-8")
    return path


def write_lines(tmp_path, lines):
    path = tmp_path / "trace.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_reservation_twins_ignores_empty_and_non_reservation_rows(tmp_path):
    path = write_lines(
        tmp_path,
        [
            "",
            "   ",
            json.dumps({"event": "request", "launch": "abc", "task": "t", "kind": "k", "attempt": 1}),
            json.dumps({"event": "done", "launch": "abc", "task": "t", "kind": "k", "attempt": 1}),
            json.dumps({"task": "t"}),
        ],
    )
    assert mod.reservation_twins(path) == [
        ("launch", "abc", "t", "k", 1),
    ]


def test_reservation_twins_error_message_keeps_short_exception_whole(path):
    path.write_text("not json", encoding="utf-8")
    with pytest.raises(mod.TraceError) as exc:
        mod.reservation_twins(path)
    assert str(exc.value) == (
        str(path) + " : ligne illisible (JSONDecodeError('Expecting value: line 1 column 1 (char 0)'))"
    )


# shown_text: 18 of 19 modified versions detected
def make_record(content=""):
    return {"calls": [{"response": {"finish_reason": "stop", "content": content}}]}


def test_shown_text_returns_marker_for_none_record():
    assert mod.shown_text(None) == "(no answer delivered)"


def test_shown_text_returns_marker_for_truncated_last_response():
    record = {
        "calls": [
            {
                "response": {
                    "content": "text",
                    "finish_reason": "length",
                }
            }
        ]
    }
    assert mod.shown_text(record) == "(no answer delivered)"


def test_shown_text_collapses_whitespace_before_truncating():
    raw = "a   b\n\tc " + "d" * 100
    collapsed = " ".join(raw.split())
    assert mod.shown_text(make_record(raw)) == collapsed[:mod.SHOWN_CHARS]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("", "(empty answer)"),
        ("   ", "(empty answer)"),
        ("\n\t ", "(empty answer)"),
        ("hello", "hello"),
        ("a" * mod.SHOWN_CHARS, "a" * mod.SHOWN_CHARS),
        ("a" * (mod.SHOWN_CHARS + 1), "a" * mod.SHOWN_CHARS),
    ],
)
def test_shown_text_returns_empty_or_truncated_text(raw, expected):
    assert mod.shown_text(make_record(raw)) == expected


def test_shown_text_keeps_non_ascii_answer_unescaped():
    record = make_record("prefix\n{\"answer\": \"café 🎉\"}")
    assert mod.shown_text(record) == json.dumps(
        "café 🎉", ensure_ascii=False, sort_keys=True
    )


def test_shown_text_sorts_json_object_keys():
    record = make_record('{"answer": {"z": 1, "a": 2}}')
    assert mod.shown_text(record) == json.dumps(
        {"z": 1, "a": 2}, ensure_ascii=False, sort_keys=True
    )


# slot_dirs: 3 of 4 modified versions detected
def test_slot_dirs_last_duplicate_wins():
    assert mod.slot_dirs(["a=first", "a=second"]) == {"a": "second"}


def test_slot_dirs_accepts_any_iterable_of_strings():
    assert mod.slot_dirs(iter(["x=1", "y=2"])) == {"x": "1", "y": "2"}


# task_body: 11 of 11 modified versions detected
def test_task_body_without_source_or_candidate_order():
    task = {"instruction": "Read the text.", "candidates": {"a": "Alpha", "b": "Beta"}}
    assert mod.task_body(task) == "Read the text."


def test_task_body_appends_source_before_answer_labels():
    task = {
        "instruction": "Summarize.",
        "source": "Original text.",
        "candidates": {"a": "Alpha", "b": "Beta"},
        "candidate_order": ["b", "a"],
    }
    assert mod.task_body(task) == (
        "Summarize.\n\n"
        "Original text.\n\n"
        "Answer b: Beta\n\n"
        "Answer a: Alpha"
    )
