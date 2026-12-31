"""Refuse every request that carries no valid API key, whatever its route.

Why (measured 2026-12-31 on the production engine).  vLLM's own key check guards only
the paths that start with /v1, /v2, /inference or /cohere (GUARDED_PREFIX, a documented
limit of --api-key).  On this engine /invocations — the SageMaker route, the same
generation as /v1 — /tokenize and /detokenize answered WITHOUT a key, locally and
through the public address: the journal of 31/12 holds 17 generations served without a
key between 09:30:00Z and 11:57:54Z.

Rule.  A request gets 401 {"error": "Unauthorized"} — vLLM's own refusal — unless it
carries `Authorization: Bearer <key>` with one of the two keys vLLM itself reads
(VLLM_API_KEY, VLLM_API_KEY_OLD), or unless it is one of the three probes this host reads
without a key:

  /health   docker healthcheck, compose watchdog, failover guard, reverse proxy
  /ping     the SageMaker name of the same probe
  /metrics  watchdog, wedge telemetry, cycle_check, capacity gate (counters only)

The path is compared whole: /health_generate is not /health.  OPTIONS requests pass (the
CORS preflight is answered by the server's CORS middleware).  /metrics therefore stays
readable without a key by whoever can reach the port: the public entrance must not
forward it.

Keys are kept as SHA-256 digests and compared with secrets.compare_digest, as vLLM
does.  No key in the environment = an open engine: the class raises at start instead.
Any unexpected error on a protected path ends in 401.

Refusals are appended to <VLLM_LOG_DIR>/key_guard_refusals.jsonl: ts, method, path,
status, client, x_forwarded_for, x_real_ip, user_agent, each field cut — never a key or
any part of one.  At KEY_GUARD_LOG_MAX_BYTES (32 MiB) the file is renamed .1 and a new one starts,
so a scanner cannot fill a disk with it.  A journal that cannot be written does not
stop the refusal.

Wire-up: mount middleware/ at /middleware, set PYTHONPATH=/middleware, then
  --middleware error_source_capture.ErrorSourceCapture key_guard.KeyGuard
vLLM adds the --middleware modules after its own key check, so they run outside it:
this one is the first to see a request and the last to let one through.
"""

import asyncio
import hashlib
import json
import os
import secrets
import time
from pathlib import Path

__all__ = ["KeyGuard", "OPEN_PATHS"]

OPEN_PATHS = frozenset({"/health", "/ping", "/metrics"})
_REFUSAL = json.dumps({"error": "Unauthorized"}).encode("utf-8")
_LOGGED_HEADERS = (("x-forwarded-for", 200), ("x-real-ip", 80), ("user-agent", 300))
_DEFAULT_LOG_MAX_BYTES = 32 * 1024 * 1024


def _paths(scope):
    """The path as the server routes on it (root_path removed) and as it came in."""
    root = scope.get("root_path") or ""
    path = scope.get("path") or "/"
    stripped = path[len(root):] if root and path.startswith(root) else path
    return stripped or "/", path


def _bearer(scope):
    """The token of the first Authorization header, for a `Bearer` scheme — else None."""
    for name, value in scope.get("headers") or []:
        if name.lower() == b"authorization":
            scheme, _, param = value.decode("latin-1").partition(" ")
            return param if scheme.lower() == "bearer" else None
    return None


def _append(path, line, max_bytes):
    try:
        size = path.stat().st_size if path.exists() else 0
        if max_bytes >= 0 and size >= max_bytes:
            os.replace(path, path.with_name(path.name + ".1"))
        elif not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as out:
            out.write(line + "\n")
    except Exception:
        pass  # the refusal was sent; the journal is not worth an error


class KeyGuard:
    def __init__(self, app):
        self.app = app
        digests = []
        for name in ("VLLM_API_KEY", "VLLM_API_KEY_OLD"):
            key = os.environ.get(name, "")
            if key:
                digests.append(hashlib.sha256(key.encode("utf-8")).digest())
        if not digests:
            raise RuntimeError(
                "key_guard: VLLM_API_KEY is empty — refusing to start an open engine"
            )
        self._digests = digests
        self._log_path = Path(os.environ.get("VLLM_LOG_DIR", "/logs")) / "key_guard_refusals.jsonl"
        try:
            self._max_bytes = int(os.environ.get("KEY_GUARD_LOG_MAX_BYTES", _DEFAULT_LOG_MAX_BYTES))
        except ValueError:
            self._max_bytes = _DEFAULT_LOG_MAX_BYTES

    def __call__(self, scope, receive, send):
        return self._handle(scope, receive, send)

    async def _handle(self, scope, receive, send):
        kind = scope.get("type")
        if kind not in ("http", "websocket") or scope.get("method") == "OPTIONS":
            return await self.app(scope, receive, send)
        try:
            route, raw = _paths(scope)
            token = _bearer(scope)
            allowed = route.rstrip("/") in OPEN_PATHS or raw.rstrip("/") in OPEN_PATHS
            if not allowed and token is not None:
                token_hash = hashlib.sha256(token.encode("utf-8")).digest()
                for digest in self._digests:
                    allowed |= secrets.compare_digest(token_hash, digest)
        except Exception:
            allowed = False  # a guard that cannot read a request refuses it
        if allowed:
            return await self.app(scope, receive, send)
        self._note_refusal(scope, kind)
        if kind == "websocket":
            try:
                await send({"type": "websocket.close", "code": 4401})
            except Exception:
                pass
            return
        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(_REFUSAL)).encode("latin-1")),
            ],
        })
        await send({"type": "http.response.body", "body": _REFUSAL})

    def _note_refusal(self, scope, kind):
        """Queue one line about a refused request.  Never raises, never holds the answer."""
        try:
            entry = {
                "ts": round(time.time(), 3),
                "status": 4401 if kind == "websocket" else 401,
                "method": scope.get("method") or kind,
                "path": (scope.get("path") or "")[:512],
                "client": "%s:%s" % tuple((scope.get("client") or ("", 0))[:2]),
            }
            for name, value in scope.get("headers") or []:
                name = name.decode("latin-1").lower()
                for logged, limit in _LOGGED_HEADERS:
                    if name == logged:
                        entry[name.replace("-", "_")] = value.decode("latin-1", "replace")[:limit]
            line = json.dumps(entry)
        except Exception:
            return
        try:
            asyncio.get_running_loop().run_in_executor(None, _append, self._log_path, line, self._max_bytes)
        except RuntimeError:  # no running loop here: write in this thread
            _append(self._log_path, line, self._max_bytes)
