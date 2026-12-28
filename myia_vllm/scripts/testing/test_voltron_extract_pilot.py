"""The extract pilot's bookkeeping, without a service or a model.

The three read-through corrections of #746 are pinned here: a refused-but-
correct row is a `false_reject` (not a "legitimate rejection"), a transport
failure leaves every rate and every percentile, and an empty title has its
own false-ok class instead of inflating `prefixe-tronque`.
"""
import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PATH = (Path(__file__).resolve().parent.parent / "adoption"
        / "voltron_extract_pilot.py")
spec = importlib.util.spec_from_file_location("voltron_extract_pilot", PATH)
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)


def row(numero, ok, correct, dt_s=0.5, answer='{"numero": 1}', stage="a",
        transport=False, champs=None):
    """A results row shaped like the ones run_pass writes."""
    return {
        "pass": "p1", "i": numero, "numero": numero, "ok": ok, "stage": stage,
        "turns": 1, "transport": transport, "dt_s": dt_s,
        "champs": champs if champs is not None else {f: correct for f in pilot.FIELDS},
        "correct": correct, "detail": "", "answer": answer,
    }


# -- 1. the refused-but-correct count is named for what it is ----------------

def test_a_refused_but_correct_row_is_a_false_reject():
    rows = [row(1, True, False),     # gate let through, wrong -> false-ok
            row(2, False, True),     # gate refused, right   -> false-reject
            row(3, True, True)]      # gate let through, right
    s = pilot.summarise(rows, 3.0, "t")
    assert s["gate_ok"] == 2
    assert s["correct"] == 2
    assert s["false_ok"] == 1
    assert s["false_reject"] == 1
    assert "legit_reject" not in s


# -- 2. transport failures leave the rates and the percentiles ---------------

def test_transport_rows_leave_the_rates_and_the_percentiles():
    rows = [row(1, True, True, dt_s=0.5),
            row(2, True, True, dt_s=1.0),
            row(3, False, False, dt_s=0.0, stage="http-503", transport=True)]
    s = pilot.summarise(rows, 2.0, "t")
    assert s["n"] == 3
    assert s["measured"] == 2
    assert s["transport"] == 1
    assert s["transport_stages"] == {"http-503": 1}
    # The 0.0 of the failed call must not survive in the percentiles.
    assert s["p50_s"] == 0.75
    assert s["max_s"] == 1.0
    # Nor may it be counted as a refusal-correct or a false-ok.
    assert s["false_reject"] == 0
    assert s["false_ok"] == 0
    assert s["fields_ok"] == {f: 2 for f in pilot.FIELDS}


# -- 3. an empty title is its own class, a real truncation stays one ---------

def test_empty_title_is_its_own_class_not_a_truncation():
    truth = {11: "Le vrai titre complet"}
    rows = [row(11, True, False, answer=json.dumps({"titre": "   "}))]
    classes = pilot.breakdown(rows, truth)
    assert classes == {"titre-vide": 1}


def test_a_truncated_title_is_still_a_truncation():
    # The class matches a kept SUFFIX: on the 240-row ledger the reader dropped
    # the beginning of the title ("[Bugfix][LoRA][Perf] Use grouped LoRA...")
    # and returned the tail. The name `prefixe-tronque` is historical and is
    # kept so the new ledger stays comparable with the published one.
    truth = {12: "fix(voltron): Le vrai titre complet"}
    rows = [row(12, True, False, answer=json.dumps({"titre": "Le vrai titre complet"}))]
    classes = pilot.breakdown(rows, truth)
    assert classes == {"prefixe-tronque": 1}


def test_an_internal_substring_is_not_mistaken_for_a_truncation():
    truth = {13: "Le vrai titre complet"}
    rows = [row(13, True, False, answer=json.dumps({"titre": "vrai titre"}))]
    classes = pilot.breakdown(rows, truth)
    assert classes == {"sous-chaine-interne": 1}


# -- 4. post() flags what never reached the gate ----------------------------

def test_an_unreachable_endpoint_is_a_transport_failure():
    # Port 1 is not listening; the connection is refused, not timed out.
    out = pilot.post("http://127.0.0.1:1", "k", "/v1/task", {}, timeout=2)
    assert out["transport"] is True
    assert out["ok"] is False
    assert out["stage"] == "client-error"


def test_a_non_object_json_body_is_a_transport_failure():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            # drain the request body: left unread, the close sends an RST
            # (10053) that now and then aborts the client's read (3/60 measured)
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            body = b"[]"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    try:
        out = pilot.post("http://127.0.0.1:%d" % server.server_port, "k",
                         "/v1/task", {}, timeout=5)
    finally:
        server.server_close()
        thread.join(timeout=5)
    assert out["transport"] is True
    assert out["ok"] is False


def test_a_normal_answer_is_not_flagged_as_transport():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            # drain the request body: left unread, the close sends an RST
            # (10053) that now and then aborts the client's read (3/60 measured)
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            body = json.dumps({"ok": True, "stage": "a", "answer": "{}"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    try:
        out = pilot.post("http://127.0.0.1:%d" % server.server_port, "k",
                         "/v1/task", {}, timeout=5)
    finally:
        server.server_close()
        thread.join(timeout=5)
    assert out["transport"] is False
    assert out["ok"] is True
    assert out["stage"] == "a"
