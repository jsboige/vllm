"""Unit tests of `myia_vllm/scripts/adoption/nb_coder/nb_coder_drift.py`, written by a local model, kept by execution.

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
from unittest.mock import patch

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/nb_coder/nb_coder_drift.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_nb_coder_drift", SOURCE)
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


# blob_at: 5 of 5 modified versions detected
@pytest.fixture
def _patched():
    with patch.object(mod, "_git", return_value=(0, "blob")):
        yield


def test_blob_at_returns_blob_id_when_git_succeeds(_patched):
    assert mod.blob_at(Path("repo"), "rev", "file.txt") == "blob"


def test_blob_at_passes_rev_and_path_to_git(_patched, monkeypatch):
    seen = {}

    def fake_git(repo, *args, timeout=300):
        seen.update(repo=repo, args=args, timeout=timeout)
        return (0, "blob")

    monkeypatch.setattr(mod, "_git", fake_git)
    mod.blob_at(Path("repo"), "HEAD", "sub/file.txt")
    assert seen["args"] == ("rev-parse", "HEAD:sub/file.txt")
    assert seen["timeout"] == 300


def test_blob_at_returns_none_when_git_fails(_patched):
    with patch.object(mod, "_git", return_value=(1, "error")):
        assert mod.blob_at(Path("repo"), "rev", "file.txt") is None


# notebook_at: 4 of 4 modified versions detected
@pytest.fixture
def call_recorder(monkeypatch):
    calls = []

    def fake_git(*args, timeout=300):
        calls.append((args, timeout))
        return 0, "{}"

    monkeypatch.setattr(mod, "_git", fake_git)
    return calls


def test_notebook_at_returns_parsed_json():
    repo = pathlib.Path("repo")
    payload = {"cells": []}
    mod._git = lambda repo, *args, timeout=300: (0, json.dumps(payload))
    assert mod.notebook_at(repo, "HEAD", "notebook.ipynb") == payload


def test_notebook_at_passes_git_arguments(call_recorder):
    repo = Path("repo")
    assert mod.notebook_at(repo, "v1", "path.ipynb") == {}
    assert call_recorder == [
        ((repo, "show", "v1:path.ipynb"), 300),
    ]
