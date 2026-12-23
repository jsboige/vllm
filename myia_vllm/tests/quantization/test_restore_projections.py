"""restore_projections.py on a made-up quant: two layers, one expert tensor each, one untouched shard."""

import importlib.util
import json
import os
import struct
import sys
from pathlib import Path

import pytest

if not hasattr(os, "posix_fadvise"):
    pytest.skip("Linux only", allow_module_level=True)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "quantization" / "restore_projections.py"
spec = importlib.util.spec_from_file_location("restore_projections", SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

MODULES = ["model.language_model.layers.0.linear_attn.out_proj", "model.language_model.layers.1.self_attn.q_proj"]
SWIFT = {m + ".weight": ("BF16", [4, 8], bytes([i + 1]) * 64) for i, m in enumerate(MODULES)}


def write(path: Path, tensors: dict, metadata: dict | None = None) -> None:
    header, data = ({"__metadata__": metadata} if metadata else {}), b""
    for name, (dtype, shape, raw) in tensors.items():
        header[name] = {"dtype": dtype, "shape": shape, "data_offsets": [len(data), len(data) + len(raw)]}
        data += raw
    text = json.dumps(header).encode()
    path.write_bytes(struct.pack("<Q", len(text)) + text + data)


def read(path: Path) -> dict:
    start, header = tool.read_header(tool.local_read, str(path))
    header.pop("__metadata__", None)
    raw = path.read_bytes()
    return {n: (e["dtype"], e["shape"], raw[start + e["data_offsets"][0]:start + e["data_offsets"][1]]) for n, e in header.items()}


class FakeDonor:
    root = "https://example.invalid/swift/"

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def read(self, name, offset, length):
        return tool.local_read(str(self.folder / name), offset, length)

    def text(self, name):
        return (self.folder / name).read_text()


@pytest.fixture
def world(tmp_path, monkeypatch):
    donor, quant = tmp_path / "donor", tmp_path / "quant"
    donor.mkdir()
    quant.mkdir()
    write(donor / "d.safetensors", {"other": ("BF16", [1], b"zz"), **SWIFT})
    (donor / tool.INDEX).write_text(json.dumps({"weight_map": dict.fromkeys(["other", *SWIFT], "d.safetensors")}))
    shards = {"tail.safetensors": {"lm_head.weight": ("BF16", [3], b"abcdef")}}
    for i, module in enumerate(MODULES):
        shards[f"s{i}.safetensors"] = {
            f"model.language_model.layers.{i}.mlp.experts.0.up_proj.weight_packed": ("I32", [5], bytes(range(20))),
            f"{module}.weight_packed": ("I32", [4, 1], b"p" * 16),
            f"{module}.weight_scale": ("F16", [4, 1], b"s" * 8),
            f"{module}.weight_shape": ("I64", [2], b"h" * 16),
            f"model.language_model.layers.{i}.norm.weight": ("BF16", [2], b"norm"),
        }
    for name, tensors in shards.items():
        write(quant / name, tensors)
    (quant / tool.INDEX).write_text(json.dumps(
        {"metadata": {"total_size": 1}, "weight_map": {n: f for f, t in shards.items() for n in t}}))
    section = {"quant_method": "compressed-tensors", "ignore": ["lm_head"]}
    (quant / "config.json").write_text(json.dumps({"model_type": "x", "quantization_config": section}))
    (quant / "quantization_config.json").write_text(json.dumps(section))
    monkeypatch.setattr(tool, "Donor", lambda repo, revision: FakeDonor(donor))

    def run(step, *extra):
        monkeypatch.setattr(sys, "argv", ["x", step, "--quant", str(quant), "--blob", str(tmp_path / "b.safetensors"),
                                          "--out", str(tmp_path / "out"), "--expected", "2", *extra])
        return tool.main()

    return tmp_path, quant, shards, run


def test_plan_writes_nothing(world):
    tmp, _, _, run = world
    assert run("plan") == 0
    assert sorted(p.name for p in tmp.iterdir()) == ["donor", "quant"]


def test_build_replaces_the_projections_and_nothing_else(world):
    tmp, quant, shards, run = world
    before = {p.name: p.read_bytes() for p in quant.iterdir()}
    run("fetch")
    run("build")
    out = tmp / "out"
    expected = {n: t for tensors in shards.values() for n, t in tensors.items() if not any(m in n for m in MODULES)}
    built = {n: t for p in sorted(out.glob("*.safetensors")) for n, t in read(p).items()}
    assert built == {**expected, **SWIFT}
    assert os.path.samefile(out / "tail.safetensors", quant / "tail.safetensors")
    assert set(json.loads((out / tool.INDEX).read_text())["weight_map"]) == set(built)
    for name, pick in (("config.json", lambda c: c["quantization_config"]), ("quantization_config.json", lambda c: c)):
        assert pick(json.loads((out / name).read_text()))["ignore"] == ["lm_head", *MODULES]
    assert {p.name: p.read_bytes() for p in quant.iterdir()} == before


def test_fetch_reads_again_what_the_disk_lost(world, capsys):
    tmp, _, _, run = world
    run("fetch")
    blob = tmp / "b.safetensors"
    raw = bytearray(blob.read_bytes())
    raw[-1] ^= 1
    blob.write_bytes(raw)
    with pytest.raises(SystemExit, match="incomplete or changed"):
        run("build")
    assert not (tmp / "out").exists()
    capsys.readouterr()
    run("fetch")
    assert "1 already here, 1 to read" in capsys.readouterr().out
    assert read(blob) == SWIFT


def test_refusals(world):
    tmp, quant, _, run = world
    with pytest.raises(SystemExit, match="expected"):
        run("plan", "--expected", "3")
    run("fetch")
    (tmp / "out").mkdir()
    with pytest.raises(FileExistsError):
        run("build")
    index = json.loads((quant / tool.INDEX).read_text())
    index["weight_map"][MODULES[0] + ".weight"] = "s0.safetensors"
    (quant / tool.INDEX).write_text(json.dumps(index))
    with pytest.raises(SystemExit, match="not in packed form"):
        run("plan")
