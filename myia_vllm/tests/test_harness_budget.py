"""CLAUDE.md is loaded at every request of every vllm lane: keep it short (issue #661).

The dated detail goes to myia_vllm/docs/history/, the rule and the pointer stay in the file.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAX_CHARS = 40_000


def test_claude_md_stays_under_its_budget():
    size = len((ROOT / "CLAUDE.md").read_text(encoding="utf-8"))
    assert size <= MAX_CHARS, (
        f"CLAUDE.md has {size} characters, the limit is {MAX_CHARS}: "
        "move the dated detail to myia_vllm/docs/history/"
    )
