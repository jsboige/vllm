"""Unit tests of `myia_vllm/scripts/testing/s1_stagnation.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/s1_stagnation.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_s1_stagnation", SOURCE)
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


# cited_ids: 5 of 5 modified versions detected
@pytest.fixture
def known_ids():
    unit = {
        "title": "Hello world",
        "body": "One two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twenty one twenty two twenty three twenty four twenty five twenty six twenty seven twenty eight twenty nine thirty",
        "comments": [{"body": "A comment body"}],
        "reviews": [{"body": "A review body"}],
    }
    ids = [prefix for prefix, _ in mod.passages(unit)]
    return ids, unit


def test_cited_ids_handles_missing_evidence_ids(known_ids):
    _, unit = known_ids
    for output in ({}, {"evidence_ids": None}):
        assert mod.cited_ids(unit, output) == []


def test_cited_ids_does_not_match_title_when_only_body_exists(known_ids):
    _, unit = known_ids
    unit["title"] = ""
    output = {"evidence_ids": ["T", "B1"]}
    assert mod.cited_ids(unit, output) == ["B1"]


# copied_share: 8 of 9 modified versions detected
@pytest.fixture
def long_draft():
    return "0123456789" * 2


def test_copied_share_boundary_len_twenty_full_match(long_draft):
    unit = {"body": long_draft}
    assert mod.copied_share(long_draft[:20], unit) == 20 / 20


def test_copied_share_boundary_len_nineteen_full_match(long_draft):
    unit = {"body": long_draft}
    assert mod.copied_share(long_draft[:19], unit) == 1.0


def test_copied_share_boundary_len_twenty_no_match(long_draft):
    unit = {"body": "unrelated content only"}
    assert mod.copied_share(long_draft, unit) == 0.0


# is_closed: 6 of 6 modified versions detected
def test_is_closed_closed_state_with_merged_false():
    assert mod.is_closed({"state": "closed", "merged": False}) is True


def test_is_closed_merged_truthiness_uses_bool():
    assert mod.is_closed({"state": "open", "merged": 1}) is True
    assert mod.is_closed({"state": "open", "merged": 0}) is False
    assert mod.is_closed({"state": "open", "merged": "yes"}) is True
    assert mod.is_closed({"state": "open", "merged": "no"}) is True
    assert mod.is_closed({"state": "open", "merged": None}) is False


# secret_headers: 15 of 17 modified versions detected
@pytest.fixture
def env_file(tmp_path):
    path = tmp_path / "env"
    return path


def test_secret_headers_empty_inputs_returns_empty_dict():
    assert mod.secret_headers(None, None) == {}
    assert mod.secret_headers("", "") == {}
    assert mod.secret_headers("", "TOKEN") == {}
    assert mod.secret_headers("env", "") == {}


def test_secret_headers_raises_system_exit_with_message_when_absent(env_file):
    path = env_file
    path.write_text("OTHER=other\n", encoding="utf-8")

    with pytest.raises(SystemExit) as exc_info:
        mod.secret_headers(str(path), "TOKEN")

    assert exc_info.value.code == "TOKEN absent from %s" % str(path)


def test_secret_headers_reads_value_containing_equal_signs(env_file):
    path = env_file
    path.write_text('TOKEN=one=two\n', encoding="utf-8")

    assert mod.secret_headers(str(path), "TOKEN") == {"Authorization": "Bearer one=two"}


def test_secret_headers_uses_replacement_for_invalid_utf8_bytes(env_file):
    path = env_file
    path.write_bytes(b'TOKEN=\xff\xfe\n')

    assert mod.secret_headers(str(path), "TOKEN") == {
        "Authorization": "Bearer \ufffd\ufffd",
    }


# thread_parts: 13 of 13 modified versions detected
def test_thread_parts_empty_input():
    assert mod.thread_parts({}) == []


def test_thread_parts_comments_before_reviews():
    unit = {
        "title": "Title",
        "body": "Body",
        "comments": [{"body": "Comment"}],
        "reviews": [{"body": "Review"}],
    }
    assert mod.thread_parts(unit) == ["Title", "Body", "Comment", "Review"]
