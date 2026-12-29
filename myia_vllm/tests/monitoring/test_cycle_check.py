"""The pure parts of cycle_check.py, and the size of the surveillance spec that calls it."""

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = ROOT / ".claude" / "commands" / "vllm-surveillance.md"
_s = importlib.util.spec_from_file_location("cycle_check", ROOT / "myia_vllm" / "scripts" / "monitoring" / "cycle_check.py")
cc = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cc)


def test_metrics_sum_label_sets_and_quantiles_interpolate():
    hist, cnt = cc.parse_metrics(
        'vllm:x_seconds_bucket{engine="0",le="1.0"} 5.0\nvllm:x_seconds_bucket{engine="0",le="2.0"} 10.0\n'
        'vllm:x_seconds_bucket{engine="0",le="+Inf"} 10.0\n'
        'vllm:cached_total{source="device"} 3.0\nvllm:cached_total{source="disk"} 4.0\n# HELP vllm:y z\n')
    assert cnt["cached_total"] == 7
    assert cc.quantile(hist["x_seconds"], .5) == 1.0
    assert cc.quantile(hist["x_seconds"], .75) == 1.5


def test_a_quantile_in_the_open_bucket_is_its_lower_bound_and_no_data_is_none():
    assert cc.quantile({1.0: 1.0, float("inf"): 10.0}, .95) == 1.0
    assert cc.quantile({}, .5) is None
    assert cc.quantile({1.0: 0.0, float("inf"): 0.0}, .5) is None


def test_the_slow_share_counts_active_intervals_only():
    line = "Avg generation throughput: {} tokens/s, Running: {} reqs, Waiting: 0 reqs\n"
    log = line.format("0.0", 0) + line.format("1.0", 1) + line.format("40.0", 4)
    assert cc.slow_share(log) == (2, .5)
    assert cc.slow_share("") == (0, None)


def test_a_known_address_matches_exactly_or_by_an_explicit_prefix():
    table = {"203.0.113.7": "site", "198.51.100.": "mobile"}
    assert cc.known("203.0.113.7", table) == "site"
    assert cc.known("198.51.100.42", table) == "mobile"
    assert cc.known("203.0.113.77", table) is None


def test_a_lost_card_is_a_sentence_not_a_number():
    assert cc.gpu_row("0, 21794, 24564") == [0, 21794, 24564]
    assert cc.gpu_row("Unable to determine the device handle for GPU1: 0000:02:00.0: GPU is lost.") is None


def test_the_fallback_engine_is_read_only_when_prod_does_not_run(monkeypatch):
    up = set()
    monkeypatch.setattr(cc, "run", lambda cmd, timeout=60: "true\n" if cmd[-3] in up else "Error: No such object\n")
    assert cc.locate_engine() == (cc.DOCKER, cc.ENGINE)
    up.add(cc.FALLBACK)
    assert cc.locate_engine() == (cc.WSL_DOCKER, cc.FALLBACK)
    up.add(cc.ENGINE)
    assert cc.locate_engine() == (cc.DOCKER, cc.ENGINE)


def test_one_blind_section_is_a_failure_and_never_hides_the_others(monkeypatch, tmp_path, capsys):
    def broken(out):
        raise OSError("no answer")
    monkeypatch.setattr(cc, "SECTIONS", {"broken": broken, "fine": lambda out: cc.say("OK", "read")})
    monkeypatch.setattr(cc, "counts", cc.collections.Counter())
    monkeypatch.setattr(cc.sys, "argv", ["cycle_check.py", "--out", str(tmp_path)])
    assert cc.main() == 2
    text = capsys.readouterr().out
    assert "FAIL broken: OSError: no answer" in text and "OK   read" in text


def test_the_spec_stays_short_and_names_nobody():
    text = SPEC.read_text(encoding="utf-8")
    assert len(text) <= 30_000, "move the dated detail to myia_vllm/docs/history/"
    addresses = re.findall(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", text)
    assert set(addresses) <= {"127.0.0.1"}, "this repository is public: external addresses live in VLLM_KNOWN_IPS_FILE"


def test_every_archive_pointer_of_the_spec_exists():
    text = SPEC.read_text(encoding="utf-8")
    archive = ROOT / "myia_vllm" / "docs" / "history" / "vllm-surveillance-spec-20261223.md"
    lines = len(archive.read_text(encoding="utf-8").splitlines())
    pointers = [int(n) for n in re.findall(r"l\.(\d+)", text)]
    assert pointers and max(pointers) <= lines
    assert json.dumps(pointers)
