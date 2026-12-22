"""Unit tests of `myia_vllm/scripts/monitoring/traffic_identity.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/monitoring/traffic_identity.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_traffic_identity", SOURCE)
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


# categorize_ua: 28 of 29 modified versions detected
@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "empty"),
        ("", "empty"),
        ("   ", "empty"),
        (0, "empty"),
        (False, "empty"),
        (["openai/js"], "openai_js"),
    ],
)
def test_categorize_ua_empty_and_list_inputs(raw, expected):
    assert mod.categorize_ua(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("ai engine", "ai_engine"),
        ("AI ENGINE", "ai_engine"),
        ("openai/js", "openai_js"),
        ("OpenAI/js", "openai_js"),
        ("curl/", "curl"),
        ("curl", "other"),
        ("claude desktop", "claude_desktop_candidate"),
        ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/120.0 Safari/537.36", "browser_safari"),
        ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
         "AppleWebKit/605.1.38 Mobile/16A602 Safari/604.1", "browser_safari"),
        ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
         "other"),
    ],
)
def test_categorize_ua_non_empty_input(raw, expected):
    assert mod.categorize_ua(raw) == expected


# parse_ip: 15 of 18 modified versions detected
def test_parse_ip_removes_brackets():
    assert mod.parse_ip("[2001:db8::1]:8080") == "2001:db8::1"


def test_parse_ip_removes_port_from_ipv4():
    assert mod.parse_ip("127.0.0.1:5000") == "127.0.0.1"


# rule_matches: 24 of 33 modified versions detected
def make_observation(ip="10.0.0.1", ts=1_000.0):
    return {
        "ip": ip,
        "ts": ts,
        "ua": "ua",
        "conversation": "conv",
        "endpoint": "endpoint",
        "model": "model",
    }


@pytest.fixture
def rule():
    return {
        "match": {
            "networks": ["10.0.0.0/24"],
            "ua": "ua",
            "conversation": "conv",
            "endpoint": "endpoint",
            "model": "model",
            "from": "2024-01-01T00:00:00+00:00",
            "until": "2024-01-02T00:00:00+00:00",
        }
    }


def test_rule_matches_field_mismatch(rule):
    for key in ("ua", "conversation", "endpoint", "model"):
        observation = make_observation()
        observation[key] = "changed"
        assert mod.rule_matches(rule, observation) is False


def test_rule_matches_boundary_without_timestamp(rule):
    """Without timestamps the original still returns a real boolean."""
    observation = make_observation()
    assert mod.rule_matches(rule, observation) is True

    observation["ip"] = "10.0.0.255"
    assert mod.rule_matches(rule, observation) is True

    observation["ip"] = "10.0.1.1"
    assert mod.rule_matches(rule, observation) is False


# safe_model: 7 of 7 modified versions detected
def test_safe_model_truncates_long_input_to_80_chars() -> None:
    assert len(mod.safe_model("a" * 120)) == 80


def test_safe_model_rejects_whitespace_input() -> None:
    assert mod.safe_model(" " * 80) == "other"


def test_safe_model_rejects_empty_string() -> None:
    assert mod.safe_model("") == "unknown"


# timestamp_iso: 4 of 4 modified versions detected
def test_timestamp_iso_none_returns_none():
    assert mod.timestamp_iso(None) is None


def test_timestamp_iso_large_epoch_value():
    assert mod.timestamp_iso(1_700_000_000) == "2023-11-14T22:13:20Z"
