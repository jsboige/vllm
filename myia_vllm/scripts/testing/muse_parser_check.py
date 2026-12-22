#!/usr/bin/env python3
"""Do Muse's tool calls and messages reach the client intact?

Muse Glimmer 1.5 writes an answer as addressed messages: `to=self` (reasoning),
`to=commentary` (a sentence for the user before a tool call), `to=<tool>`, `to=user`.
vLLM ships two parser families for it. Measured on 2026-12-22 on the served image:

  muse_glimmer  drops every `to=commentary` message, hands raw markup to the client when the
                answer ends without a `to=user` message, and decodes a parameter declared
                `string` whenever its text happens to be valid JSON (`"42"` arrives as 42).
  muse          keeps all three.

Neither applies `response_format` or `structured_outputs`: the engine waits for a tool header before
it enforces anything. `muse_answer` (middleware/muse_answer_constraint.py) does, at `to=user`.

Three modes, no third-party package needed for the first one:

  live    (host)       python muse_parser_check.py live [--env-file F] [--url U]
          Sends five short requests to the engine and judges what the client receives.
  replay  (container)  docker run --rm --network none --entrypoint python3 \\
                         -v <this folder>:/s:ro -v <tokenizer folder>:/m:ro -v <cases folder>:/c:ro \\
                         <image> /s/muse_parser_check.py replay --cases /c/cases.json --tokenizer /m
          Runs recorded raw outputs through both families, whole and token by token. No GPU.
          --families takes tool:reasoning pairs too, --plugin loads a reasoning parser file.
  constraint  (container, same mounts)  ... constraint --tokenizer /m --plugin /p/muse_answer_constraint.py
          Feeds token sequences to the engine's own constraint manager and tells where each parser
          starts to enforce a JSON schema. No GPU.

Exit: 0 = everything intact, 1 = at least one defect, 2 = nothing could be judged.
The API key is read from VLLM_API_KEY_MEDIUM in the env file and never printed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

VERDICT = {
    "type": "object",
    "properties": {"verdict": {"type": "string", "enum": ["ZX-ALPHA", "ZX-BETA"]}, "n": {"type": "integer"}},
    "required": ["verdict", "n"],
    "additionalProperties": False,
}
MARKUP = re.compile(r"<\|(?:start|message|eom|eot)\|>|<atem:|to=[A-Za-z0-9_.\-]+<\|")
COMMENTARY = re.compile(r"to=commentary<\|message\|>(.*?)(?=<\|eom\|>|<\|eot\|>|<\|start\|>|$)", re.DOTALL)


def _tool(name: str, **props: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": name.replace("_", " "),
            "parameters": {
                "type": "object",
                "properties": {k: {"type": v} for k, v in props.items()},
                "required": list(props),
            },
        },
    }


TOOLS = [
    _tool("write_file", path="string", content="string"),
    _tool("read_file", path="string"),
    _tool(
        "assemblage-proposer_assemblage",
        canoniques="string",
        marge_g="integer",
        marge_h="integer",
        pas_col="integer",
        pas_ligne="integer",
    ),
]
STRINGS = {
    t["function"]["name"]: {
        k for k, v in t["function"]["parameters"]["properties"].items() if v["type"] == "string"
    }
    for t in TOOLS
}


def judge(raw: str | None, content: str | None, calls: list[tuple[str, str]]) -> list[str]:
    """Defects in what the client received. `raw` is the model's own text, when known."""
    found = []
    if MARKUP.search(content or ""):
        found.append("markup in the content")
    for name, arguments in calls:
        try:
            values = json.loads(arguments)
        except ValueError:
            found.append(f"{name}: arguments are not JSON")
            continue
        for key in sorted(STRINGS.get(name, ())):
            if key in values and not isinstance(values[key], str):
                found.append(f"{name}.{key}: declared string, received {type(values[key]).__name__}")
    if raw is not None:
        for body in COMMENTARY.findall(raw):
            if body.strip() and body.strip() not in (content or ""):
                found.append("commentary lost")
                break
    return found


# --- live ------------------------------------------------------------------

_CALL = {"id": "c1", "type": "function", "function": {"name": "read_file", "arguments": '{"path": "notes.txt"}'}}
LIVE = {
    "json text in a string": (
        'Write the file config.json containing exactly {"port": 5002, "debug": true}. Use write_file once.', TOOLS[:2]),
    "number in a string": ("Write the file VERSION containing exactly 42. Use write_file once.", TOOLS[:2]),
    "a sentence, then a call": (
        "First tell me in one sentence what you are about to do, then read the file notes.txt with read_file.", TOOLS[:2]),
    "after a refused call": (
        [{"role": "user", "content": "Read notes.txt, then summarise it."},
         {"role": "assistant", "content": None, "tool_calls": [_CALL]},
         {"role": "tool", "tool_call_id": "c1", "content": "ERROR: permission denied"}], TOOLS[:2]),
}


def follows_verdict(content: str | None) -> bool:
    """Is this answer one the VERDICT schema allows? No model writes ZX-ALPHA by chance."""
    try:
        value = json.loads(content or "")
    except ValueError:
        return False
    return (
        isinstance(value, dict)
        and set(value) == {"verdict", "n"}
        and value["verdict"] in VERDICT["properties"]["verdict"]["enum"]
        and type(value["n"]) is int
    )


def _key(env_file: str) -> str:
    with open(env_file, encoding="utf-8") as f:
        for line in f:
            if line.startswith("VLLM_API_KEY_MEDIUM="):
                return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("VLLM_API_KEY_MEDIUM not found in the env file")


def _post(url: str, key: str, body: dict) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(request, timeout=300) as answer:
        return json.loads(answer.read().decode())


def live(a: argparse.Namespace) -> int:
    key, base = _key(a.env_file), a.url.rstrip("/")
    judged = defects = 0
    for label, (messages, tools) in LIVE.items():
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        try:
            choice = _post(f"{base}/v1/chat/completions", key, {
                "model": a.model, "messages": messages, "tools": tools, "tool_choice": "auto",
                "temperature": 0.0, "max_tokens": 2500, "return_token_ids": True})["choices"][0]
            raw = _post(f"{base}/detokenize", key, {"model": a.model, "tokens": choice.get("token_ids") or []})["prompt"]
        except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
            print(f"not judged  {label}: {type(e).__name__}")
            continue
        message = choice["message"]
        calls = [(c["function"]["name"], c["function"]["arguments"]) for c in message.get("tool_calls") or []]
        found = judge(raw or None, message.get("content"), calls)
        judged += 1
        defects += bool(found)
        print(f"{'DEFECT' if found else 'ok':11s} {label}{': ' + '; '.join(found) if found else ''}")
    try:
        answer = _post(f"{base}/v1/chat/completions", key, {
            "model": a.model, "messages": [{"role": "user", "content": "Is 7 a prime number? Give your verdict."}],
            "temperature": 0.0, "max_tokens": 1500,
            "response_format": {"type": "json_schema", "json_schema": {"name": "verdict", "schema": VERDICT}},
        })["choices"][0]["message"].get("content")
        judged += 1
        if follows_verdict(answer):
            print(f"{'ok':11s} JSON schema")
        else:
            defects += 1
            print(f"{'DEFECT':11s} JSON schema: not applied, received {(answer or '')[:60]!r}")
    except (urllib.error.URLError, OSError, KeyError, ValueError) as e:
        print(f"not judged  JSON schema: {type(e).__name__}")
    print(f"{judged} judged, {defects} with a defect")
    return 2 if not judged else 1 if defects else 0


# --- replay ----------------------------------------------------------------


def _plugin(path: str | None) -> None:
    if path:
        from vllm.reasoning import ReasoningParserManager

        ReasoningParserManager.import_reasoning_parser(path)


def _field(obj: object, name: str):
    return obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)


def replay(a: argparse.Namespace) -> int:
    from vllm.entrypoints.openai.chat_completion.protocol import ChatCompletionRequest
    from vllm.parser.parser_manager import ParserManager
    from vllm.tokenizers import get_tokenizer

    _plugin(a.plugin)
    tokenizer = get_tokenizer(a.tokenizer)
    prompt = tokenizer.encode("<|start|>user<|message|>x<|eom|><|start|>assistant", add_special_tokens=False)
    with open(a.cases, encoding="utf-8") as f:
        cases = json.load(f)
    worst = 2
    for family in a.families.split(","):
        parser_cls = ParserManager.get_parser(
            tool_parser_name=family.split(":")[0], reasoning_parser_name=family.split(":")[-1], enable_auto_tools=True)
        defects = 0
        for case in cases:
            raw = case["raw"]
            ids = tokenizer.encode(raw, add_special_tokens=False)

            def request() -> ChatCompletionRequest:
                tools = {"tools": TOOLS, "tool_choice": "auto"} if case["tools"] else {}
                return ChatCompletionRequest(model="m", messages=[{"role": "user", "content": "x"}], **tools)

            req = request()
            parser = parser_cls(tokenizer, req.tools)
            _, content, calls = parser.parse(
                raw, parser.adjust_request(req), enable_auto_tools=case["tools"], model_output_token_ids=ids)
            whole = judge(raw, content, [(c.name, c.arguments) for c in calls or []])

            req = request()
            parser = parser_cls(tokenizer, req.tools)
            req = parser.adjust_request(req)
            text, done, streamed, pieces = "", 0, "", {}
            for i in range(len(ids)):
                now = tokenizer.decode(ids[: i + 1])
                if now.endswith("\ufffd") and i + 1 < len(ids):
                    continue
                delta = parser.parse_delta(
                    delta_text=now[len(text):], delta_token_ids=ids[done : i + 1], request=req,
                    prompt_token_ids=prompt if not done else None, finished=i + 1 == len(ids))
                text, done = now, i + 1
                if delta is None:
                    continue
                streamed += delta.content or ""
                for c in delta.tool_calls or []:
                    slot = pieces.setdefault(c.index, ["", ""])
                    slot[0] += _field(c.function, "name") or ""
                    slot[1] += _field(c.function, "arguments") or ""
            stream = judge(raw, streamed, [tuple(p) for p in pieces.values()])
            defects += bool(whole or stream)
            print(f"{family:17s} {case['name']:28s} whole: {'; '.join(whole) or 'ok'} | stream: {'; '.join(stream) or 'ok'}")
        print(f"{family:17s} {defects} of {len(cases)} cases with a defect\n")
        worst = min(worst, 1 if defects else 0)
    return worst if cases else 2


# --- constraint ------------------------------------------------------------

_THINK = " to=self<|message|>Seven has two divisors.<|eom|><|start|>assistant"
# name, what the model writes, and the text the schema must refuse (None = it must refuse nothing)
SEQUENCES = [
    ("answer that follows the schema", _THINK + ' to=user<|message|>{"verdict": "ZX-ALPHA", "n": 7}<|eot|>', None),
    ("answer that ignores the schema", _THINK + " to=user<|message|>Yes, 7 is prime.<|eot|>", "Yes, 7 is prime."),
    ("value outside the enumeration", _THINK + ' to=user<|message|>{"verdict": "YES", "n": 7}<|eot|>', 'YES", "n": 7}'),
    ("answer cut before its end", _THINK + ' to=user<|message|>{"verdict": "ZX-ALPHA"<|eot|>', "<|eot|>"),
    ("JSON quoted in the reasoning", ' to=self<|message|>{"verdict": 3}, or to=user, no.<|eom|><|start|>assistant'
     ' to=user<|message|>{"verdict": "ZX-BETA", "n": 1}<|eot|>', None),
    ("commentary, then a tool call", _THINK + ' to=commentary<|message|>I read the file.<|eom|><|start|>assistant'
     ' to=read_file<|message|><atem:function_calls>\n<atem:invoke name="read_file">\n<atem:parameter name="path">'
     "a.txt</atem:parameter>\n</atem:invoke>\n</atem:function_calls><|eot|>", None),
]


def constraint(a: argparse.Namespace) -> int:
    import time
    from types import SimpleNamespace

    import vllm.v1.structured_output as so
    from vllm.sampling_params import SamplingParams, StructuredOutputsParams
    from vllm.tokenizers import get_tokenizer
    from vllm.v1.request import Request

    _plugin(a.plugin)
    tokenizer = get_tokenizer(a.tokenizer)
    so.cached_tokenizer_from_config = lambda model_config: tokenizer
    ends = [tokenizer.convert_tokens_to_ids(t) for t in ("<|end_of_text|>", "<|eot|>")]
    prompt = tokenizer.encode("<|start|>user<|message|>x<|eom|><|start|>assistant", add_special_tokens=False)
    worst = 2
    for name in a.parsers.split(","):
        manager = so.StructuredOutputManager(SimpleNamespace(
            parallel_config=SimpleNamespace(distributed_executor_backend="uni"),
            scheduler_config=SimpleNamespace(max_num_seqs=1),
            model_config=SimpleNamespace(
                skip_tokenizer_init=False, is_diffusion=False, get_vocab_size=lambda: len(tokenizer),
                hf_config=SimpleNamespace(model_type="muse")),
            structured_outputs_config=SimpleNamespace(
                reasoning_parser=name, reasoning_parser_plugin="", enable_in_reasoning=False,
                disable_any_whitespace=False),
            speculative_config=None, num_speculative_tokens=0))
        wrong = 0
        for label, text, refused in SEQUENCES:
            params = SamplingParams(max_tokens=512, structured_outputs=StructuredOutputsParams(json=VERDICT))
            params.structured_outputs._backend = "xgrammar"
            params.update_from_generation_config({"eos_token_id": ends}, ends[0])
            request = Request("r", list(prompt), params, None)
            manager.grammar_init(request)
            while not request.structured_output_request.is_grammar_ready:
                time.sleep(0.01)
            ids = tokenizer.encode(text, add_special_tokens=False)
            stopped = None
            for i, token in enumerate(ids):
                row = manager.grammar_bitmask({"r": request}, ["r"], {})[0]
                if not (int(row[token >> 5]) >> (token & 31)) & 1:
                    stopped = tokenizer.decode(ids[i:])
                    break
                request.append_output_token_ids(token)
                manager.accept_tokens(request, [token])
            # The token that is refused may start before the forbidden text or inside it.
            good = stopped is None if refused is None else (
                stopped is not None and text.endswith(stopped) and refused[-8:] in stopped
                and len(stopped) <= len(refused) + len("<|eot|>") + 3)
            wrong += not good
            print(f"{name:13s} {'ok' if good else 'WRONG':6s} {label}: "
                  + ("nothing refused" if stopped is None else f"refused {stopped[:28]!r}"))
        print(f"{name:13s} {wrong} of {len(SEQUENCES)} sequences wrong\n")
        worst = min(worst, 1 if wrong else 0)
    return worst


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="mode", required=True)
    v = s.add_parser("live")
    v.add_argument("--url", default="http://127.0.0.1:5002")
    v.add_argument("--model", default="muse-glimmer-15-30b")
    v.add_argument("--env-file", default="myia_vllm/.env")
    r = s.add_parser("replay")
    r.add_argument("--cases", required=True)
    r.add_argument("--tokenizer", required=True)
    r.add_argument("--families", default="muse_glimmer,muse")
    r.add_argument("--plugin")
    c = s.add_parser("constraint")
    c.add_argument("--tokenizer", required=True)
    c.add_argument("--parsers", default="muse_glimmer,muse,muse_answer")
    c.add_argument("--plugin")
    a = p.parse_args()
    return {"live": live, "replay": replay, "constraint": constraint}[a.mode](a)


if __name__ == "__main__":
    sys.exit(main())
