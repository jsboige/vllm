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


def _make_repo(root, rels):
    root.mkdir(parents=True, exist_ok=True)
    _git(root, "init", "-q")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "root")
    for rel in rels:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "tree")
    _git(root, "branch", "-q", "origin/main")
    return root


@pytest.fixture
def repo(tmp_path):
    return _make_repo(tmp_path / "repo", ("P/T-Python.ipynb", "D/Donor-Rust.ipynb"))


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


# --- the feeder's own gate, read on the LOT issue body ---------------------------------------------
# 2027-01-02 06:30:49Z: a line accepted by the loader above was dropped by the feeder (`no-target`)
# because the body of its lot issue named no port path. The leaf check is the harness's own.
needs_leaf = pytest.mark.skipif(
    not (qlc.DEFAULT_HARNESS / "nb_coder_leaf_check.py").is_file(),
    reason="pinned harness leaf check not on this machine")

NB = "MyIA.AI.Notebooks/P/T-Rust.ipynb"
SRC = "MyIA.AI.Notebooks/P/T-Python.ipynb"
OTHER = "MyIA.AI.Notebooks/P/U-Rust.ipynb"
FEED_LINE = {"issue": 1, "notebook": NB, "source_nb": SRC, "meta_from": "MyIA.AI.Notebooks/D/Donor-Rust.ipynb"}
GOOD_BODY = f"Grain: portage-rust -- lane x\n\nCible : `{NB}`\nSource Python : `{SRC}`\n"


@needs_leaf
def test_a_lot_body_that_names_no_port_path_is_dropped_by_the_feeder():
    # the body of lot #35258: its grains and specs live in comments only
    body = "## Lot « Rust std »\n\nUne spec par carnet, en commentaire `[SPEC-DRAFT]` ; les grains sont dans les commentaires.\n"
    rs = qlc.feeder_refusals(body, fake_has({SRC}), FEED_LINE)
    assert [r.split(":")[0] for r in rs] == ["feeder-no-target"]


@needs_leaf
def test_a_body_that_declares_the_target_and_its_source_passes_the_feeder():
    assert qlc.feeder_refusals(GOOD_BODY, fake_has({SRC}), FEED_LINE) == []


@needs_leaf
def test_the_feeder_reads_the_target_and_the_source_in_the_body():
    rs = qlc.feeder_refusals(GOOD_BODY, fake_has({"MyIA.AI.Notebooks/P/T-Rust.ipynb", SRC}), FEED_LINE)
    assert [r.split(":")[0] for r in rs] == ["feeder-target-on-main"]
    # the harness's order: the target is asked before the source
    rs = qlc.feeder_refusals(GOOD_BODY, fake_has({"MyIA.AI.Notebooks/D/Donor-Rust.ipynb"}), FEED_LINE)
    assert [r.split(":")[0] for r in rs] == ["feeder-source-absent"]


@needs_leaf
def test_a_lot_judged_on_another_notebook_is_said_not_refused():
    # lot n°53: three lines, one body; the feeder reads its first « Cible » for the three
    body = f"Cible : `{OTHER}`\nSource Python : `MyIA.AI.Notebooks/P/U-Python.ipynb`\n\nCible : `{NB}`\n"
    rs = qlc.feeder_refusals(body, fake_has({"MyIA.AI.Notebooks/P/U-Python.ipynb", SRC}), FEED_LINE)
    assert len(rs) == 1 and rs[0].startswith("NOTE feeder-gate-on-another-target: the lot body's first "
                                             "target is MyIA.AI.Notebooks/P/U-Rust.ipynb")
    assert rs[0].split(":")[0] == "NOTE feeder-gate-on-another-target"


@needs_leaf
def test_the_feeder_reading_refuses_nothing_when_git_cannot_answer():
    assert qlc.feeder_refusals(GOOD_BODY, lambda path: None, FEED_LINE) == []


@needs_leaf
def test_main_reads_the_lot_body_when_given(tmp_path, capsys):
    repo_nb = _make_repo(tmp_path / "repo-nb",
                         ("MyIA.AI.Notebooks/P/T-Python.ipynb", "MyIA.AI.Notebooks/D/Donor-Rust.ipynb"))
    q = tmp_path / "q.jsonl"
    q.write_text('{"issue": 1, "notebook": "%s", "source_nb": "%s", "meta_from": "MyIA.AI.Notebooks/D/Donor-Rust.ipynb"}\n'
                 % (NB, SRC), encoding="utf-8")
    empty = tmp_path / "lot.md"
    empty.write_text("## Lot sans chemin\n", encoding="utf-8")
    # the loader and the driver's four questions accept this line; the feeder alone drops it
    assert qlc.main(["--queue", str(q), "--repo", str(repo_nb), "--no-loader"]) == 0
    assert qlc.main(["--queue", str(q), "--repo", str(repo_nb), "--no-loader",
                     "--lot-body", str(empty)]) == 1
    out = capsys.readouterr().out
    assert "REFUS #1 T-Rust.ipynb: feeder-no-target" in out and "0/1 line(s) pass, 1 refusal(s)" in out
    good = tmp_path / "lot-good.md"
    good.write_text(GOOD_BODY, encoding="utf-8")
    assert qlc.main(["--queue", str(q), "--repo", str(repo_nb), "--no-loader", "--lot-body", str(good)]) == 0
    assert "feeder: lot body" in capsys.readouterr().out
