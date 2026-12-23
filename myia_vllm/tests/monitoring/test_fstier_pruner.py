"""The fs-tier pruner removes old blocks over the cap, and shard directories only when empty and old."""

import importlib.util
import json
import os
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "monitoring" / "fstier_pruner.py"
spec = importlib.util.spec_from_file_location("fstier_pruner", SCRIPT)
pruner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pruner)


def age(path: Path, minutes: float) -> None:
    then = time.time() - minutes * 60
    os.utime(path, (then, then))


def tree(root: Path) -> dict[str, Path]:
    ns = root / "model_abc_r0"
    made = {
        "ns": ns,
        "old_empty": ns / "001" / "0a_g0",
        "young_empty": ns / "002" / "0b_g0",
        "holds_block": ns / "003" / "0c_g0",
        "old_empty_shard": ns / "004",
        "foreign": ns / "not-a-shard" / "x",
        "no_rank": root / "model_abc" / "001" / "0a_g0",
    }
    for path in made.values():
        path.mkdir(parents=True, exist_ok=True)
    block = made["holds_block"] / "deadbeef.bin"
    block.write_bytes(b"x" * 10)
    age(block, 5)
    for name in ("old_empty", "holds_block", "old_empty_shard", "foreign", "no_rank"):
        age(made[name], 90)
    return {**made, "block": block}


def run(root: Path, *extra: str) -> dict:
    state = root.parent / "state.json"
    argv = sys.argv
    sys.argv = ["fstier_pruner.py", "--root", str(root), "--guard-mounts", "", "--max-gib", "0",
                "--state-file", str(state), *extra]
    try:
        assert pruner.main() == 0
    finally:
        sys.argv = argv
    return json.loads(state.read_text(encoding="utf-8"))


def test_dry_run_removes_nothing(tmp_path):
    made = tree(tmp_path / "tier")
    state = run(tmp_path / "tier")
    assert state["deleted_empty_dirs"] == 2
    assert all(path.exists() for path in made.values())


def test_apply_removes_only_old_empty_shard_directories(tmp_path):
    made = tree(tmp_path / "tier")
    state = run(tmp_path / "tier", "--apply")
    gone = {name for name, path in made.items() if not path.exists()}
    assert gone == {"old_empty", "old_empty_shard"}
    assert (state["deleted_empty_dirs"], state["errors_count"]) == (2, 0)


def test_directory_emptied_by_this_pass_waits(tmp_path):
    made = tree(tmp_path / "tier")
    age(made["block"], 90)
    state = run(tmp_path / "tier", "--apply")
    assert state["deleted_files"] == 1 and not made["block"].exists()
    assert made["holds_block"].exists()
    age(made["holds_block"], 90)
    run(tmp_path / "tier", "--apply")
    assert not made["holds_block"].exists()


def test_block_stored_after_the_scan_is_kept(tmp_path, monkeypatch):
    made = tree(tmp_path / "tier")
    scan = pruner.collect

    def then_a_store(*args):
        result = scan(*args)
        (made["old_empty"] / "late.bin").write_bytes(b"y")
        return result

    monkeypatch.setattr(pruner, "collect", then_a_store)
    state = run(tmp_path / "tier", "--apply")
    assert (made["old_empty"] / "late.bin").exists()
    assert state["errors_count"] == 1 and state["errors"][0].startswith("rmdir ")
