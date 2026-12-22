"""Unit tests of `myia_vllm/scripts/testing/logit_kl_gate.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/logit_kl_gate.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_logit_kl_gate", SOURCE)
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


# _load_prompts: 10 of 10 modified versions detected
@pytest.fixture
def tmp_prompt_file(tmp_path: Path) -> Path:
    path = tmp_path / "prompts.jsonl"
    path.write_text(
        '{"id": "a", "prompt": "prompt a"}\n'
        "\n"
        '{"id": "b", "prompt": "prompt b"}\n',
        encoding="utf-8",
    )
    return path


def test_load_prompts_empty_string_uses_defaults() -> None:
    assert mod._load_prompts("") == mod.DEFAULT_PROMPTS


def test_load_prompts_preserves_order_and_skips_blank_lines(tmp_prompt_file: Path) -> None:
    assert mod._load_prompts(str(tmp_prompt_file)) == [
        {"id": "a", "prompt": "prompt a"},
        {"id": "b", "prompt": "prompt b"},
    ]


# cmd_gate: 25 of 33 modified versions detected
def _write(path: Path, value) -> None:
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture
def runs(tmp_path: Path) -> dict:
    d = tmp_path
    _write(d / "f1.json", {"prompts": [], "meta": {"concurrency": 1}})
    _write(d / "f2.json", {"prompts": [], "meta": {"concurrency": 1}})
    _write(d / "c1.json", {"prompts": [], "meta": {"concurrency": 1}})
    _write(d / "c2.json", {"prompts": [], "meta": {"concurrency": 1}})
    return {
        "floor": [str(d / "f1.json"), str(d / "f2.json")],
        "cand": [str(d / "c1.json"), str(d / "c2.json")],
        "d": d,
    }


def _namespace(runs: dict, **overrides) -> mod.argparse.Namespace:
    base = dict(
        floor=runs["floor"],
        cand=runs["cand"],
        factor=2.0,
        min_positions=100,
        abs_floor=1e-9,
        allow_mismatch=False,
        out=None,
    )
    base.update(overrides)
    return mod.argparse.Namespace(**base)


def _report_file(runs: dict, out: Path) -> dict:
    mod.cmd_gate(_namespace(runs, out=str(out)))
    assert out.exists()
    return json.loads(out.read_text(encoding="utf-8"))


def _write_run_file(path: Path, top_a: dict, top_b: dict, sha_a: str = "same", sha_b: str = "same") -> None:
    _write(path, {
        "prompts": [{
            "id": "p",
            "tokens": ["x"],
            "top": [top_a],
            "prompt_sha": sha_a,
        }],
        "meta": {"concurrency": 1},
    })


def test_cmd_gate_inconclusive_for_mismatched_conditions(runs: dict) -> None:
    _write(runs["d"] / "c1.json", {
        "prompts": [],
        "meta": {"concurrency": 8},
    })
    rc = mod.cmd_gate(_namespace(runs))
    assert rc == 2
    report = _report_file(runs, runs["d"] / "report.json")
    assert report["verdict"]["verdict"] == "INCONCLUSIVE"
    assert report["verdict"]["reason"].startswith("run conditions differ:")
    assert "concurrency" in report["verdict"]["reason"]


def test_cmd_gate_inconclusive_for_prompt_mismatch(runs: dict) -> None:
    def run_file(p: Path, sha: str) -> None:
        _write(p, {
            "prompts": [{
                "id": "p",
                "tokens": ["x"],
                "top": [{"a": 0.0}],
                "prompt_sha": sha,
            }],
            "meta": {"concurrency": 1},
        })

    run_file(runs["d"] / "f1.json", "same")
    run_file(runs["d"] / "f2.json", "same")
    run_file(runs["d"] / "c1.json", "a")
    run_file(runs["d"] / "c2.json", "b")

    rc = mod.cmd_gate(_namespace(runs, min_positions=1))
    assert rc == 2
    report = _report_file(runs, runs["d"] / "report.json")
    assert report["verdict"]["verdict"] == "INCONCLUSIVE"
    assert "prompt(s) with different text" in report["verdict"]["reason"]


def test_cmd_gate_report_conditions_and_summary_shape(runs: dict) -> None:
    def run_file(p: Path) -> None:
        _write(p, {
            "prompts": [{
                "id": "p",
                "tokens": ["x"],
                "top": [{"a": 0.0}],
                "prompt_sha": "same",
            }],
            "meta": {
                "concurrency": 1,
                "max_tokens": 16,
                "top": 10,
                "thinking": False,
            },
        })

    run_file(runs["d"] / "f1.json")
    run_file(runs["d"] / "f2.json")
    run_file(runs["d"] / "c1.json")
    run_file(runs["d"] / "c2.json")

    out = runs["d"] / "report.json"
    rc = mod.cmd_gate(_namespace(runs, min_positions=1, out=str(out)))
    assert rc == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["verdict"]["verdict"] == "PASS"
    assert "per_prompt" not in report["floor"]
    assert "per_prompt" not in report["candidate"]
    assert report["conditions"] == {
        "concurrency": 1,
        "max_tokens": 16,
        "top": 10,
        "thinking": False,
    }
    assert report["files"] == {"floor": runs["floor"], "candidate": runs["cand"]}


def test_cmd_gate_prints_report(capsys, runs: dict) -> None:
    _write_run_file(runs["d"] / "f1.json", {"a": 0.0}, {"a": 0.0})
    _write_run_file(runs["d"] / "f2.json", {"a": 0.0}, {"a": 0.0})
    _write_run_file(runs["d"] / "c1.json", {"a": 0.0}, {"a": 0.0})
    _write_run_file(runs["d"] / "c2.json", {"a": 0.0}, {"a": 0.0})

    out = runs["d"] / "report.json"
    rc = mod.cmd_gate(_namespace(runs, min_positions=1, out=str(out)))
    assert rc == 0
    captured = json.loads(capsys.readouterr().out)
    assert captured == json.loads(out.read_text(encoding="utf-8"))
    assert captured["verdict"]["verdict"] == "PASS"
