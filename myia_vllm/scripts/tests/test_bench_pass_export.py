"""Tests for the verdict-only export of bench passes."""

import importlib.util
import json
from pathlib import Path

import pytest

TESTING = Path(__file__).resolve().parents[1] / "testing"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, TESTING / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def exporter():
    return load_module("bench_pass_export")


@pytest.fixture(scope="module")
def headroom():
    return load_module("bench_headroom")


def write_pass(path, records):
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
    return path


def records():
    return [
        {"meta": True, "profile": "sense_fleet", "seed": 42, "max_tokens": 8192, "served": "m"},
        {"id": "q01", "section": "qa", "ok": True, "finish": "stop", "content": "secret answer text",
         "detail": "oracle detail", "completion_tokens": 12, "prompt_tokens": 30, "seconds": 1.5,
         "reasoning_chars": 4},
        {"id": "c01", "section": "code", "ok": False, "finish": "length", "content": "more text",
         "completion_tokens": 900, "prompt_tokens": 60, "seconds": 9.0, "reasoning_chars": 0},
        {"id": "p_n1", "section": "perf", "ok": True, "agg_tok_s": 120.0},
        {"summary": True, "profile": "sense_fleet", "passed": 1, "total": 2, "truncated": 1, "skipped": 0,
         "minutes": 0.2, "by_section": {"qa": [1, 1], "code": [0, 1]}},
    ]


def test_export_keeps_the_verdicts_and_drops_the_model_text(exporter, headroom, tmp_path, capsys):
    src = write_pass(tmp_path / "pass.jsonl", records())
    out = tmp_path / "out"
    assert exporter.main(["--out", str(out), "m-s42=" + str(src)]) == 0
    assert "EXPORT m-s42" in capsys.readouterr().out
    rows = [json.loads(line) for line in (out / "m-s42.jsonl").read_text(encoding="utf-8").splitlines()]
    header, items, summary = rows[0], rows[1:-1], rows[-1]
    assert header["export"] is True and header["seed"] == 42 and header["source"] == "pass.jsonl"
    assert [r["id"] for r in items] == ["q01", "c01"]
    assert all(r["pass"] == "m-s42" for r in rows)
    assert all("content" not in r and "detail" not in r for r in items)
    assert summary["summary"] is True and summary["passed"] == 1
    # the headroom reader scores the export exactly as the source pass
    assert headroom.score(headroom.load(out / "m-s42.jsonl")) == headroom.score(headroom.load(src)) == 1


def test_export_pairs_with_another_exported_pass(exporter, headroom, tmp_path):
    a = write_pass(tmp_path / "a.jsonl", records())
    other = records()
    other[1]["ok"] = False
    other[2]["ok"] = True
    b = write_pass(tmp_path / "b.jsonl", other)
    out = tmp_path / "out"
    exporter.main(["--out", str(out), "a=" + str(a), "b=" + str(b)])
    pa, pb = headroom.load(out / "a.jsonl"), headroom.load(out / "b.jsonl")
    assert headroom.pair(pa, pb) == dict(total=2, union=2, intersection=0, only_a=["q01"],
                                         only_b=["c01"], both_fail=[])


def test_export_refuses_a_pass_without_a_label(exporter, tmp_path):
    with pytest.raises(SystemExit):
        exporter.main(["--out", str(tmp_path), str(write_pass(tmp_path / "a.jsonl", records()))])
