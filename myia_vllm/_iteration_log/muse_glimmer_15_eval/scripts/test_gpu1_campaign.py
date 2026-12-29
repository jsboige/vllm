"""Tests of gpu1_campaign.py that need no card."""
import argparse
import json

import gpu1_campaign as g


def card(**c):
    return {"uuid": "GPU-x", "c": {k: 0 for k in g.COUNTERS} | {"lanes": [0] * 8} | c, "s": {}}


def test_moves_name_the_counter_and_the_lane():
    assert g.moves(card(), card()) == {}
    assert g.moves(card(), card(bad_tlp=3, lanes=[0, 0, 0, 7, 0, 0, 0, 0])) == {"bad_tlp": 3, "lanes": {3: 7}}
    assert g.moves(card(), {"error": "GPU is lost"}) == "card gone"
    assert g.moves({"error": "x"}, {"error": "x"}) == "not read"


def test_the_phase_that_lost_the_card_goes_first(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "STATE", tmp_path / "state.json")
    assert g.order(None) == list(g.MINUTES)
    g.STATE.write_text(json.dumps([{"phase": "idle", "result": "held"}, {"phase": "steps", "result": "lost"}]))
    assert g.order(None)[0] == "steps" and sorted(g.order(None)) == sorted(g.MINUTES)
    assert g.order("idle,link") == ["idle", "link"]


def report(tmp_path, monkeypatch, end):
    monkeypatch.setattr(g, "ROOT", tmp_path)
    before = {b: card() for b in g.SLOTS}
    rows = [{"t": "2026-12-29T13:00:01.00Z", "kind": "campaign", "bus": g.SUSPECT, "uuid": "GPU-x", "boot": "b"},
            {"t": "2026-12-29T13:00:02.00Z", "kind": "begin", "phase": "link", "before": before},
            {"t": "2026-12-29T13:00:04.00Z", "kind": "end", "phase": "link", "ran": 60, "work": {"gb": 5}, "events": [], "child": [], **end}]
    (tmp_path / "phases.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    sample = {"t": "2026-12-29T13:00:03.00Z", "kind": "s", "bus": g.SUSPECT, "w": 200, "c": 50, "gen": 4}
    (tmp_path / "record_b.jsonl").write_text(json.dumps(sample) + "\n", encoding="utf-8")
    g.cmd_report(argparse.Namespace(folder=str(tmp_path)))
    return (tmp_path / "report.md").read_text(encoding="utf-8")


def test_report_reads_errors_before_any_loss(tmp_path, monkeypatch):
    after = {b: card() for b in g.SLOTS} | {g.SUSPECT: card(receiver=12)}
    text = report(tmp_path, monkeypatch, {"result": "held", "after": after})
    assert "PCIe errors counted" in text and "the path between the port and the card" in text
    assert "does not prove a repair" in text


def test_report_of_a_loss(tmp_path, monkeypatch):
    after = {b: card() for b in g.SLOTS} | {g.SUSPECT: {"error": "GPU is lost"}}
    text = report(tmp_path, monkeypatch, {"result": "lost", "after": after})
    assert "card lost" in text and "does not prove" not in text


def test_report_of_a_clean_phase_accuses_nothing(tmp_path, monkeypatch):
    text = report(tmp_path, monkeypatch, {"result": "held", "after": {b: card() for b in g.SLOTS}})
    assert "PCIe errors counted" not in text and "200 / 200" in text
