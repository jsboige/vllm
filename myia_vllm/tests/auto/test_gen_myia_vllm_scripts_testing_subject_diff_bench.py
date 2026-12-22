"""Unit tests of `myia_vllm/scripts/testing/subject_diff_bench.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import json
import pathlib
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/subject_diff_bench.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_subject_diff_bench", SOURCE)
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


# in_diff: 4 of 4 modified versions detected
def test_in_diff_handles_empty_diff():
    assert mod.in_diff("abcdefgh", "") is False


def test_in_diff_matches_evidence_when_diff_has_leading_whitespace():
    assert mod.in_diff("abcdefgh", " abcdefgh") is True


# own_floor: 5 of 6 modified versions detected
def make_ablation(a):
    a.dir = str(a.dir)
    return a


@pytest.fixture
def ablation():
    """A calibration-enabled ablation; all helpers are patched in each test."""
    return type("A", (), {"repo": "repo", "freeze": "freeze",
                           "dir": "dir", "calibration": True})()


@pytest.fixture
def calib_file_2(tmp_path):
    """A calibration file with one pair, so a threshold is computed."""
    path = tmp_path / "oos.jsonl"
    pair = {
        "id": "id",
        "sha": "true-sha",
        "decoy": "decoy-sha",
        "diff": "diff text",
        "diff_sha256": "hash",
        "subject_true": "subject",
        "subject_decoy": "decoy",
    }
    path.write_text(
        json.dumps({
            "id": pair["id"],
            "sha": pair["sha"],
            "decoy": pair["decoy"],
            "diff": pair["diff"],
            "diff_sha256": pair["diff_sha256"],
            "subject": pair["subject_true"],
        }),
        encoding="utf-8",
    )
    return path


def test_own_floor_returns_none_without_calibration():
    ablation = make_ablation(type("A", (), {"repo": "repo", "freeze": "freeze",
                                           "dir": "dir", "calibration": None})())
    assert mod.own_floor(ablation, [], {}) is None


def test_own_floor_keeps_a_threshold_of_none_when_the_floor_is_known(
        monkeypatch, ablation, calib_file_2):
    """A threshold of None is reported as None, not as a missing floor."""
    monkeypatch.setattr(mod, "calibration_pairs",
                        lambda repo, freeze, path: [
                            {"true": "subject", "decoy": "decoy", "diff": "diff text"}])
    monkeypatch.setattr(mod, "floors_of",
                        lambda units, labels, pairs: ({"tfidf": 5, "lexical": 3}, None))
    assert mod.own_floor(ablation, [], {}) == (5, None)


# read_voltron: 24 of 40 modified versions detected
@pytest.fixture
def batch_router_2(monkeypatch):
    class Router:
        BATCH_MAX = 2

        @staticmethod
        def key_of(env_file):
            return "key"

        @staticmethod
        def fresh_out(out):
            pathlib.Path(out).write_text("", encoding="utf-8")

        @staticmethod
        def post(body, key, timeout):
            results = []
            for item in body["items"]:
                results.append(dict(
                    classe="mismatch",
                    ligne_cle="delete file",
                    stage="stage",
                    dt_s="dt",
                ))
            return 200, dict(results=results)

    monkeypatch.setattr(mod.title, "router", Router())


def make_arg(tmp_path, reverse=False, max_stage=None, timeout=1):
    return mod.argparse.Namespace(
        env_file="env",
        out=str(tmp_path / "out.jsonl"),
        reverse=reverse,
        max_stage=max_stage,
        timeout=timeout,
    )


def row(id_, subject="update file", diff="delete file\nadd file"):
    return dict(id=id_, subject=subject, diff=diff)


def test_read_voltron_empty_rows(batch_router_2, tmp_path):
    a = make_arg(tmp_path)

    assert mod.read_voltron(a, []) == 0
    assert pathlib.Path(a.out).read_text(encoding="utf-8") == ""


def test_read_voltron_bad_batch_returns_2(monkeypatch, tmp_path):
    class FailingRouter:
        BATCH_MAX = 1

        @staticmethod
        def key_of(env_file):
            return "key"

        @staticmethod
        def fresh_out(out):
            pathlib.Path(out).write_text("", encoding="utf-8")

        @staticmethod
        def post(body, key, timeout):
            return 500, dict(results=[])

    monkeypatch.setattr(mod.title, "router", FailingRouter())
    a = make_arg(tmp_path)
    rows = [row("1")]

    assert mod.read_voltron(a, rows) == 2
    assert pathlib.Path(a.out).read_text(encoding="utf-8") == ""


def test_read_voltron_missing_evidence_returns_1(monkeypatch, batch_router_2, tmp_path):
    class Router:
        BATCH_MAX = 1

        @staticmethod
        def key_of(env_file):
            return "key"

        @staticmethod
        def fresh_out(out):
            pathlib.Path(out).write_text("", encoding="utf-8")

        @staticmethod
        def post(body, key, timeout):
            return 200, dict(results=[dict(
                classe="mismatch",
                ligne_cle="delete file",
                stage="stage",
                dt_s="dt",
            )])

    monkeypatch.setattr(mod.title, "router", Router())
    a = make_arg(tmp_path)
    rows = [row("1", diff="add file\nremove file")]

    assert mod.read_voltron(a, rows) == 1
    assert json.loads(pathlib.Path(a.out).read_text(encoding="utf-8")) == dict(
        id="1", verdict=None, evidence=False, stage="stage"
    )


# through_gate: 7 of 7 modified versions detected
def test_through_gate_accepts_valid_match_with_empty_or_missing_line():
    assert mod.through_gate("match", "", "no diff") == "match"
    assert mod.through_gate(" MATCH ", None, "no diff") == "match"


def test_through_gate_rejects_match_with_unrecognised_verdict_case():
    assert mod.through_gate("MATCHING", "the subject line", "the subject line") is None
