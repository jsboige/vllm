#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A `diff` report cut at the token cap is not a report.

Measured on the 151 real config pairs of the #624 campaign (25/12, one turn):
with thinking on, 83 generations hit the 1000-token cap and the gate accepted 58
of them, because a cut reasoning trace does cite every key. The contract now
sends `enable_thinking: false` to the local worker and refuses a cut answer.

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_diff_truncated.py -v
Red proof: VOLTRON_SERVER_SRC=<server before the fix> python -m pytest ...
"""
import json
import tempfile
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from test_voltron_duo import load_module

A, B = {"temp": 42, "mode": "eco"}, {"temp": 57, "mode": "turbo"}
DIFF = {"type": "diff", "a": json.dumps(A), "b": json.dumps(B)}
WHOLE = "temp vaut 42 en A et 57 en B ; mode vaut eco en A et turbo en B"
CUT = "We need to report: temp 42 -> 57, mode eco -> turbo. So the answer should"


@contextmanager
def engine(mod, *turns):
    """Stub engine: turn N answers turns[N] = (content, finish_reason), the last
    one repeating. Yields the request bodies it received."""
    bodies = []

    class Stub(BaseHTTPRequestHandler):
        def do_POST(self):
            bodies.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            content, finish = turns[min(len(bodies), len(turns)) - 1]
            out = json.dumps({"choices": [{"message": {"content": content},
                                           "finish_reason": finish}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    mod.ENGINE_URL = "http://127.0.0.1:%d" % srv.server_address[1]
    mod.HUB_KEY = None
    try:
        yield bodies
    finally:
        srv.shutdown()
        srv.server_close()


def server():
    return load_module(tempfile.mkdtemp(prefix="vdt_"))


def test_a_cut_report_is_repaired_even_though_it_cites_every_key():
    mod = server()
    with engine(mod, (CUT, "length"), (WHOLE, "stop")) as bodies:
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is True and res["turns"] == 2 and res["answer"] == WHOLE, res
    assert [b["chat_template_kwargs"] for b in bodies] == [{"enable_thinking": False}] * 2
    assert "coupée" in bodies[1]["messages"][-1]["content"]


def test_a_report_cut_on_every_turn_is_refused():
    mod = server()
    with engine(mod, (CUT, "length")) as bodies:
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is False and "coupée à la limite de 1000 jetons" in res["detail"], res
    assert len(bodies) == 1 + mod.MAX_REPAIR_ROUNDS


def test_the_other_contracts_are_untouched():
    mod = server()
    task = {"type": "numbers", "data": "charge 71 %", "numbers": [71],
            "report_prompt": "Rédige le rapport"}
    with engine(mod, ("la charge est de 71 %", "length")) as bodies:
        res = mod.run_task(task)
    assert res["ok"] is True and res["turns"] == 1, res
    assert "chat_template_kwargs" not in bodies[0]
