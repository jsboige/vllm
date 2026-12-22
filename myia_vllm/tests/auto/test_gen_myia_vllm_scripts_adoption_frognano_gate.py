"""Unit tests of `myia_vllm/scripts/adoption/frognano_gate.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import pytest
import re
import sys
import unittest.mock
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/frognano_gate.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_frognano_gate", SOURCE)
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


# gate_fidelity: 24 of 24 modified versions detected
@pytest.fixture
def pair(tmp_path: Path):
    src = tmp_path / "src.txt"
    dst = tmp_path / "dst.txt"
    src.write_text("Prix 74,90 et 2 300\n", encoding="utf-8")
    dst.write_text("Prix 7490 et 2300\n", encoding="utf-8")
    return src, dst


def test_gate_fidelity_passes_when_number_multisets_match(pair):
    src, dst = pair
    result = mod.gate_fidelity(src, dst)
    assert result["gate"] == "fidelity"
    assert result["passed"] is True
    assert result["src_numbers"] == 2
    assert result["dst_numbers"] == 2
    assert result["lost"] == []
    assert result["added"] == []


def test_gate_fidelity_passes_on_decimal_position_only_difference(tmp_path):
    src = tmp_path / "src.txt"
    dst = tmp_path / "dst.txt"
    src.write_text("74,9\n", encoding="utf-8")
    dst.write_text("749\n", encoding="utf-8")
    result = mod.gate_fidelity(src, dst)
    assert result["passed"] is True
    assert result["lost"] == []
    assert result["added"] == []
    # The separator-stripping rule means 74,9 and 749 are the same number.
    assert result["note"] == "separateurs retires: prouve les chiffres, pas la position decimale"


def test_gate_fidelity_distinguishes_number_and_word(tmp_path):
    src = tmp_path / "src.txt"
    dst = tmp_path / "dst.txt"
    src.write_text("Prix 1234\n", encoding="utf-8")
    dst.write_text("Prix 12\n", encoding="utf-8")
    result = mod.gate_fidelity(src, dst)
    assert result["passed"] is False
    assert result["lost"] == ["1234"]
    assert result["added"] == ["12"]
    assert re.fullmatch(r"\d+(?:[ .,]\d+)*", "1234") is not None
    assert re.fullmatch(r"\d+(?:[ .,]\d+)*", "12") is not None
    assert re.fullmatch(r"\d+(?:[ .,]\d+)*", "Prix") is None


@pytest.mark.parametrize(
    ("src_bytes", "dst_bytes"),
    [
        (b"7490\n", b"7490\n"),
        (b"7490\n", b"7490\n\xff"),
        (b"7490\n\xff", b"7490\n"),
        (b"7490\n\xff", b"7490\n"),
    ],
)
def test_gate_fidelity_ignores_replacement_after_numbers(src_bytes, dst_bytes, tmp_path):
    src = tmp_path / "src.txt"
    dst = tmp_path / "dst.txt"
    src.write_bytes(src_bytes)
    dst.write_bytes(dst_bytes)
    result = mod.gate_fidelity(src, dst)
    assert result["passed"] is True
    assert result["lost"] == []
    assert result["added"] == []
    assert result["src_numbers"] == 1
    assert result["dst_numbers"] == 1


# gate_partition: 27 of 28 modified versions detected
def test_gate_partition_passes_on_exact_disjoint_partition():
    corpus = ["line1", "line2", "line3"]
    a = ["line1", "line2"]
    b = ["line3"]
    result = mod.gate_partition(corpus, a, b)
    assert result == {
        "gate": "partition",
        "passed": True,
        "count_a": 2,
        "count_b": 1,
        "corpus": 3,
        "fabricated": [],
        "over_counted": [],
        "duplicated": 0,
        "missing": [],
    }


def test_gate_partition_detects_repeated_line_inside_a():
    corpus = ["line1"]
    a = ["line1", "line1"]
    b = []
    result = mod.gate_partition(corpus, a, b)
    assert result["passed"] is False
    assert result["over_counted"] == ["line1"]
    assert result["fabricated"] == []
    assert result["missing"] == []


# gate_threshold: 24 of 26 modified versions detected
def test_gate_threshold_rejects_unparsed_field_value():
    result = mod.gate_threshold(
        corpus=["a", "b"],
        a=["a", "b"],
        b=[],
        field="free",
        op="lt",
        value=2.0,
    )
    # Replace the module's parser with one that accepts only "x=".
    with unittest.mock.patch.object(
        mod.re,
        "compile",
        return_value=unittest.mock.MagicMock(
            search=lambda text: re.search(r"x\s*=\s*(-?\d+(?:\.\d+)?)", text)
        ),
    ):
        result = mod.gate_threshold(
            corpus=["a", "b"],
            a=["a", "b"],
            b=[],
            field="free",
            op="lt",
            value=2.0,
        )

    assert result["passed"] is False
    assert result["partition_ok"] is True
    assert result["parsed"] == 0
    assert result["total"] == 2
    assert result["unparsed"] == ["a", "b"]
    assert result["min"] is None
    assert result["max"] is None
    assert result["hits"] == 0
    assert result["hit_lines"] == []


def test_gate_threshold_partition_failure_blocks_comparison():
    result = mod.gate_threshold(
        corpus=["a", "b", "c"],
        a=["a", "b"],
        b=["b"],
        field="free",
        op="gt",
        value=2.5,
    )

    assert result["passed"] is False
    assert result["partition_ok"] is False
    assert result["field"] == "free"
    assert result["op"] == "gt"
    assert result["value"] == 2.5
    assert result["parsed"] == 0
    assert result["total"] == 3
    assert result["unparsed"] == ["a", "b", "b"]
    assert result["min"] is None
    assert result["max"] is None
    assert result["hits"] == 0
    assert result["hit_lines"] == []


@pytest.mark.parametrize("field", ["free", "x", ""])
def test_gate_threshold_field_is_escaped(field):
    line = f"{field} = 1"
    result = mod.gate_threshold(
        corpus=[line],
        a=[line],
        b=[],
        field=field,
        op="eq",
        value=1.0,
    )

    assert result["passed"] is True
    assert result["partition_ok"] is True
    assert result["parsed"] == 1
    assert result["unparsed"] == []
    assert result["hits"] == 1
    assert result["hit_lines"] == [line]
