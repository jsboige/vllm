"""Unit tests of `myia_vllm/scripts/fs_tier/fs_snapshot_diff.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/fs_tier/fs_snapshot_diff.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_fs_snapshot_diff", SOURCE)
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


# bucket_of: 12 of 12 modified versions detected
@pytest.mark.parametrize(
    "group,expected",
    [
        ("g3", "attn"),
        ("g0", "GDN"),
        ("g1", "GDN"),
        ("g2", "GDN"),
        ("other", "other"),
        ("", "other"),
        (None, "other"),
    ],
)
def test_bucket_of_known_and_unknown_groups(group, expected):
    assert mod.bucket_of(group) == expected


# class_of: 15 of 15 modified versions detected
MIB = 1024 * 1024


def test_class_of_below_lower_boundary():
    assert mod.class_of(-1) == "s<8M"


def test_class_of_exact_8_mib():
    assert mod.class_of(8 * MIB) == "a8-32M"


def test_class_of_exact_32_mib():
    assert mod.class_of(32 * MIB) == "g32-128M"


def test_class_of_exact_128_mib():
    assert mod.class_of(128 * MIB) == "L>128M"


# parse_snapshot: 10 of 10 modified versions detected
@pytest.fixture
def lines():
    return [
        "1000 4096 a.txt",
        "2000.5 0 empty",
        "3000 8192 b.txt",
    ]


def test_parse_snapshot_parses_valid_lines(lines):
    text = "\n".join(lines)
    assert mod.parse_snapshot(text) == {
        "a.txt": (1000.0, 4096),
        "empty": (2000.5, 0),
        "b.txt": (3000.0, 8192),
    }


def test_parse_snapshot_handles_trailing_whitespace_and_blank_lines():
    text = "  \n1000 4096 file   \n\n2000 0 other\n"
    assert mod.parse_snapshot(text) == {"file   ": (1000.0, 4096), "other": (2000.0, 0)}
