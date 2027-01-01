"""key_guard.KeyGuard: no request without a key, but for the three probes of this host.

Pure ASGI calls: no server, no engine, standard library only.  Run with pytest
(`python -m pytest myia_vllm/tests/test_key_guard.py`) or alone, in the engine image too
(`PYTHONPATH=/middleware python3 - < myia_vllm/tests/test_key_guard.py`).
"""

import asyncio
import json
import os
import pickle
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import key_guard  # the engine image: /middleware is on PYTHONPATH
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "middleware"))
    import key_guard

CURRENT = "k-current-test-only"
PREVIOUS = "k-previous-test-only"
ENV_NAMES = ("VLLM_API_KEY", "VLLM_API_KEY_OLD", "VLLM_LOG_DIR", "KEY_GUARD_LOG_MAX_BYTES")
REFUSAL = json.dumps({"error": "Unauthorized"}).encode()
# Measured open on 31/12 before the guard: /invocations, /tokenize, /detokenize, /version,
# /load, /openapi.json, /docs, /health_generate.  /health_generate is not /health.
PROTECTED = [
    "POST /invocations",
    "POST /tokenize",
    "POST /detokenize",
    "GET /version",
    "GET /load",
    "GET /openapi.json",
    "GET /docs",
    "GET /health_generate",
    "GET /health_generate/",
    "GET /tokenize/",
    "GET /v1/health",
    "GET /",
    "GET /v1/models",
    "POST /v1/chat/completions",
    "POST /inference",
]
PROBES = ["GET /health", "GET /health/", "HEAD /health", "GET /ping", "GET /metrics"]


class App:
    """What stands behind the guard: keeps the scopes it receives, answers 200."""

    def __init__(self):
        self.seen = []

    async def __call__(self, scope, receive, send):
        self.seen.append(scope)
        if scope["type"] == "http":
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"through"})
        elif scope["type"] == "websocket":
            await send({"type": "websocket.accept"})


def run(guard, method, path, authorization=None, kind="http", headers=(), **scope_extra):
    """One request through the guard: (status, body, every message the guard sent)."""
    raw_headers = [(name.encode(), value.encode("latin-1")) for name, value in headers]
    if authorization is not None:
        raw_headers.append((b"authorization", authorization.encode("latin-1")))
    scope = {
        "type": kind,
        "asgi": {"version": "3.0"},
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": raw_headers,
        "client": ("127.0.0.1", 4242),
    }
    if kind == "http":
        scope["method"] = method
    scope.update(scope_extra)
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    # asyncio.run waits for the executor before it returns: the journal line is written.
    asyncio.run(guard(scope, receive, send))
    status = next((m["status"] for m in sent if m["type"] == "http.response.start"), None)
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status, body, sent


class KeyGuardTest(unittest.TestCase):
    def setUp(self):
        self.before = {name: os.environ.get(name) for name in ENV_NAMES}
        self.dir = Path(tempfile.mkdtemp(prefix="key-guard-test-"))
        os.environ.update(
            {"VLLM_API_KEY": CURRENT, "VLLM_API_KEY_OLD": "", "VLLM_LOG_DIR": str(self.dir)}
        )
        os.environ.pop("KEY_GUARD_LOG_MAX_BYTES", None)

    def tearDown(self):
        for name, value in self.before.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        shutil.rmtree(self.dir, ignore_errors=True)

    def guard(self, **env):
        os.environ.update(env)
        return key_guard.KeyGuard(App())

    def journal(self):
        """Every line of the refusal journal and of its predecessor, as dictionaries."""
        found = []
        for name in ("key_guard_refusals.jsonl", "key_guard_refusals.jsonl.1"):
            path = self.dir / name
            if path.exists():
                found += [json.loads(line) for line in path.read_text().splitlines() if line]
        return found

    def test_no_key_in_the_environment_refuses_to_start(self):
        for empty in ({"VLLM_API_KEY": ""}, {"VLLM_API_KEY": "", "VLLM_API_KEY_OLD": ""}):
            with self.subTest(empty=empty), self.assertRaises(RuntimeError):
                self.guard(**empty)

    def test_the_previous_key_alone_starts_the_guard_and_passes(self):
        guard = self.guard(VLLM_API_KEY="", VLLM_API_KEY_OLD=PREVIOUS)
        self.assertEqual(run(guard, "POST", "/invocations", "Bearer " + PREVIOUS)[:2], (200, b"through"))
        self.assertEqual(run(guard, "POST", "/invocations", "Bearer " + CURRENT)[0], 401)

    def test_without_a_key_every_route_is_refused_and_never_reaches_the_app(self):
        guard = self.guard()
        for route in PROTECTED:
            method, path = route.split(" ")
            with self.subTest(route=route):
                self.assertEqual(run(guard, method, path)[:2], (401, REFUSAL))
        self.assertEqual(guard.app.seen, [])

    def test_the_three_probes_are_read_without_a_key(self):
        guard = self.guard()
        for route in PROBES:
            method, path = route.split(" ")
            with self.subTest(route=route):
                self.assertEqual(run(guard, method, path)[:2], (200, b"through"))
        self.assertEqual(len(guard.app.seen), len(PROBES))

    def test_the_current_and_the_previous_key_pass(self):
        guard = self.guard(VLLM_API_KEY_OLD=PREVIOUS)
        for key in (CURRENT, PREVIOUS):
            with self.subTest(key=key):
                self.assertEqual(run(guard, "POST", "/invocations", "Bearer " + key)[0], 200)
                self.assertEqual(run(guard, "GET", "/health", "Bearer " + key)[0], 200)

    def test_anything_else_in_the_authorization_header_is_refused(self):
        guard = self.guard(VLLM_API_KEY_OLD=PREVIOUS)
        wrong = CURRENT + "x", CURRENT[:-1] + "z", CURRENT.upper(), "", " "
        for token in wrong:
            with self.subTest(token=token):
                self.assertEqual(run(guard, "POST", "/invocations", "Bearer " + token)[0], 401)
        for header in ("Basic " + CURRENT, "Bearer", "Bearer  " + CURRENT, CURRENT):
            with self.subTest(header=header):
                self.assertEqual(run(guard, "POST", "/invocations", header)[0], 401)
        self.assertEqual(guard.app.seen, [])

    def test_options_passes_whatever_the_route(self):
        guard = self.guard()
        for path in ("/invocations", "/v1/chat/completions", "/"):
            with self.subTest(path=path):
                self.assertEqual(run(guard, "OPTIONS", path)[0], 200)

    def test_scopes_that_are_not_requests_pass(self):
        guard = self.guard()
        for scope_type in ("lifespan", "lifespan.startup.complete"):
            scope = {"type": scope_type}
            asyncio.run(guard(scope, None, None))
        self.assertEqual([s["type"] for s in guard.app.seen], ["lifespan", "lifespan.startup.complete"])

    def test_a_root_path_is_not_part_of_the_route(self):
        guard = self.guard()
        for path, status in (("/api/health", 200), ("/api/invocations", 401), ("/api/v1/models", 401)):
            with self.subTest(path=path):
                got = run(guard, "GET", path, root_path="/api")[0]
                self.assertEqual(got, status)

    def test_a_websocket_without_a_key_is_closed(self):
        guard = self.guard()
        status, _, sent = run(guard, None, "/v1/realtime", kind="websocket")
        self.assertEqual((status, sent), (None, [{"type": "websocket.close", "code": 4401}]))
        _, _, sent = run(guard, None, "/v1/realtime", "Bearer " + CURRENT, kind="websocket")
        self.assertEqual(sent, [{"type": "websocket.accept"}])

    def test_a_guard_that_cannot_read_the_request_refuses_it(self):
        guard = self.guard()
        for broken, route in (("_bearer", ("POST", "/invocations", "Bearer " + CURRENT)),
                              ("_paths", ("GET", "/health", None))):
            with self.subTest(broken=broken), mock.patch.object(
                key_guard, broken, side_effect=RuntimeError("broken")
            ):
                self.assertEqual(run(guard, *route)[:2], (401, REFUSAL))
        self.assertEqual(guard.app.seen, [])

    def test_the_guard_holds_the_keys_as_digests_only(self):
        guard = self.guard(VLLM_API_KEY_OLD=PREVIOUS)
        dumped = pickle.dumps(guard)
        self.assertNotIn(CURRENT.encode(), dumped)
        self.assertNotIn(PREVIOUS.encode(), dumped)
        self.assertNotIn(CURRENT, repr(guard))
        self.assertEqual(len(guard._digests), 2)

    def test_a_refusal_is_noted_without_any_part_of_a_key(self):
        guard = self.guard()
        run(guard, "POST", "/invocations", "Bearer " + CURRENT + "-wrong",
            headers=[("x-forwarded-for", "203.0.113.7, 10.0.0.1"), ("x-real-ip", "203.0.113.7"),
                     ("user-agent", "UA-" * 300)])
        lines = self.journal()
        self.assertEqual(len(lines), 1)
        line = lines[0]
        self.assertEqual((line["method"], line["path"], line["status"]), ("POST", "/invocations", 401))
        self.assertEqual(line["client"], "127.0.0.1:4242")
        self.assertEqual(line["x_forwarded_for"], "203.0.113.7, 10.0.0.1")
        self.assertEqual(line["x_real_ip"], "203.0.113.7")
        self.assertEqual(line["user_agent"], ("UA-" * 300)[:300])
        self.assertTrue({"ts", "method", "path", "status", "client"} <= set(line))
        self.assertNotIn("authorization", {k.lower() for k in line})
        text = (self.dir / "key_guard_refusals.jsonl").read_text()
        self.assertNotIn(CURRENT, text)
        self.assertNotIn(CURRENT + "-wrong", text)

    def test_a_request_that_passes_leaves_no_line(self):
        guard = self.guard()
        run(guard, "POST", "/invocations", "Bearer " + CURRENT)
        run(guard, "GET", "/health")
        self.assertEqual(self.journal(), [])

    def test_the_journal_starts_again_at_its_cap_and_keeps_one_predecessor(self):
        guard = self.guard(KEY_GUARD_LOG_MAX_BYTES="300")
        path = "/invocations/" + "p" * 200
        for _ in range(5):
            run(guard, "POST", path)
        current = self.dir / "key_guard_refusals.jsonl"
        previous = self.dir / "key_guard_refusals.jsonl.1"
        kept = self.journal()
        self.assertEqual(len(kept), 2)
        # Une ligne depasse le plafond de 300 octets : chaque ecriture fait tourner le journal,
        # une ligne par fichier.  Leur longueur varie de quelques octets avec la representation
        # de `ts` (round(time.time(), 3) perd ses zeros de fin), donc on compte les lignes.
        self.assertGreaterEqual(current.stat().st_size, 300)
        self.assertGreaterEqual(previous.stat().st_size, 300)
        self.assertEqual(len(current.read_text(encoding="utf-8").splitlines()), 1)
        self.assertEqual(len(previous.read_text(encoding="utf-8").splitlines()), 1)
        self.assertFalse((self.dir / "key_guard_refusals.jsonl.2").exists())
        self.assertEqual([line["path"] for line in kept], [path, path])

    def test_a_journal_that_cannot_be_written_does_not_stop_the_refusal(self):
        blocker = self.dir / "not-a-folder"
        blocker.write_text("")
        guard = self.guard(VLLM_LOG_DIR=str(blocker / "logs"))
        self.assertEqual(run(guard, "POST", "/invocations")[:2], (401, REFUSAL))
        self.assertFalse((blocker / "logs").exists())


if __name__ == "__main__":
    unittest.main()
