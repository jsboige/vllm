"""Unit tests of `myia_vllm/scripts/testing/analyze_monitoring.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import csv
import importlib.util
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/testing/analyze_monitoring.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_analyze_monitoring", SOURCE)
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


# load_csv: 13 of 13 modified versions detected
@pytest.fixture
def csv_file(tmp_path: Path) -> Path:
    path = tmp_path / "data.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["timestamp", "service", "metric"])
        writer.writeheader()
        writer.writerow({"timestamp": "2024-01-01T00:00:00", "service": "a", "metric": "1"})
        writer.writerow({"timestamp": "2024-01-01T00:10:00", "service": "b", "metric": "2"})
        writer.writerow({"timestamp": "2024-01-01T00:20:00", "service": "a", "metric": "3"})
    return path


def test_load_csv_last_minutes_boundary(csv_file: Path):
    assert mod.load_csv(str(csv_file), last_minutes=20) == [
        {"timestamp": "2024-01-01T00:00:00", "service": "a", "metric": "1"},
        {"timestamp": "2024-01-01T00:10:00", "service": "b", "metric": "2"},
        {"timestamp": "2024-01-01T00:20:00", "service": "a", "metric": "3"},
    ]


def test_load_csv_last_minutes_empty_rows_keeps_all(csv_file: Path):
    csv_file.write_text("", encoding="utf-8")
    assert mod.load_csv(str(csv_file), last_minutes=10) == []


def test_load_csv_service_filter_and_last_minutes(csv_file: Path):
    assert mod.load_csv(str(csv_file), service_filter="a", last_minutes=15) == [
        {"timestamp": "2024-01-01T00:20:00", "service": "a", "metric": "3"},
    ]
