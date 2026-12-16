"""`qwen4_upstream_watch.py --write-baseline`: the manifest's own `_doc` is kept.

Reported by myia-po-2026:vllm on jsboige/vllm#824 (2026-12-16): the writer replaced `_doc` with
the script's constant, so a seat manifest run with `--manifest` lost its own wording. No network:
`get` is replaced by a canned answer.
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("qwen4_upstream_watch.py")


def _load():
    spec = importlib.util.spec_from_file_location("qwen4_upstream_watch", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _manifest(path: Path, with_doc: bool) -> Path:
    doc = {"artefacts": [{"id": "pr-1", "url": "repos/o/r/pulls/1", "keys": {"state": ".state"}}],
           "_on_wake": "qualify, then act"}
    if with_doc:
        doc["_doc"] = "Seat manifest of myia-po-2026: its own wording."
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


@pytest.mark.parametrize("with_doc", [True, False])
def test_write_baseline_keeps_or_defaults_the_doc(tmp_path, monkeypatch, with_doc):
    mod = _load()
    monkeypatch.setattr(mod, "get", lambda url: {"state": "open"})
    manifest = _manifest(tmp_path / "watch.json", with_doc)
    monkeypatch.setattr(sys, "argv", ["qwen4_upstream_watch.py", "--write-baseline",
                                      "--manifest", str(manifest)])
    assert mod.main() == 0
    out = json.loads(manifest.read_text(encoding="utf-8"))
    if with_doc:
        assert out["_doc"] == "Seat manifest of myia-po-2026: its own wording."
    else:
        assert out["_doc"] == mod.DOC
    assert out["_on_wake"] == "qualify, then act"          # the other keys survive
    assert out["artefacts"][0]["baseline"] == {"state": "open"}
    assert out["artefacts"][0]["measured"]


def test_read_error_leaves_the_manifest_untouched(tmp_path, monkeypatch):
    """A timeout is an `OSError`, not a `URLError`: before 16/12 it escaped as a traceback
    (exit 1 = the wake code); it must be an `ERR` line and exit 2."""
    mod = _load()

    def boom(url):
        raise TimeoutError("timed out")

    monkeypatch.setattr(mod, "get", boom)
    manifest = _manifest(tmp_path / "watch.json", True)
    before = manifest.read_text(encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["qwen4_upstream_watch.py", "--write-baseline",
                                      "--manifest", str(manifest)])
    assert mod.main() == 2
    assert manifest.read_text(encoding="utf-8") == before


def test_timeout_is_an_err_not_a_wake(tmp_path, monkeypatch, capsys):
    mod = _load()
    monkeypatch.setattr(mod, "get", lambda url: (_ for _ in ()).throw(TimeoutError("timed out")))
    manifest = _manifest(tmp_path / "watch.json", True)
    monkeypatch.setattr(sys, "argv", ["qwen4_upstream_watch.py", "--manifest", str(manifest)])
    assert mod.main() == 2
    assert "ERR  pr-1" in capsys.readouterr().out


def test_write_baseline_names_what_it_freezes(tmp_path, monkeypatch, capsys):
    """The write reads live: a change that landed after the nominal pass is frozen for good
    and is never reported as a WAKE (16/12: a review at 21:48Z, frozen at 21:59Z, seen only
    in a `git diff` of the manifest). The write names each frozen key."""
    mod = _load()
    manifest = _manifest(tmp_path / "watch.json", True)
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["artefacts"][0]["baseline"] = {"state": "open"}
    manifest.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(mod, "get", lambda url: {"state": "closed"})
    monkeypatch.setattr(sys, "argv", ["qwen4_upstream_watch.py", "--write-baseline",
                                      "--manifest", str(manifest)])
    assert mod.main() == 0
    out = capsys.readouterr().out
    assert "FROZEN pr-1  state: open -> closed" in out
    assert "FROZEN 1 key(s) on 1 artefact(s)" in out
    assert json.loads(manifest.read_text(encoding="utf-8"))["artefacts"][0]["baseline"] == {"state": "closed"}


def test_first_write_and_unchanged_write_freeze_nothing(tmp_path, monkeypatch, capsys):
    """No baseline yet, or a live equal to it: nothing is frozen, so nothing is named."""
    mod = _load()
    monkeypatch.setattr(mod, "get", lambda url: {"state": "open"})
    manifest = _manifest(tmp_path / "watch.json", True)
    monkeypatch.setattr(sys, "argv", ["qwen4_upstream_watch.py", "--write-baseline",
                                      "--manifest", str(manifest)])
    assert mod.main() == 0                                   # first write: the baseline is created
    assert mod.main() == 0                                   # second write: live == baseline
    assert "FROZEN" not in capsys.readouterr().out
