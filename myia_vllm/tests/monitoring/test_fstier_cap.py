"""The tier may fill the room its disk image already has; C: keeps its reserve for the rest (23/12)."""

import importlib.util
from collections import namedtuple
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parents[2] / "scripts/monitoring/fstier_pruner.py"
GIB = 1024 ** 3
Usage = namedtuple("Usage", "total used free")


@pytest.fixture
def pruner(monkeypatch):
    spec = importlib.util.spec_from_file_location("fstier_pruner", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # The figures of 2026-12-23 09:31Z, in GiB: C: 383 free of 3722 (reserve 446.6), guest 182 free.
    disks = {"/tier": Usage(1007, 775, 182), "/mnt/c": Usage(3722, 3339, 383)}
    monkeypatch.setattr(module.shutil, "disk_usage", lambda path: Usage(*(v * GIB for v in disks[path])))
    monkeypatch.setattr(module, "guest_block_usage", lambda root: (1024 * GIB, 791 * GIB))
    monkeypatch.setattr(module.os.path, "getsize", lambda path: 1002 * GIB)
    module.disks = disks
    return module


def cap(module, max_gib=250, tier=1, images=None):
    out = module.compute_cap("/tier", ["/mnt/c"], max_gib, 12, 40, tier_bytes=tier * GIB, images=images)
    return round(out["cap_bytes"] / GIB, 1), out["space_checks"]["/mnt/c"]


IMAGE = {"/mnt/c": "/mnt/c/ext4.vhdx"}


def test_without_the_image_a_volume_below_its_reserve_closes_the_tier(pruner):
    assert cap(pruner)[0] == 0


def test_the_room_inside_the_image_opens_the_tier(pruner):
    size, check = cap(pruner, images=IMAGE)
    assert size == 143  # the guest floor is the limit: 1 + 182 - 40
    assert check["reusable_bytes"] == 211 * GIB
    assert check["max_growth_bytes"] == 22 * GIB


def test_the_hard_cap_still_applies(pruner):
    assert cap(pruner, max_gib=100, images=IMAGE)[0] == 100


def test_a_compacted_image_lowers_the_cap_by_itself(pruner, monkeypatch):
    monkeypatch.setattr(pruner.os.path, "getsize", lambda path: 795 * GIB)
    assert cap(pruner, images=IMAGE)[0] == 5  # 1 already there + 4 left inside the image


def test_a_volume_above_its_reserve_adds_its_margin(pruner, monkeypatch):
    monkeypatch.setattr(pruner.os.path, "getsize", lambda path: 795 * GIB)
    pruner.disks["/mnt/c"] = Usage(1000, 860, 140)  # reserve 120
    assert cap(pruner, images=IMAGE)[0] == 25


def test_an_unreadable_image_puts_the_strict_rule_back(pruner, monkeypatch):
    def fail(path):
        raise FileNotFoundError(path)
    monkeypatch.setattr(pruner.os.path, "getsize", fail)
    size, check = cap(pruner, images=IMAGE)
    assert size == 0
    assert "image_error" in check
