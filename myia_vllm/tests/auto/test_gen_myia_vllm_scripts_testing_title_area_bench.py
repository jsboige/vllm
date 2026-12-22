"""Unit tests of `myia_vllm/scripts/testing/title_area_bench.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/title_area_bench.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_title_area_bench", SOURCE)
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


# load_pulls: 9 of 9 modified versions detected
def _write_prs(tmp_path: Path, prs):
    path = tmp_path / "pulls.json"
    path.write_text(json.dumps(prs), encoding="utf-8")
    return path


def test_load_pulls_skips_non_dict_and_missing_number(tmp_path: Path):
    path = _write_prs(tmp_path, [
        "not-a-dict",
        {"title": "no number"},
        {"number": None, "title": "null number"},
        {"number": 1, "title": "kept"},
        {"number": 2, "title": "kept"},
    ])

    prs, files = mod.load_pulls([str(path)])

    assert prs == {1: {"number": 1, "title": "kept"}, 2: {"number": 2, "title": "kept"}}
    assert files == [str(path)]


def test_load_pulls_globs_match_sorted_and_uses_all_files(tmp_path: Path):
    first = tmp_path / "09.json"
    second = tmp_path / "01.json"
    first.write_text(json.dumps([{"number": 1, "title": "09"}]))
    second.write_text(json.dumps([{"number": 2, "title": "01"}]))

    prs, files = mod.load_pulls([str(tmp_path / "*.json")])

    assert prs == {1: {"number": 1, "title": "09"}, 2: {"number": 2, "title": "01"}}
    assert files == [str(second), str(first)]


# single_area_prs: 27 of 37 modified versions detected
def _pr(number, merged_at="2024-01-01", sha="abc", title="t"):
    return {
        "merged_at": merged_at,
        "merge_commit_sha": sha,
        "title": title,
    }


@pytest.fixture
def files_of():
    seen = []

    def fake(repo, sha):
        seen.append(sha)
        return ["b", "a"]

    yield fake
    seen.clear()


def test_multi_area_is_excluded(tmp_path):
    prs = {"pr-1": {"merged_at": "2024-01-01", "merge_commit_sha": "abc",
                    "title": "first"}}
    mod.files_of = lambda repo, sha: ["CLAUDE.md", "myia_vllm/configs/x"]

    rows, excluded = mod.single_area_prs(prs, tmp_path, lambda sha: "keep")

    assert rows == []
    assert excluded == {"multi_area": 1}


def test_other_place_reason_is_excluded_r1(tmp_path, files_of):
    prs = {
        "pr-1": _pr(1, sha="abc"),
        "pr-2": _pr(2, sha="abc", title="second"),
    }
    rows, excluded = mod.single_area_prs(prs, tmp_path, lambda sha: "skip")

    assert rows == []
    assert excluded == {"skip": 2}


def test_empty_merge_sha_is_absent_from_clone(tmp_path, files_of):
    prs = {"pr-1": _pr(1, sha="")}
    rows, excluded = mod.single_area_prs(prs, tmp_path, lambda sha: "keep")

    assert rows == []
    assert excluded == {"absent_from_clone": 1}


def test_empty_files_is_excluded(tmp_path, files_of):
    prs = {"pr-1": _pr(1)}
    mod.files_of = lambda repo, sha: []

    rows, excluded = mod.single_area_prs(prs, tmp_path, lambda sha: "keep")

    assert rows == []
    assert excluded == {"no_files": 1}


def test_non_merge_is_excluded(tmp_path, files_of):
    prs = {"pr-1": _pr(1)}
    mod.files_of = lambda repo, sha: None

    rows, excluded = mod.single_area_prs(prs, tmp_path, lambda sha: "keep")

    assert rows == []
    assert excluded == {"not_a_merge": 1}
