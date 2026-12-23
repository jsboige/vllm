#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""swift_capacity_gate.py — real-time capacity verdict for the Swift engine (:5002).

Read-only probe over /metrics. Classifies the engine as green / yellow / red so
opportunistic consumers (light sk-agent agents, sweeps, pre-audits) can decide
whether to START a new conversation turn. Designed as the future pre-dispatch
gate inside sk-agent (proposal posted to roo-extensions 2026-11-13).

Contract:
  exit 0 = green   (safe to start a new light turn)
  exit 1 = yellow  (start only if the work is deferrable-cheap; prefer waiting)
  exit 2 = red     (do not start anything; let pilot traffic have the engine)
  exit 3 = unknown (metrics unreachable — instrument failure, NOT a verdict;
                    consumers should treat it as "don't run" and report)

  exit 0 also carries `not-applicable`: this seat DECLARES it runs no local engine
  (`SWIFT_GATE_ENGINE=none`). Refusing there protects nothing, and a gate that
  refuses on a seat it cannot serve is a gate operators switch off — which takes
  the protection away from the seats that DO have an engine. Read `verdict` when
  the reason matters; both mean "start".

  The rule the two cases encode: **the absence of an answer never changes the
  verdict — only an explicit declaration does.** A seat that declared an engine
  and cannot read it stays `unknown`/3, fail-closed: there the silence IS the
  evidence.

Output: single-line JSON on stdout, e.g.
  {"verdict":"green","running":2,"waiting":0,"preemptions":0,"preempt_delta":0,
   "kv_gpu_perc":0.31,"age_s":12}

Classifier (thresholds from measured prod behaviour, 2026-11):
  RED   if running >= 12 (KV knee for long-context sessions — preemptions climb,
                          hit drops to ~74%, decode/streams falls to ~34 t/s)
        OR preempt_delta > 0 within the last window (saturation in progress)
        OR waiting > WAITING_OK on two consecutive probes (queue is sustained)
  YELLOW if waiting > WAITING_OK (transient) OR running >= 8   (WAITING_OK = 0 by default)
  GREEN  otherwise
  "waiting" = requests waiting for CAPACITY (vllm:num_requests_waiting_by_reason,
  reason="capacity") when the engine exposes the split, else the total. A request the
  scheduler DEFERRED (a KV-tier lookup in progress) says nothing about capacity; it is
  reported apart as "deferred".
  kv_gpu_perc is reported for information only: with the RAM/fs tiers active a
  high GPU-KV gauge means spilling, not failure — it does not classify.
  + HOST COMMIT (24/11): when the probed engine runs on THIS host, a commit charge at or
    above SWIFT_GATE_HOST_COMMIT_MAX_PCT (default 90; 0 disables) caps any verdict above to
    red with reason "host-commit". It is the operator ceiling for nb_coder on this host
    (user, 19/11: operate around 90 %, failures were seen above 95 %). The reading is the
    Task Manager "Committed" figure; it is not taken for a remote engine (another host's
    charge says nothing about the engine's), and off Windows it is not taken at all.
  + HOST MEMORY (22/12): on the same condition, the seat's own memory verdict caps the
    verdict: ROUGE -> red, ORANGE -> yellow, reason "host-memory". It is written every five
    minutes by the Maintenance lane (memory-headroom-gate.json). A verdict that is stale or
    unreadable also gives yellow: it is never read as room. A seat without that instrument
    (no state directory) is not concerned. SWIFT_GATE_ORANGE_STARTS=1 lifts the ORANGE cap
    for a caller that limits its own light work at that level (the nb_coder scheduler,
    --orange-max-active); ROUGE and an unreadable verdict still cap.
    "host_available_gb" (23/12) is the memory available at the time of the probe. It does not
    classify: the nb_coder scheduler reads it to choose its ORANGE step (--orange-roomy-active).
  + DISK (22/12): free space of the volume that carries the working copies: under 10 % ->
    red, under 15 % -> yellow, reason "disk".
  When several caps apply, "reason" names them all, joined by "+".

State: %LOCALAPPDATA%/vllm-capacity-gate/state.json (last probe, 10-min window).
Overrides: SWIFT_GATE_URL, SWIFT_GATE_RED_RUNNING, SWIFT_GATE_YELLOW_RUNNING,
           SWIFT_GATE_WAITING_OK (requests allowed to wait, default 0),
           SWIFT_GATE_STATE, SWIFT_GATE_WINDOW_S, SWIFT_GATE_TIMEOUTS,
           SWIFT_GATE_HOST_COMMIT_MAX_PCT, SWIFT_GATE_MEMORY_VERDICT (path; empty = off),
           SWIFT_GATE_ORANGE_STARTS (1 = ORANGE does not cap),
           SWIFT_GATE_DISK (volume; empty = off), SWIFT_GATE_DISK_RED_PCT,
           SWIFT_GATE_DISK_YELLOW_PCT,
           SWIFT_GATE_ENGINE (default `swift`; `none` = this seat has no local engine).

Self-test: python swift_capacity_gate.py --selftest   (offline, no engine call)
"""

import datetime
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

# 25/11 11:50:33Z, measured on ai-01: the IPv6 leg of the published port HANGS while IPv4 serves.
#   http://127.0.0.1:5002/health -> 200 in 5 ms
#   http://[::1]:5002/health     -> no answer (timeout)
#   http://localhost:5002/health -> no answer (the name is tried on ::1 first)
# With `localhost` the gate burned its whole timeout ladder and answered gate-unknown (exit 3)
# at 11:48:40Z while the engine was healthy: instrument artefact, not a capacity verdict.
# 22/12: the seat entry of sk-agent still declares `localhost` in SWIFT_GATE_URL, and its gate
# kills the probe at 15 s, less than the ladder below: one frozen ::1 leg is an `unknown`, and
# every refusal costs the grain 60 s. The declared name is honoured, on its IPv4 leg.
def ipv4_loopback(url):
    """`localhost` replaced by 127.0.0.1 in the authority part; any other host is untouched."""
    parts = urllib.parse.urlsplit(url or "")
    if (parts.hostname or "").lower() != "localhost":
        return url
    try:
        port = ":%d" % parts.port if parts.port else ""
    except ValueError:  # malformed port: the probe reports the URL as it was given
        return url
    return urllib.parse.urlunsplit(parts._replace(netloc="127.0.0.1" + port))


DEFAULT_URL = ipv4_loopback(os.environ.get("SWIFT_GATE_URL", "http://127.0.0.1:5002/metrics"))
RED_RUNNING = float(os.environ.get("SWIFT_GATE_RED_RUNNING", "12"))
YELLOW_RUNNING = float(os.environ.get("SWIFT_GATE_YELLOW_RUNNING", "8"))
# Requests allowed to wait before the queue counts. 0 (default) = any waiting request, the rule
# calibrated on Swift/Qwen4. On Muse (dense, 2 048 tokens per step) ONE request waits whenever a big
# uncached prompt is being read, with a nearly empty KV pool: measured 2026-12-22 00:00Z-03:30Z,
# waiting >= 1 on 25 % of the samples and >= 2 on 13 %, KV <= 33 %, 0 preemption. Each refusal costs
# a grain 60 s (up to 719 s lost against 1 682 s served on one grain). That seat exports 1.
WAITING_OK = float(os.environ.get("SWIFT_GATE_WAITING_OK", "0"))
WINDOW_S = float(os.environ.get("SWIFT_GATE_WINDOW_S", "600"))
# 24/11 (user ceiling, 19/11): nb_coder may run "around 90 %" of host commit; failures were seen
# above 95 %. The gate read engine capacity only, so that rule lived in the operator's memory.
# Measured 23:36Z on the same instant: the gate answered green (running 2, exit 0) while the
# host stood at 95.96 % commit, free to launch.
HOST_COMMIT_MAX_PCT = float(os.environ.get("SWIFT_GATE_HOST_COMMIT_MAX_PCT", "90"))
# 22/12: available RAM fell to 5 % of 191.8 GB with the commit charge at 70 %, so the ceiling
# above let new grains start on a saturated host; D: lost up to 0.6 % an hour to working copies.
MEMORY_VERDICT = os.environ.get("SWIFT_GATE_MEMORY_VERDICT", (
    r"C:\ProgramData\maint-scripts\state\memory-headroom-gate.json"
    if sys.platform == "win32" else ""))
MEMORY_ORANGE_PCT = 13.0  # same value as check_memory_headroom.ps1 (-OrangePct)
MEMORY_RED_PCT = 8.0      # same value as record_commit_pressure.ps1 (-HeadroomRedPct)
ORANGE_STARTS = os.environ.get("SWIFT_GATE_ORANGE_STARTS", "").strip() == "1"
DISK_VOLUME = os.environ.get("SWIFT_GATE_DISK", "D:/" if sys.platform == "win32" else "")
DISK_RED_PCT = float(os.environ.get("SWIFT_GATE_DISK_RED_PCT", "10"))
DISK_YELLOW_PCT = float(os.environ.get("SWIFT_GATE_DISK_YELLOW_PCT", "15"))
DEFAULT_STATE = os.path.join(
    os.environ.get("LOCALAPPDATA", os.environ.get("TEMP", "/tmp")),
    "vllm-capacity-gate", "state.json")

NO_ENGINE_VALUES = {"none", "off", "absent"}


def declared_engine():
    """What this seat says about its local engine.

    Read at call time, not at import: a caller that sets the variable after
    importing this module must still get what it set.
    """
    return os.environ.get("SWIFT_GATE_ENGINE", "swift").strip().lower()


def _metric(text, name):
    """Return the float value of a vLLM gauge/counter, or None if absent."""
    m = re.search(r"^%s\{[^}]*\}\s+([0-9.eE+-]+)" % re.escape(name), text, re.M)
    return float(m.group(1)) if m else None


def capacity_waiting(text):
    """(requests waiting for capacity, requests deferred or None).

    22/12, measured on ai-01: with the KV tiers on, `num_requests_waiting` goes to 1 while the
    engine looks a prompt up in the tier (14:02:25Z: running 2, KV 5 %, capacity 0, deferred 1).
    Read as a queue, it held the conveyor yellow then red on a nearly empty engine (13:54:30Z to
    13:56:47Z, 14:00:55Z, 14:01:27Z). An engine without the split keeps the total: a silence
    never turns a queue into spare capacity.
    """
    by_reason = {}
    for reason in ("capacity", "deferred"):
        m = re.search(r'^vllm:num_requests_waiting_by_reason\{[^}]*reason="%s"[^}]*\}\s+([0-9.eE+-]+)'
                      % reason, text, re.M)
        by_reason[reason] = float(m.group(1)) if m else None
    if by_reason["capacity"] is None:
        return _metric(text, "vllm:num_requests_waiting"), by_reason["deferred"]
    return by_reason["capacity"], by_reason["deferred"]


def read_metrics(url, timeout=5.0):
    req = urllib.request.Request(url, headers={"User-Agent": "swift-capacity-gate/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


# 23/11 (measured): under hub long-context load /metrics takes more than 5 s to answer. On the
# 200 scheduler probes of 12:29Z -> 18:41Z the gate returned 183 unknown and 0 green, while the
# engine was green whenever it DID answer (running=3 at 17:47Z). A timed-out probe measures
# nothing: try the ladder before declaring the instrument blind. 5 + 20 s fits the scheduler's
# own 30 s gate timeout; a refused connection fails instantly on every rung.
TIMEOUTS_S = tuple(float(x) for x in os.environ.get("SWIFT_GATE_TIMEOUTS", "5,20").split(",")
                   if x.strip())


def read_metrics_retry(url, read=None):
    """read_metrics on the timeout ladder. Returns (text, rungs used); re-raises the last error."""
    read = read or read_metrics
    error = None
    for rung, timeout in enumerate(TIMEOUTS_S or (5.0,), 1):
        try:
            return read(url, timeout=timeout), rung
        except Exception as e:  # timeout, reset, refused: next rung, else the caller's unknown
            error = e
    raise error


def load_state(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_state(path, snapshot):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f)
    except Exception:
        pass  # state is an optimisation, not a requirement


def classify(running, waiting, preempt_delta, waiting_prev, age_s, waiting_ok=None):
    """Pure classifier — unit-testable, no IO. Returns 'green'|'yellow'|'red'."""
    ok = WAITING_OK if waiting_ok is None else waiting_ok
    if running >= RED_RUNNING:
        return "red"
    if preempt_delta is not None and preempt_delta > 0:
        return "red"
    if waiting > ok and waiting_prev is not None and age_s <= WINDOW_S and waiting_prev > ok:
        return "red"  # queue sustained across two probes
    if waiting > ok or running >= YELLOW_RUNNING:
        return "yellow"
    return "green"


def engine_is_local(url):
    """True when the probed engine runs on this host: only then is this host's commit charge
    the engine host's. A remote engine leaves this host's charge out of the verdict."""
    host = (urllib.parse.urlsplit(url or "").hostname or "").lower()
    return host in ("", "localhost", "127.0.0.1", "::1")


def _performance_info():
    """The host's PERFORMANCE_INFORMATION (figures in pages), or None off Windows and on failure.

    GetPerformanceInfo reads the system-wide figures. GlobalMemoryStatusEx agrees on this host
    (368.1 / 383.5 GB = 96.0 % by both at 23:35Z) but reports page-file figures capped at the
    CALLER's job limit when it runs inside one — not a host reading.
    """
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        class _PerformanceInformation(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_uint32)] + [(n, ctypes.c_size_t) for n in (
                "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal", "PhysicalAvailable",
                "SystemCache", "KernelTotal", "KernelPaged", "KernelNonpaged", "PageSize")] + [
                ("HandleCount", ctypes.c_uint32), ("ProcessCount", ctypes.c_uint32),
                ("ThreadCount", ctypes.c_uint32)]

        pi = _PerformanceInformation()
        pi.cb = ctypes.sizeof(_PerformanceInformation)
        if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(pi), pi.cb) or not pi.CommitLimit:
            return None
        return pi
    except Exception:
        return None


def host_commit_perc():
    """Host commit charge in percent (Task Manager's "Committed"), or None when not measurable."""
    pi = _performance_info()
    return 100.0 * pi.CommitTotal / pi.CommitLimit if pi else None


def host_available_gb():
    """Physical memory available on this host now, in the unit of the seat's verdict (2**30
    bytes), or None when not measurable. The verdict file is up to five minutes old."""
    pi = _performance_info()
    return pi.PhysicalAvailable * pi.PageSize / 2.0 ** 30 if pi else None


def with_host_commit(verdict, commit, max_pct=None):
    """Cap a verdict to red when a measured commit charge reached the ceiling.

    Returns (verdict, reason). The reason is "host-commit" when the cap applied, else None.
    The ceiling defaults to HOST_COMMIT_MAX_PCT, read at call time like the other overrides;
    a ceiling of 0 disables the cap; an unmeasurable charge never caps.
    """
    max_pct = HOST_COMMIT_MAX_PCT if max_pct is None else max_pct
    if max_pct > 0 and commit is not None and commit >= max_pct:
        return "red", "host-commit"
    return verdict, None


def host_memory_level(path=None, now=None):
    """The seat's memory verdict: VERT, ORANGE, ROUGE, "unmeasured", or None (no instrument).

    None only when the directory of the verdict does not exist: this seat never had the
    instrument. A missing, unreadable, unknown or stale verdict where the instrument lives is
    "unmeasured" -- a late writer is itself a sign of saturation (22/12: up to 33 min late).
    The level needs three low readings to change, so VERT with a last reading already under
    the ORANGE floor is ORANGE, as in check_memory_headroom.ps1, and one under the ROUGE floor
    is ROUGE whatever the level says (22/12, 14:50Z: ORANGE with 5 % available).
    """
    path = MEMORY_VERDICT if path is None else path
    if not path or not os.path.isdir(os.path.dirname(path)):
        return None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    try:
        with open(path, encoding="utf-8-sig") as f:
            g = json.load(f)
        updated = datetime.datetime.fromisoformat(g["updatedUtc"].replace("Z", "+00:00"))
        if (now - updated).total_seconds() > 60 * float(g.get("staleAfterMinutes") or 15):
            return "unmeasured"
        level = g["level"]
        if level not in ("VERT", "ORANGE", "ROUGE"):
            return "unmeasured"
        available = float(g["availablePct"])
        if available < MEMORY_RED_PCT:
            return "ROUGE"
        return "ORANGE" if level == "VERT" and available < MEMORY_ORANGE_PCT else level
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "unmeasured"


def disk_free_perc(volume=None):
    """Free space of the working copies' volume in percent, or None when there is no volume."""
    volume = DISK_VOLUME if volume is None else volume
    if not volume:
        return None
    try:
        usage = shutil.disk_usage(volume)
    except OSError:
        return None
    return 100.0 * usage.free / usage.total if usage.total else None


def with_host_room(verdict, memory, disk_free, orange_starts=None):
    """Cap a verdict with the host's memory verdict and the free space of the volume.

    Returns (verdict, reasons). A cap only ever hardens the verdict, and its reason is named
    whenever it applies, even on a verdict that was already as hard. orange_starts (default
    ORANGE_STARTS) leaves ORANGE uncapped: the caller limits its own work at that level.
    """
    orange_starts = ORANGE_STARTS if orange_starts is None else orange_starts
    order = ("green", "yellow", "red")
    caps = []
    if memory not in (None, "VERT") and not (orange_starts and memory == "ORANGE"):
        caps.append(("red" if memory == "ROUGE" else "yellow", "host-memory"))
    if disk_free is not None and disk_free < max(DISK_RED_PCT, DISK_YELLOW_PCT):
        caps.append(("red" if disk_free < DISK_RED_PCT else "yellow", "disk"))
    for cap, _ in caps:
        verdict = max(verdict, cap, key=order.index)
    return verdict, [reason for _, reason in caps]


def probe(url=DEFAULT_URL, state_path=None):
    state_path = state_path or os.environ.get("SWIFT_GATE_STATE", DEFAULT_STATE)
    engine = declared_engine()
    if engine in NO_ENGINE_VALUES:
        # A declaration, not a measurement: the network is never touched, so this
        # branch cannot be reached by an engine that merely failed to answer.
        return {"verdict": "not-applicable", "engine": engine,
                "reason": "SWIFT_GATE_ENGINE=%s — seat declares no local engine" % engine,
                "running": None, "waiting": None, "preemptions": None,
                "preempt_delta": None, "kv_gpu_perc": None, "age_s": None}, 0
    text, tries = read_metrics_retry(url)
    running = _metric(text, "vllm:num_requests_running")
    waiting, deferred = capacity_waiting(text)
    preempt = _metric(text, "vllm:num_preemptions_total")
    # v0.32 exposes vllm:kv_cache_usage_perc (older name gpu_cache_usage_perc kept as fallback)
    kv = _metric(text, "vllm:kv_cache_usage_perc")
    if kv is None:
        kv = _metric(text, "vllm:gpu_cache_usage_perc")
    if running is None or waiting is None or preempt is None:
        return {"verdict": "unknown",
                "error": "required gauges missing from /metrics"}, 3

    now = time.time()
    prev = load_state(state_path)
    preempt_delta = None
    waiting_prev = None
    age_s = None
    if prev and now - prev.get("ts", 0) <= WINDOW_S:
        preempt_delta = preempt - prev.get("preemptions", preempt)
        waiting_prev = prev.get("waiting")
        age_s = now - prev.get("ts", 0)

    verdict = classify(running, waiting, preempt_delta, waiting_prev, age_s or 0)
    local = engine_is_local(url)
    commit = host_commit_perc() if local else None
    if local and commit is None and sys.platform == "win32":
        # The engine is on this host and its charge cannot be read: an instrument failure, not a
        # verdict (same contract as an unreachable /metrics).
        return {"verdict": "unknown", "host_commit_perc": None,
                "error": "host commit charge unreadable (GetPerformanceInfo)"}, 3
    verdict, reason = with_host_commit(verdict, commit)
    memory = host_memory_level() if local else None
    available = host_available_gb() if local else None
    disk_free = disk_free_perc() if local else None
    verdict, room = with_host_room(verdict, memory, disk_free)
    reason = "+".join(([reason] if reason else []) + room)
    out = {"verdict": verdict, "running": running, "waiting": waiting, "deferred": deferred,
           "preemptions": preempt,
           "preempt_delta": preempt_delta, "kv_gpu_perc": kv, "tries": tries,
           "host_commit_perc": round(commit, 2) if commit is not None else None,
           "host_memory": memory,
           "host_available_gb": round(available, 1) if available is not None else None,
           "disk_free_perc": round(disk_free, 1) if disk_free is not None else None,
           "age_s": round(age_s, 1) if age_s else None}
    if reason:
        out["reason"] = reason
    save_state(state_path, {"ts": now, "preemptions": preempt, "waiting": waiting})
    return out, {"green": 0, "yellow": 1, "red": 2}[verdict]


def selftest():
    cases = [
        # (running, waiting, preempt_delta, waiting_prev, age, expected)
        (2, 0, 0, 0, 60, "green"),      # calm trough
        (7, 0, 0, 0, 60, "green"),      # busy but under yellow line
        (9, 0, 0, 0, 60, "yellow"),     # running band 8-11
        (12, 0, 0, 0, 60, "red"),       # KV knee
        (3, 0, 5, 0, 60, "red"),        # preemptions climbing
        (3, 2, 0, 1, 60, "red"),        # sustained queue (two probes)
        (3, 2, 0, 0, 60, "yellow"),     # first queue observation
        (3, 1, 0, 2, 3600, "yellow"),   # stale prev (> window): queue not sustained
        (2, 0, 0, 0, None, "green"),    # no state at all
    ]
    ok = True
    for i, (r, w, pd, wp, age, exp) in enumerate(cases):
        got = classify(r, w, pd, wp, age if age is not None else 0, waiting_ok=0)
        # case 9: emulate "no state" by preempt_delta None
        if i == 8:
            got = classify(r, w, None, None, 0, waiting_ok=0)
        status = "ok" if got == exp else "FAIL"
        ok = ok and got == exp
        print("case %d: running=%d waiting=%d preempt_delta=%s prev_wait=%s -> %s (%s)"
              % (i + 1, r, w, pd, wp, got, status))

    # One request allowed to wait: a single waiter is not a queue, two are; preemption and the
    # running ceilings do not move.
    for r, w, pd, wp, exp in [(3, 1, 0, 1, "green"), (3, 2, 0, 1, "yellow"), (3, 2, 0, 2, "red"),
                              (3, 1, 5, 1, "red"), (RED_RUNNING, 1, 0, 1, "red"),
                              (YELLOW_RUNNING, 1, 0, 1, "yellow")]:
        got = classify(r, w, pd, wp, 60, waiting_ok=1)
        ok = ok and got == exp
        print("waiting_ok=1: running=%d waiting=%d prev_wait=%d preempt_delta=%d -> %s (%s)"
              % (r, w, wp, pd, got, "ok" if got == exp else "FAIL"))
    # 22/12: only a request waiting for capacity is a queue. The second text is the reading of
    # 14:02:25Z; the last one is an engine that does not expose the split.
    total = 'vllm:num_requests_waiting{engine="0"} %s\n'
    split = 'vllm:num_requests_waiting_by_reason{engine="0",reason="%s"} %s\n'
    for name, text, exp in (
            ("capacity queue", total % 3 + split % ("capacity", 2) + split % ("deferred", 1), (2.0, 1.0)),
            ("deferred only", total % 1 + split % ("capacity", 0) + split % ("deferred", 1), (0.0, 1.0)),
            ("no split exposed", total % 4, (4.0, None))):
        got = capacity_waiting(text)
        ok = ok and got == exp
        print("waiting, %s -> %s (%s)" % (name, got, "ok" if got == exp else "FAIL"))

    # The declaration short-circuits BEFORE the network. An unroutable URL is the
    # proof: with the declaration it must never be contacted.
    os.environ["SWIFT_GATE_ENGINE"] = "none"
    try:
        out, code = probe(url="http://127.0.0.1:9/metrics")
        case10 = out["verdict"] == "not-applicable" and code == 0 and out["running"] is None
    except Exception as e:  # touching the network here is the failure being tested
        case10, out, code = False, {"verdict": "raised: %s" % e}, -1
    finally:
        os.environ.pop("SWIFT_GATE_ENGINE", None)
    ok = ok and case10
    print("case 10: SWIFT_GATE_ENGINE=none, unroutable url -> %s exit=%s (%s)"
          % (out["verdict"], code, "ok" if case10 else "FAIL"))

    # Control, and the half that must NOT move: without the declaration, the same
    # unreachable URL is an instrument failure. The verdict separates the two cases
    # on the DECLARATION alone, never on the absence of an answer.
    os.environ["SWIFT_GATE_ENGINE"] = "swift"
    try:
        probe(url="http://127.0.0.1:9/metrics")
        case11 = False  # it answered, or it swallowed the failure: both are wrong
    except Exception:
        case11 = True
    finally:
        os.environ.pop("SWIFT_GATE_ENGINE", None)
    ok = ok and case11
    print("case 11: SWIFT_GATE_ENGINE=swift, unroutable url -> raises (%s)"
          % ("ok" if case11 else "FAIL"))

    # 23/11: the ladder. A reader that times out once must be retried on the next rung, a
    # reader that never answers must surface as an error (the caller's unknown), never as text.
    timeouts = []

    def flaky(url, timeout=5.0):
        timeouts.append(timeout)
        if len(timeouts) < 2:
            raise TimeoutError("timed out")
        return "metrics"
    text, rung = read_metrics_retry("x", read=flaky)
    ladder_retry = (text, rung, tuple(timeouts)) == ("metrics", 2, TIMEOUTS_S[:2])

    def dead(url, timeout=5.0):
        raise TimeoutError("timed out")
    try:
        read_metrics_retry("x", read=dead)
        ladder_dead = False
    except TimeoutError:
        ladder_dead = True
    for name, good in (("ladder: first rung times out -> second rung answers", ladder_retry),
                       ("ladder: no rung answers -> error, not a verdict", ladder_dead)):
        print("%s (%s)" % (name, "ok" if good else "FAIL"))
        ok = ok and good
    # 24/11: the host commit ceiling caps any verdict once reached; just under it, an
    # unmeasurable charge or a ceiling of 0 leaves the verdict alone.
    host_cases = [
        # (verdict, commit %, ceiling %, expected verdict)
        ("green", 95.98, 90.0, "red"),    # measured charge (23:35Z) over the ceiling
        ("yellow", 95.98, 90.0, "red"),
        ("red", 95.98, 90.0, "red"),
        ("green", 89.99, 90.0, "green"),  # just under
        ("green", 90.0, 90.0, "red"),     # at the ceiling
        ("green", None, 90.0, "green"),   # unmeasurable never caps
        ("green", 95.98, 0.0, "green"),   # ceiling disabled
    ]
    for verdict, commit, ceiling, exp in host_cases:
        got, reason = with_host_commit(verdict, commit, ceiling)
        # The reason names the ceiling whenever it is reached, even when the verdict was red already.
        reached = commit is not None and ceiling > 0 and commit >= ceiling
        good = got == exp and (reason == "host-commit") == reached
        ok = ok and good
        print("host commit %s over %s, ceiling %s -> %s reason=%s (%s)"
              % (commit, verdict, ceiling, got, reason, "ok" if good else "FAIL"))
    # 22/12: the seat's memory verdict and the free space of the volume.
    room_cases = [
        # (verdict, memory level, disk free %, expected verdict, expected reasons)
        ("green", "VERT", 40.0, "green", []),
        ("green", "ORANGE", 40.0, "yellow", ["host-memory"]),
        ("green", "ROUGE", 40.0, "red", ["host-memory"]),
        ("green", "unmeasured", 40.0, "yellow", ["host-memory"]),  # never read as room
        ("green", None, None, "green", []),                        # no instrument, no volume
        ("green", "VERT", 14.9, "yellow", ["disk"]),
        ("green", "VERT", 15.0, "green", []),
        ("green", "VERT", 9.9, "red", ["disk"]),
        ("green", "ORANGE", 9.9, "red", ["host-memory", "disk"]),
        ("red", "ORANGE", 40.0, "red", ["host-memory"]),           # a cap never softens
    ]
    for verdict, memory, free, exp, exp_reasons in room_cases:
        got, reasons = with_host_room(verdict, memory, free, orange_starts=False)
        good = (got, reasons) == (exp, exp_reasons)
        ok = ok and good
        print("host room %s / %s %% free over %s -> %s %s (%s)"
              % (memory, free, verdict, got, reasons, "ok" if good else "FAIL"))
    locality = (engine_is_local("http://localhost:5002/metrics")
                and engine_is_local("http://127.0.0.1:5002/metrics")
                and engine_is_local(DEFAULT_URL)
                and not engine_is_local("http://192.168.0.50:5002/metrics")
                and not engine_is_local("https://models.example.io/v1/metrics"))
    loopback = (ipv4_loopback("http://localhost:5002/metrics") == "http://127.0.0.1:5002/metrics"
                and ipv4_loopback("https://localhost.example.io/m") == "https://localhost.example.io/m"
                and ipv4_loopback("http://localhost:abc/") == "http://localhost:abc/"
                and ipv4_loopback("http://192.168.0.50:5002/metrics")
                == "http://192.168.0.50:5002/metrics")
    print("url: localhost probed on its IPv4 leg, other hosts untouched (%s)"
          % ("ok" if loopback else "FAIL"))
    ok = ok and loopback
    print("host commit: read only for an engine on this host (%s)" % ("ok" if locality else "FAIL"))
    ok = ok and locality
    if sys.platform == "win32":
        live = host_commit_perc()
        live_ok = live is not None and 0.0 <= live <= 100.0
        print("host commit: live read on this host = %s (%s)"
              % ("%.2f %%" % live if live is not None else "None", "ok" if live_ok else "FAIL"))
        ok = ok and live_ok
        live = host_available_gb()
        live_ok = live is not None and live > 0.0
        print("host available memory: live read on this host = %s (%s)"
              % ("%.1f GB" % live if live is not None else "None", "ok" if live_ok else "FAIL"))
        ok = ok and live_ok
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    try:
        out, code = probe()
    except Exception as e:
        print(json.dumps({"verdict": "unknown", "error": str(e)[:200]}))
        return 3
    print(json.dumps(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
