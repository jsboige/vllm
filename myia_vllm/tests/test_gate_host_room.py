"""The capacity gate reads the host's memory verdict and the free space of the volume (22/12)."""

import datetime
import importlib.util
import json
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "scripts/adoption/swift_capacity_gate.py"
NOW = datetime.datetime(2026, 12, 22, 14, 52, tzinfo=datetime.timezone.utc)
# The file as the seat writes it, trimmed to what matters.
ORANGE = {"level": "ORANGE", "availableGB": 19.2, "ramGB": 191.8, "availablePct": 10,
          "updatedUtc": "2026-12-22T14:50:04Z", "staleAfterMinutes": 15}
METRICS = ('vllm:num_requests_running{engine="0"} 0.0\n'
           'vllm:num_requests_waiting{engine="0"} 0.0\n'
           'vllm:num_preemptions_total{engine="0"} 0.0\n')


@pytest.fixture
def gate():
    spec = importlib.util.spec_from_file_location("gate_host_room", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def verdict_file(tmp_path):
    def write(payload, encoding="utf-8"):
        path = tmp_path / "memory-headroom-gate.json"
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload),
                        encoding=encoding)
        return str(path)
    return write


@pytest.mark.parametrize("change,expected", [
    ({}, "ORANGE"),
    ({"level": "ROUGE"}, "ROUGE"),
    ({"level": "VERT", "availablePct": 21.0}, "VERT"),
    ({"level": "VERT", "availablePct": 12.9}, "ORANGE"),       # last reading already low
    ({"availablePct": 5}, "ROUGE"),                            # as read at 14:50:04Z
    ({"level": "VERT", "availablePct": 7.9}, "ROUGE"),
    ({"level": "ROUGE", "availablePct": 21.0}, "ROUGE"),       # the level itself never softens
    ({"level": "BLEU"}, "unmeasured"),
    ({"updatedUtc": "2026-12-22T14:36:59Z"}, "unmeasured"),    # 15 min 1 s old
    ({"updatedUtc": "2026-12-22T14:37:00Z"}, "ORANGE"),        # 15 min old
])
def test_memory_level(gate, verdict_file, change, expected):
    assert gate.host_memory_level(verdict_file({**ORANGE, **change}), now=NOW) == expected


def test_memory_level_reads_a_file_with_a_bom(gate, verdict_file):
    assert gate.host_memory_level(verdict_file(ORANGE, "utf-8-sig"), now=NOW) == "ORANGE"


@pytest.mark.parametrize("payload", ["", "{", "[]", "{}", '{"level": "VERT"}'])
def test_an_unusable_verdict_is_never_room(gate, verdict_file, payload):
    assert gate.host_memory_level(verdict_file(payload), now=NOW) == "unmeasured"


def test_a_missing_verdict_is_unmeasured_only_where_the_instrument_lives(gate, tmp_path):
    assert gate.host_memory_level(str(tmp_path / "gate.json"), now=NOW) == "unmeasured"
    assert gate.host_memory_level(str(tmp_path / "nowhere" / "gate.json"), now=NOW) is None
    assert gate.host_memory_level("", now=NOW) is None


def test_disk_free(gate, tmp_path, monkeypatch):
    monkeypatch.setattr(gate.shutil, "disk_usage",
                        lambda _: type("U", (), {"free": 112, "total": 932})())
    assert round(gate.disk_free_perc("D:/"), 1) == 12.0
    assert gate.disk_free_perc("") is None


def test_an_absent_volume_is_not_a_reading(gate, tmp_path):
    assert gate.disk_free_perc(str(tmp_path / "absent")) is None


@pytest.mark.parametrize("memory,free,expected", [
    ("ORANGE", 40.0, ("green", [])),              # the caller limits its own work
    ("ORANGE", 14.0, ("yellow", ["disk"])),       # the other caps keep applying
    ("ROUGE", 40.0, ("red", ["host-memory"])),
    ("unmeasured", 40.0, ("yellow", ["host-memory"])),
])
def test_orange_starts_only_lifts_the_orange_cap(gate, memory, free, expected):
    assert gate.with_host_room("green", memory, free, orange_starts=True) == expected


@pytest.mark.parametrize("value,expected", [("1", True), ("0", False), ("", False)])
def test_orange_starts_is_asked_for_explicitly(monkeypatch, value, expected):
    monkeypatch.setenv("SWIFT_GATE_ORANGE_STARTS", value)
    spec = importlib.util.spec_from_file_location("gate_orange", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.ORANGE_STARTS is expected
    assert module.with_host_room("green", "ORANGE", 40.0)[0] == ("green" if expected else "yellow")


@pytest.mark.parametrize("url,memory,free,verdict,code,reason", [
    ("http://127.0.0.1:5002/metrics", "VERT", 40.0, "green", 0, None),
    ("http://127.0.0.1:5002/metrics", "ORANGE", 40.0, "yellow", 1, "host-memory"),
    ("http://127.0.0.1:5002/metrics", "ORANGE", 9.0, "red", 2, "host-memory+disk"),
    ("http://127.0.0.1:5002/metrics", "unmeasured", 40.0, "yellow", 1, "host-memory"),
    ("http://10.0.0.9:5002/metrics", "ROUGE", 1.0, "green", 0, None),   # engine elsewhere
])
def test_an_idle_engine_does_not_hide_a_full_host(
        gate, tmp_path, monkeypatch, url, memory, free, verdict, code, reason):
    monkeypatch.setattr(gate, "read_metrics", lambda *a, **k: METRICS)
    monkeypatch.setattr(gate, "host_commit_perc", lambda: 70.0)
    monkeypatch.setattr(gate, "host_memory_level", lambda: memory)
    monkeypatch.setattr(gate, "disk_free_perc", lambda: free)
    out, got = gate.probe(url=url, state_path=str(tmp_path / "state.json"))
    assert (out["verdict"], got, out.get("reason")) == (verdict, code, reason)


@pytest.mark.parametrize("url,expected", [
    ("http://127.0.0.1:5002/metrics", 24.9),
    ("http://10.0.0.9:5002/metrics", None),       # engine elsewhere: not its host's memory
])
def test_the_available_memory_is_reported_and_does_not_classify(gate, tmp_path, monkeypatch, url, expected):
    pages = type("PI", (), {"CommitTotal": 70, "CommitLimit": 100, "PageSize": 4096,
                            "PhysicalAvailable": int(24.9 * 2 ** 30 / 4096)})
    monkeypatch.setattr(gate, "read_metrics", lambda *a, **k: METRICS)
    monkeypatch.setattr(gate, "_performance_info", lambda: pages)
    monkeypatch.setattr(gate, "host_memory_level", lambda: "VERT")
    monkeypatch.setattr(gate, "disk_free_perc", lambda: 40.0)
    out, code = gate.probe(url=url, state_path=str(tmp_path / "state.json"))
    assert (out["verdict"], code, out["host_available_gb"]) == ("green", 0, expected)


def test_an_unreadable_available_memory_is_none(gate, monkeypatch):
    monkeypatch.setattr(gate, "_performance_info", lambda: None)
    assert gate.host_available_gb() is None and gate.host_commit_perc() is None
