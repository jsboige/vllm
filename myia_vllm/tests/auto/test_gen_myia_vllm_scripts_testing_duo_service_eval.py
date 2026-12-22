"""Unit tests of `myia_vllm/scripts/testing/duo_service_eval.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/duo_service_eval.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_duo_service_eval", SOURCE)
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


# croise: 32 of 40 modified versions detected
def make_row(i, stage, bench_ok, svc_ok, calls):
    return {
        "i": i,
        "stage": stage,
        "bench_ok": bench_ok,
        "svc_ok": svc_ok,
        "calls": {"coord": calls},
    }


def test_croise_ids_preserve_input_order():
    off, duo = [
        make_row("x", "c", True, True, 1),
        make_row("y", "c", True, True, 1),
        make_row("z", "c", True, True, 1),
    ], [
        make_row("x", "b", True, True, 1),
        make_row("y", "b", True, True, 1),
        make_row("z", "b", True, True, 1),
    ]
    out = mod.croise(off, duo)
    assert out["b_remplace_c"] == {"b_juste_c_juste": 3}
    assert out["b_remplace_c_ids"] == {"b_juste_c_juste": ["x", "y", "z"]}


def test_croise_b_sans_c_en_face():
    off, duo = [
        make_row("a", "b", False, False, 1),
        make_row("b", "c", True, True, 1),
    ], [
        make_row("a", "b", False, False, 1),
        make_row("b", "b", False, False, 1),
    ]
    out = mod.croise(off, duo)
    assert out["b_sans_c_en_face"] == ["a"]
    assert out["b_remplace_c"] == {"b_faux_c_juste": 1}
    assert out["b_remplace_c_ids"] == {"b_faux_c_juste": ["b"]}


# derive_sans_c: 8 of 8 modified versions detected
def test_derive_sans_c_counts_only_a_and_b_stages():
    duo = [
        {"stage": "a", "svc_ok": True, "bench_ok": False},
        {"stage": "b", "svc_ok": False, "bench_ok": True},
        {"stage": "c", "svc_ok": True, "bench_ok": True},
    ]
    assert mod.derive_sans_c(duo) == {
        "n": 3,
        "taches_rentrees": 2,
        "svc_ok": 1,
        "bench_ok": 1,
        "non_traitees": 1,
    }


def test_derive_sans_c_all_a_and_b():
    duo = [
        {"stage": "a", "svc_ok": True, "bench_ok": True},
        {"stage": "b", "svc_ok": True, "bench_ok": True},
        {"stage": "a", "svc_ok": False, "bench_ok": True},
    ]
    assert mod.derive_sans_c(duo) == {
        "n": 3,
        "taches_rentrees": 3,
        "svc_ok": 2,
        "bench_ok": 3,
        "non_traitees": 0,
    }


# read_env_file: 7 of 9 modified versions detected
@pytest.fixture
def env_file(tmp_path):
    path = tmp_path / "env"
    return path


def test_read_env_file_empty_file(env_file):
    env_file.write_text("", encoding="utf-8")
    assert mod.read_env_file(str(env_file)) == {}


def test_read_env_file_replaces_invalid_utf8_bytes_with_replacement_char_r2(env_file):
    env_file.write_bytes(b'X="abc\xff"\n')
    assert mod.read_env_file(str(env_file)) == {"X": "abc\ufffd"}


# read_env_var: 9 of 9 modified versions detected
def test_read_env_var_empty_file_raises_system_exit(tmp_path):
    path = tmp_path / "empty"
    path.write_text("")

    with pytest.raises(SystemExit) as exc:
        mod.read_env_var(str(path), "KEY")

    assert exc.value.code == "variable KEY introuvable dans %s" % str(path)


def test_read_env_var_replaces_bad_bytes(tmp_path):
    path = tmp_path / "env"
    path.write_bytes(b"KEY=va\xfflue")
    assert mod.read_env_var(str(path), "KEY") == "va" + "\ufffd" + "lue"


def test_read_env_var_strips_quotes_from_value_with_only_double_quotes(tmp_path):
    path = tmp_path / "env"
    path.write_text('KEY = "XX"', encoding="utf-8")
    assert mod.read_env_var(str(path), "KEY") == "XX"
