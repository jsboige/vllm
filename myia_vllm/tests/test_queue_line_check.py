"""Tests of queue_line_check: the stage-0 refusals of nb_coder, read before a line is deposited."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "scripts" / "testing" / "queue_line_check.py"
spec = importlib.util.spec_from_file_location("queue_line_check", SRC)
qlc = importlib.util.module_from_spec(spec)
sys.modules["queue_line_check"] = qlc
spec.loader.exec_module(qlc)

GOOD = {"issue": 1, "notebook": "P/T-Rust.ipynb", "source_nb": "P/T-Python.ipynb",
        "meta_from": "D/Donor-Rust.ipynb"}


def fake_has(present):
    return lambda path: True if path in present else False


def test_a_creation_whose_twin_and_donor_are_on_the_tree_passes():
    present = {"P/T-Python.ipynb", "D/Donor-Rust.ipynb"}
    assert qlc.line_refusals(GOOD, fake_has(present)) == []


def test_a_donor_that_never_existed_is_refused_before_deposit():
    # 2027-01-01: the donor was written `Notebooks/SemanticKernel/...` instead of `Notebooks/GenAI/SemanticKernel/...`
    line = dict(GOOD, meta_from="MyIA.AI.Notebooks/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb")
    present = {"P/T-Python.ipynb", "MyIA.AI.Notebooks/GenAI/SemanticKernel/SemanticKernel-00-Environnement-Rust.ipynb"}
    rs = qlc.line_refusals(line, fake_has(present))
    assert len(rs) == 1 and rs[0].startswith("meta-from-not-found: --meta-from MyIA.AI.Notebooks/SemanticKernel/")


def test_the_driver_s_order_is_kept_target_first():
    present = {"P/T-Rust.ipynb", "P/T-Python.ipynb"}  # the target is already there, the donor is not
    rs = qlc.line_refusals(GOOD, fake_has(present))
    assert [r.split(":")[0] for r in rs] == ["target-already-exists", "meta-from-not-found"]


def test_a_source_absent_from_the_tree_is_refused():
    rs = qlc.line_refusals(GOOD, fake_has({"D/Donor-Rust.ipynb"}))
    assert [r.split(":")[0] for r in rs] == ["source-nb-absent"]


def test_a_correction_names_a_notebook_that_exists():
    correction = {"issue": 1, "notebook": "P/T-Rust.ipynb"}
    assert qlc.line_refusals(correction, fake_has({"P/T-Rust.ipynb"})) == []
    rs = qlc.line_refusals(correction, fake_has(set()))
    assert [r.split(":")[0] for r in rs] == ["target-absent"]


def test_nothing_is_refused_when_git_cannot_answer():
    assert qlc.line_refusals(GOOD, lambda path: None) == []
    assert qlc.line_refusals({"issue": 1, "notebook": "P/T-Rust.ipynb"}, lambda path: None) == []


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "root")
    for rel in ("P/T-Python.ipynb", "D/Donor-Rust.ipynb"):
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    _git(r, "add", ".")
    _git(r, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "tree")
    _git(r, "branch", "-q", "origin/main")
    return r


def test_tree_has_reads_the_ref_and_never_refuses_on_an_unreadable_one(repo):
    assert qlc.tree_has(repo, "origin/main", "P\\T-Python.ipynb") is True
    assert qlc.tree_has(repo, "origin/main", "P/T-Rust.ipynb") is False
    assert qlc.tree_has(repo, "no-such-ref", "P/T-Python.ipynb") is None
    assert qlc.tree_has(repo, "origin/main", "") is None
    assert len(qlc.head(repo, "origin/main")) == 10


def test_main_answers_by_exit_code(repo, tmp_path, capsys):
    q = tmp_path / "q.jsonl"
    good = '{"issue": 7, "notebook": "P/T-Rust.ipynb", "source_nb": "P/T-Python.ipynb", "meta_from": "D/Donor-Rust.ipynb"}'
    bad = '{"issue": 7, "notebook": "P/T2-Rust.ipynb", "source_nb": "P/T-Python.ipynb", "meta_from": "SemanticKernel/Donor.ipynb"}'
    q.write_text(good + "\n" + bad + "\n", encoding="utf-8")
    assert qlc.main(["--queue", str(q), "--repo", str(repo), "--no-loader"]) == 1
    out = capsys.readouterr().out
    assert "OK    #7 T-Rust.ipynb" in out and "REFUS #7 T2-Rust.ipynb: meta-from-not-found" in out
    assert "1/2 line(s) pass, 1 refusal(s)" in out
    q.write_text(good + "\n", encoding="utf-8")
    assert qlc.main(["--queue", str(q), "--repo", str(repo), "--no-loader"]) == 0
    assert qlc.main(["--line", "not json", "--repo", str(repo), "--no-loader"]) == 2
