"""Unit tests of `myia_vllm/scripts/adoption/nb_audit/nb_audit_deliver.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/nb_audit/nb_audit_deliver.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_nb_audit_deliver", SOURCE)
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


# build_messages: 25 of 39 modified versions detected
@pytest.fixture
def landing(tmp_path: Path) -> Path:
    sdir = tmp_path / "s1"
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "index.json").write_text(json.dumps({"ok": True}), encoding="utf-8")
    (sdir / "a.md").write_text("alpha", encoding="utf-8")
    (sdir / "b.md").write_text("beta", encoding="utf-8")
    return tmp_path


def test_attach_mode_falls_back_to_unknown_issue_for_empty_batch(landing: Path) -> None:
    messages = mod.build_messages("s1", {}, [], landing, "attach", 1000, False)

    assert messages[0]["subject"] == "[nb-preaudit] #? s1 : 0 dossier(s)"
    assert messages[0]["messageId"] == "nbpre-?-e3b0c44298fc-1of1"
    assert "0 dossier(s) de pré-audit " in messages[0]["body"]
    assert "0 dossier(s) JSON" in messages[0]["body"]


def test_base64_mode_falls_back_to_unknown_issue_for_empty_batch(landing: Path) -> None:
    messages = mod.build_messages("s1", {}, [], landing, "base64", 10000, False)

    assert len(messages) == 1
    assert messages[0]["subject"] == "[nb-preaudit] #? s1 : 0 dossier(s) (1/1)"
    assert messages[0]["messageId"] == "nbpre-?-e3b0c44298fc-1of1"
    assert messages[0]["attachments"] == []
    assert "0 dossier(s) de pré-audit (1/1)" in messages[0]["body"]
    assert "marqueurs" in messages[0]["body"]


# load_series: 5 of 5 modified versions detected
@pytest.fixture
def landing_bis(tmp_path: Path) -> Path:
    return tmp_path


def test_load_series_returns_empty_list_for_empty_landing(landing_bis: Path) -> None:
    assert mod.load_series(landing_bis) == []


def test_load_series_loads_index_json_content(landing_bis: Path) -> None:
    (landing_bis / "series").mkdir(parents=True, exist_ok=True)
    (landing_bis / "series" / "index.json").write_text(
        json.dumps({"name": "s", "items": [1, 2, 3]}), encoding="utf-8"
    )

    assert mod.load_series(landing_bis) == [("series", {"name": "s", "items": [1, 2, 3]})]
