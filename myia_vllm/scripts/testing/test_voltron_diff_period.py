#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A sentence period right after a cited `diff` value is not a missing value.

Measured on the 604 answers of the 25/12 `diff` replays (151 config pairs,
four payloads): 15 reports the gate refused as "clés non citées ou valeurs
absentes" did cite every key and both values, each value just ended its
sentence ("A=null, B=512.", "B = 0.82.", "B = true."). The lookahead of
cited() forbade any period after the value. A period still binds the value to
a dotted token when a word character follows (42.5, 42.beta): those stay
refused, and none of the 243 accepted answers changes verdict.

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_diff_period.py -v
Red proof: a copy of this directory holding the real_task_bench.py of before
the fix, VOLTRON_SERVER_SRC pointing at the server of that copy — 6 of the 12
fail there (the quoted string is cited by its bare form as well).
"""
import json
import tempfile

import pytest

from test_voltron_diff_truncated import engine
from test_voltron_duo import load_module
from test_voltron_extract_spec import load_module as load_server

A = {"mem_limit": None, "pids_limit": None, "memswap_limit": None}
B = {"mem_limit": "8g", "pids_limit": 512, "memswap_limit": "8g"}
DIFF = {"type": "diff", "a": json.dumps(A), "b": json.dumps(B)}
# answer of the 25/12 replay on this pair, refused by the gate before the fix
REPORT = ('Rapport : 1er clé divergente - mem_limit : A=null, B="8g". '
          '2e clé divergente - pids_limit : A=null, B=512. '
          '3e clé divergente - memswap_limit : A=null, B="8g".')

ACCEPTED = [
    ("integer", {"pids_limit": [None, 512]},
     "pids_limit est null en A et vaut 512."),
    ("decimal", {"gpu_memory_utilization": ["0.92", "0.82"]},
     "gpu_memory_utilization passe de 0.92 à 0.82."),
    ("structured", {"mm_processor_kwargs": [None, '{"max_pixels":774000}']},
     'mm_processor_kwargs est null en A et vaut {"max_pixels":774000}.'),
    ("boolean", {"enable_prefix_caching": [None, True]},
     "enable_prefix_caching est null en A et vaut true."),
    ("quoted string", {"memswap_limit": [None, "256m"]},
     'memswap_limit est null en A et vaut "256m".'),
    ("list", {"labels": [None, ["autoheal=False"]]},
     'labels est null en A et vaut ["autoheal=False"].'),
]
REFUSED = [
    ("integer prefix of a decimal", {"temp": [42, 57]}, "temp passe de 42 à 57.5"),
    ("dotted token", {"temp": [42, 57]}, "temp passe de 42 à 57.beta"),
    ("fractional part standing for the value", {"seuil": [14, 2.71]},
     "seuil vaut 3.14 en A et 2.71 en B."),
    ("absent value", {"pids_limit": [None, 512]},
     "pids_limit est null en A et garde son ancienne valeur."),
    ("value glued to a word", {"temp": [42, 57]}, "temp passe de 42 à 57abc"),
]


def gate(mod, diff):
    return mod.build_contract({"type": "diff", "a": json.dumps({k: v[0] for k, v in diff.items()}),
                               "b": json.dumps({k: v[1] for k, v in diff.items()})})[2]


@pytest.mark.parametrize("_label, diff, report", ACCEPTED, ids=[c[0] for c in ACCEPTED])
def test_a_value_ending_its_sentence_is_cited(_label, diff, report):
    ok, detail = gate(load_server(tempfile.mkdtemp(prefix="vdp_")), diff)(report)
    assert ok is True, detail


@pytest.mark.parametrize("_label, diff, report", REFUSED, ids=[c[0] for c in REFUSED])
def test_a_value_that_continues_a_token_is_still_refused(_label, diff, report):
    ok, detail = gate(load_server(tempfile.mkdtemp(prefix="vdp_")), diff)(report)
    assert ok is False and "clés non citées ou valeurs absentes" in detail, detail


def test_a_faithful_report_ending_with_a_period_is_delivered_in_one_turn():
    mod = load_module(tempfile.mkdtemp(prefix="vdp_"))
    with engine(mod, (REPORT, "stop")) as bodies:
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is True and res["turns"] == 1 and res["answer"] == REPORT, res
    assert len(bodies) == 1  # before the fix: one repair turn per round, then a refusal
