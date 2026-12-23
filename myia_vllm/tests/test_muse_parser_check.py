"""What the Muse parser checker calls a defect, on answers recorded on 2026-12-22."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "configs/docker/profiles/medium-muse-glimmer-15.yml"
PLUGIN = ROOT / "middleware/muse_answer_constraint.py"


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load(ROOT / "scripts/testing/muse_parser_check.py")
RAW = (" to=self<|message|>plan<|eom|><|start|>assistant to=commentary<|message|>I write the file."
       "<|eom|><|start|>assistant to=write_file<|message|><atem:function_calls>")


@pytest.mark.parametrize("content,arguments,expected", [
    ("I write the file.", '{"path": "VERSION", "content": "42"}', []),
    ("I write the file.", '{"path": "VERSION", "content": 42}', ["write_file.content: declared string, received int"]),
    ("", '{"path": "VERSION", "content": "42"}', ["commentary lost"]),
    ("I write the file.", '{"path": ', ["write_file: arguments are not JSON"]),
    ("I write the file.<|start|>assistant to=commentary<|message|>", '{"path": "a", "content": ""}', ["markup in the content"]),
])
def test_judge(content, arguments, expected):
    assert check.judge(RAW, content, [("write_file", arguments)]) == expected


@pytest.mark.parametrize("content,follows", [
    ('{"verdict": "ZX-ALPHA", "n": 7}', True),
    ('{"verdict": "YES", "n": 7}', False),
    ('{"verdict": "ZX-ALPHA", "n": true}', False),
    ('{"verdict": "ZX-ALPHA", "n": 7, "why": "prime"}', False),
    ("Yes, 7 is prime.", False),
    (None, False),
])
def test_follows_verdict(content, follows):
    assert check.follows_verdict(content) is follows


def test_the_recorded_cases_are_usable():
    cases = json.loads((ROOT / "_iteration_log/muse_glimmer_15_eval/parser_replay/cases.json").read_text(encoding="utf-8"))
    assert len(cases) == len({c["name"] for c in cases}) == 19
    assert all(set(c) >= {"name", "tools", "raw"} and "<|message|>" in c["raw"] for c in cases)


def test_the_plugin_ends_reasoning_at_the_answer_only(monkeypatch):
    """The decision alone, on whole words as tokens; the engine's own code runs in the `constraint` mode."""
    vocab = {}
    names = []

    def encode(text):
        for word in text.split():
            if word not in vocab:
                vocab[word] = len(names)
                names.append(word)
        return [vocab[word] for word in text.split()]

    class Base:
        def __init__(self):
            self.vocab = vocab
            self.model_tokenizer = SimpleNamespace(decode=lambda ids: " " + " ".join(names[i] for i in ids))

    def route(header):
        recipient = header.split("to=")[-1].strip() if "to=" in header else None
        kind = {None: "REASONING", "self": "REASONING", "user": "CONTENT", "commentary": "CONTENT"}.get(recipient, "TOOL")
        return f"{kind}_HEADER", recipient

    modules = {
        "vllm": {}, "vllm.parser": {}, "vllm.parser.muse": {"_route_header": route},
        "vllm.reasoning": {"ReasoningParserManager": SimpleNamespace(register_module=lambda *a, **k: lambda c: c)},
        "vllm.reasoning.muse_engine_reasoning_parser": {"MuseEngineReasoningParser": Base},
    }
    for name, content in modules.items():
        module = ModuleType(name)
        module.__dict__.update(content)
        module.__path__ = []
        monkeypatch.setitem(sys.modules, name, module)
    ends = load(PLUGIN).MuseAnswerReasoningParser().is_reasoning_end_streaming
    encode("<|message|> <|start|> <|eom|> <|eot|>")

    def verdicts(text):
        ids = encode(text)
        return [names[ids[i - 1]] for i in range(1, len(ids) + 1) if ends(ids[:i], ids[i - 1:i])], ids

    think = "to=self <|message|> to=user then <|eom|> <|start|> assistant "
    assert verdicts(think + "to=user <|message|> yes <|eot|>")[0] == ["<|message|>"]
    assert verdicts(think + "to=commentary <|message|> I read <|eom|> <|start|> assistant to=read_file <|message|> x")[0] == []
    _, ids = verdicts(think + "to=user <|message|> yes")
    assert ends(ids, ids) and ends(ids, ids[-2:]) and not ends(ids, ids[-1:]) and not ends(ids, [])


def test_the_profile_serves_the_repaired_parsers():
    text = PROFILE.read_text(encoding="utf-8")
    assert "--tool-call-parser ${TOOL_PARSER_MUSE15:-muse} \\" in text
    assert "--reasoning-parser ${REASONING_PARSER_MUSE15:-muse_answer --reasoning-parser-plugin" in text
    assert f"/middleware/{PLUGIN.name}" in text and "/middleware:/middleware:ro" in text
