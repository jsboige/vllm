"""Reasoning parser `muse_answer`: the family `muse`, plus constraints that reach the answer.

vLLM applies `response_format` and `structured_outputs` once the reasoning has ended. Neither
Muse family counts `to=user<|message|>` as that end, only a tool header, so the engine runs the
request unconstrained and says nothing: a JSON schema, a choice or a regex has no effect (measured
on 2026-12-22 on the served image; upstream main had the same code that day). A tool header, on the
other hand, does start the constraint, and would force the caller's schema onto the body of the call.

This parser changes that one decision: the constraint starts at the message addressed to the user and
nowhere else. Splitting the text into reasoning, content and tool calls stays the job of `muse`: with
an engine-based parser the API server does not call this method, only the constraint manager does.

    --reasoning-parser-plugin /middleware/muse_answer_constraint.py
    --reasoning-parser muse_answer --tool-call-parser muse

Proof without a GPU: `myia_vllm/scripts/testing/muse_parser_check.py constraint`.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from vllm.parser.muse import _route_header
from vllm.reasoning import ReasoningParserManager
from vllm.reasoning.muse_engine_reasoning_parser import MuseEngineReasoningParser

HEADER_TOKENS = 64


@ReasoningParserManager.register_module("muse_answer", force=True)
class MuseAnswerReasoningParser(MuseEngineReasoningParser):
    def is_reasoning_end_streaming(self, input_ids: Sequence[int], delta_ids: Iterable[int]) -> bool:
        message, *boundaries = (self.vocab.get(t) for t in ("<|message|>", "<|start|>", "<|eom|>", "<|eot|>"))
        stop = len(input_ids)
        for pos in range(max(stop - len(list(delta_ids)), 0), stop):
            if input_ids[pos] != message:
                continue
            begin = pos
            while begin > 0 and pos - begin < HEADER_TOKENS and input_ids[begin - 1] not in (message, *boundaries):
                begin -= 1
            header = self.model_tokenizer.decode([input_ids[i] for i in range(begin, pos)])
            if _route_header(header) == ("CONTENT_HEADER", "user"):
                return True
        return False
