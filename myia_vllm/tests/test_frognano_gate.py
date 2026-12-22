"""Regression tests of `scripts/adoption/frognano_gate.py`."""

import importlib.util
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts/adoption/frognano_gate.py"
spec = importlib.util.spec_from_file_location("frognano_gate", SOURCE)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def test_a_line_the_source_holds_twice_may_come_back_twice():
    answer = gate.gate_partition(["x", "y", "x"], ["x", "x"], ["y"])
    assert answer["passed"] and answer["duplicated"] == 0


def test_a_line_on_both_sides_is_refused_even_when_the_count_is_right():
    answer = gate.gate_partition(["x", "y", "x"], ["x", "y"], ["x"])
    assert not answer["passed"] and answer["duplicated"] == 1


def test_a_line_counted_once_too_often_or_lost_is_refused():
    assert gate.gate_partition(["x", "y"], ["x", "x"], ["y"])["over_counted"] == ["x"]
    assert gate.gate_partition(["x", "y", "x"], ["x"], ["y"])["passed"] is False
