"""Unit tests of `myia_vllm/scripts/testing/duo_bench.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/duo_bench.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_duo_bench", SOURCE)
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


# load_tasks: 21 of 21 modified versions detected
@pytest.fixture
def valid_pack(tmp_path, monkeypatch):
    """A pack matching PACK_FORMAT/PACK_VERSION with known checkers."""
    monkeypatch.setattr(mod.packbench, "CHECKERS", {"checkerA", "checkerB"})
    path = tmp_path / "pack.json"
    payload = {
        "format": mod.PACK_FORMAT,
        "version": mod.PACK_VERSION,
        "n": 2,
        "tasks": [
            {"id": "t1", "checker": "checkerA", "data": 1},
            {"id": "t2", "checker": "checkerB", "data": 2},
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_load_tasks_rejects_n_mismatch(valid_pack):
    payload = json.loads(valid_pack.read_text(encoding="utf-8"))
    payload["n"] = 1
    valid_pack.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        mod.load_tasks("real", str(valid_pack))
    assert exc.value.code == (
        "pack %s : 2 tâches pour n=%s, checkers inconnus %s"
        % (str(valid_pack), 1, [])
    )


def test_load_tasks_socle_ignores_pack_path(tmp_path):
    """The socle branch never touches the pack path."""
    tasks = mod.load_tasks("socle", str(tmp_path / "missing.json"))
    assert len(tasks) > 0
    assert all(task.get("checker") is None for task in tasks)


def test_load_tasks_rejects_wrong_format(valid_pack, monkeypatch):
    """Format mismatch alone rejects the pack with the original message."""
    monkeypatch.setattr(mod, "PACK_FORMAT", "other")
    with pytest.raises(SystemExit) as exc:
        mod.load_tasks("real", str(valid_pack))
    assert exc.value.code == (
        "pack %s : format/version inattendu (%r v%r)"
        % (str(valid_pack), "voltron-real-task-pack", 1)
    )


def test_load_tasks_accepts_both_valid(valid_pack):
    """Both format and version matching is accepted; neither is optional."""
    tasks = mod.load_tasks("real", str(valid_pack))
    assert tasks == [
        {"id": "t1", "checker": "checkerA", "data": 1},
        {"id": "t2", "checker": "checkerB", "data": 2},
    ]


# read_env_var: 7 of 9 modified versions detected
@pytest.fixture
def env_file(tmp_path):
    return tmp_path / "env"


def test_read_env_var_missing_variable_exits(env_file):
    env_file.write_text("OTHER=x\n", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        mod.read_env_var(str(env_file), "NAME")
    assert str(exc.value) == "variable NAME introuvable dans " + str(env_file)


def test_read_env_var_replaces_invalid_utf8(env_file):
    env_file.write_bytes(b"NAME=\xff\xfe\n")
    assert mod.read_env_var(str(env_file), "NAME") == "\ufffd\ufffd"
