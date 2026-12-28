#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mini_appoint_scheduler.py -- capacity-aware scheduler of mini APPOINT jobs, complementary to nb_coder_scheduler.py.

nb_coder_scheduler.py (myia_vllm/scripts/adoption/nb_coder/) spends the big engine on notebook grains. This organ sits beside
it and never touches the big engine : it queues the side jobs that make a big model spend fewer tokens -- today one kind,
re-rank the results of a code search before the agent reads (mini_appoint_rerank.py) -- runs them on the seat's mini tier, and
only the kinds a pre-registered bench promoted (myia_vllm/configs/mini_appoint_allowance.json).

Same admission contract as nb_coder_scheduler.py :
  * a JSONL queue, one job per line, a closed set of fields (an unknown key is refused loud) ;
  * at most N jobs in flight, counted against the mini's own slots ;
  * launch only while the gate is green (the mini answers /health, the host memory is measured and above its floor) ;
    red/unknown hold NEW launches and NEVER touch a job in flight ;
  * a job that fails is re-offered after a backoff, at most --max-attempts times ; never two launches of one job at once ;
  * a STOP file freezes new launches without touching the jobs already running ;
  * everything persisted : state.json (queue status) and scheduler.jsonl (one JSON event per decision).

Three differences, declared :
  * a job whose kind is not PROMOTE in the allowance table is `refused` with the reason and costs no mini call : the caller
    keeps the plain search order ;
  * after a crash, a job found `running` is requeued : an appoint job is read-only on every server, so a replay is harmless ;
  * a job is one call of a few seconds : it runs in a thread of this process, not as a detached child.

Input, one job per line (id, kind and need are required ; the rest defaults to the capability's values) :
    {"id":"c200-a1","kind":"rerank_listwise","lane":"myia-po-2026:vllm","need":"Where are KV cache blocks handed to a request?"}
    {"id":"c200-a2","kind":"rerank_listwise","lane":"myia-po-2026:vllm","need":"...","root":"D:/Dev/vllm","collection":"ws-...","top":5}

Output : <workdir>/results/<safe_name(id)>.json -- the answer of the capability with id, kind and status (done | refused |
failed) ; a lower-case id names its file as is, an id with an upper-case letter is written lower-case plus a sha256 suffix
(NTFS is case-insensitive : "A" and "a" must stay two files).

Run (the default key paths are the seat's ; keys are read in process and never printed) :
    python -I mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint --enqueue '{"id":"a1","kind":"rerank_listwise","need":"..."}'
    python -I mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint            # drains the queue
    python -I mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint --watch    # keeps reading the queue
    python -I mini_appoint_scheduler.py --queue appoint.jsonl --workdir .tmp/appoint --dry-run   # one tick, events only
Offline tests : test_mini_appoint_scheduler.py (fake capability and fake gate ; no server, no key).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAPABILITY = HERE / "mini_appoint_rerank.py"
ALLOWANCE = HERE.parent.parent / "configs" / "mini_appoint_allowance.json"

# Item fields are a closed set : a queue line is lane-authored input, and an unknown key almost always means a typo
# ("ned") silently falling back to a default. Refuse loud instead.
ITEM_FIELDS = {"id": str, "kind": str, "lane": str, "need": str, "root": str, "collection": str, "top": int}
REQUIRED = ("id", "kind", "need")
# The id names the result file : a bounded flat alphabet, so that two distinct ids can never land on the same file.
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,120}$")
OPEN = ("pending", "running", "deferred")
NOPROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class QueueError(ValueError):
    """The queue file cannot be read as a list of jobs."""


def utcnow() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def item_sha(item: dict) -> str:
    return hashlib.sha256(json.dumps(item, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def validate_item(item, where: str) -> None:
    if not isinstance(item, dict):
        raise QueueError("%s: not an object" % where)
    unknown = sorted(set(item) - set(ITEM_FIELDS))
    if unknown:
        raise QueueError("%s: unknown field(s) %s" % (where, ", ".join(unknown)))
    missing = [f for f in REQUIRED if not item.get(f)]
    if missing:
        raise QueueError("%s: missing field(s) %s" % (where, ", ".join(missing)))
    for field, ty in ITEM_FIELDS.items():
        if field in item and (isinstance(item[field], bool) or not isinstance(item[field], ty)):
            raise QueueError("%s: field %s must be %s" % (where, field, ty.__name__))
    if not ID_RE.match(item["id"]):
        raise QueueError("%s: id %r outside [A-Za-z0-9._-]{1,120}" % (where, item["id"][:40]))


def load_queue(path: Path) -> tuple[list[dict], str]:
    """The jobs of the queue file, in file order, and the digest of the file. Raises QueueError."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise QueueError("cannot read %s: %s" % (path, exc)) from None
    items, seen = [], set()
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            item = json.loads(line)
        except ValueError as exc:
            raise QueueError("line %d: not JSON (%s)" % (lineno, exc)) from None
        validate_item(item, "line %d" % lineno)
        if item["id"] in seen:
            raise QueueError("line %d: duplicate id %r" % (lineno, item["id"]))
        seen.add(item["id"])
        items.append(item)
    return items, hashlib.sha256(text.encode("utf-8")).hexdigest()


class Allowance:
    """The measured allowance table : which kinds the mini may be asked to run, and inside what limits."""

    def __init__(self, path: Path):
        self.table = json.loads(Path(path).read_text(encoding="utf-8"))
        self.kinds = self.table["kinds"]

    def verdict_of(self, kind: str) -> tuple[str, str]:
        """(verdict, reason) ; a kind absent from the table is UNMEASURED."""
        entry = self.kinds.get(kind)
        if entry is None:
            return "UNMEASURED", "no pre-registered bench for kind %r : no call without a pre-registration" % kind
        return entry["verdict"], entry.get("why_not", "")

    def limits_of(self, kind: str) -> dict:
        return dict(self.kinds.get(kind, {}).get("limits") or {})

    def in_flight_ceiling(self) -> int:
        """Smallest `in_flight` limit among the promoted kinds : the mini's own slots bound them all."""
        limits = [int(e["limits"]["in_flight"]) for e in self.kinds.values() if e["verdict"] == "PROMOTE"]
        return min(limits) if limits else 1


def atomic_write_json(path: Path, payload) -> None:
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def safe_name(jid: str) -> str:
    """A job id names its result file, and two distinct ids never share one. NTFS is case-insensitive : an id with an
    upper-case letter is written lower-case plus a sha256 suffix, so that "A" and "a" stay two files. An id outside the
    bounded format is refused at the queue (validate_item) ; should one still come here from an older state, it gets the
    same sha256 suffix."""
    jid = jid or ""
    if ID_RE.match(jid):
        if jid == jid.lower():
            return jid
        return "%s-%s" % (jid.lower(), hashlib.sha256(jid.encode("utf-8")).hexdigest()[:12])
    flat = "".join(c if (c.isascii() and (c.isalnum() or c in "._-")) else "_" for c in jid)[:100].strip(".") or "job"
    return "%s-%s" % (flat, hashlib.sha256(jid.encode("utf-8")).hexdigest()[:12])


def capability_drift(allowance: "Allowance", cap) -> list:
    """The limits the allowance announces for its promoted kinds must be the ones the capability plays. Returns the
    mismatches : [] when the table and the code agree."""
    out = []
    for kind, entry in allowance.kinds.items():
        if entry.get("verdict") != "PROMOTE":
            continue
        lim = allowance.limits_of(kind)
        for key, attr in (("max_candidates", "DEEP_FILES"), ("top", "PICK_N"), ("max_tokens", "PICK_MAX_TOKENS")):
            if key in lim and hasattr(cap, attr) and int(lim[key]) != int(getattr(cap, attr)):
                out.append("%s.%s=%s but %s=%s" % (kind, key, lim[key], attr, getattr(cap, attr)))
    return out


# ---------------------------------------------------------------- the real gate and the real job (read only on every server)
def mem_avail_gib():
    """Available physical memory of the host in GiB, or None where it cannot be read (Windows: GlobalMemoryStatusEx ;
    POSIX: MemAvailable of /proc/meminfo)."""
    if os.name == "nt":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return None
            return round(m.ullAvailPhys / 2 ** 30, 2)
        except Exception:  # noqa: BLE001 - the measure failed : the gate closes, it is not guessed
            return None
    try:
        with open("/proc/meminfo", encoding="ascii", errors="replace") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return round(int(line.split()[1]) / 2 ** 20, 2)      # kB -> GiB
    except Exception:  # noqa: BLE001 - no /proc/meminfo : unmeasured
        return None
    return None


def http_status(url: str, timeout: float = 10.0) -> int:
    try:
        with NOPROXY.open(urllib.request.Request(url, method="GET"), timeout=timeout) as r:
            return r.status
    except Exception as exc:  # noqa: BLE001 - no answer is a measurement too
        code = getattr(exc, "code", None)
        return int(code) if code else 0


def real_gate(base: str, mem_floor_gib: float) -> dict:
    """{"verdict": "green" | "red", "mini_http", "mem_avail_gib", "detail"}."""
    mini = http_status(base.rstrip("/") + "/health")
    mem = mem_avail_gib()
    detail = []
    if mini != 200:
        detail.append("mini /health HTTP %s" % mini)
    if mem is None:
        detail.append("available memory not measurable")          # unmeasured is not above the floor : the gate closes
    elif mem < mem_floor_gib:
        detail.append("available memory %.2f GiB < %.1f" % (mem, mem_floor_gib))
    return {"verdict": "green" if not detail else "red", "mini_http": mini, "mem_avail_gib": mem, "detail": "; ".join(detail)}


def load_capability():
    spec = importlib.util.spec_from_file_location("mini_appoint_rerank", CAPABILITY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def default_runner(cap, keys: dict):
    """The job as the capability plays it : deep list of the code search, then ONE pick by the mini."""

    def run(item: dict) -> dict:
        return cap.search(item["need"], item.get("root") or cap.DEFAULT_ROOT, item.get("collection") or cap.DEFAULT_COLLECTION,
                          emb_key=keys.get("emb", ""), qdrant_key=keys.get("qdrant", ""), base=keys.get("base", cap.DEFAULT_BASE),
                          key=keys.get("mini", ""), model=keys.get("model", cap.DEFAULT_MODEL),
                          top=max(1, int(item.get("top") or cap.PICK_N)))

    return run


# ---------------------------------------------------------------- the scheduler
class Scheduler:
    def __init__(self, args, run_job, gate, sleep=time.sleep, clock=time.monotonic):
        self.args = args
        self.run_job, self.gate, self.sleep, self.clock = run_job, gate, sleep, clock
        self.allowance = Allowance(Path(args.allowance))
        ceiling = self.allowance.in_flight_ceiling()
        self.max_active = max(1, min(int(args.max_active or ceiling), ceiling))
        self.work = Path(args.workdir)
        if not getattr(args, "stop_file", None):
            args.stop_file = str(self.work / "STOP")
        (self.work / "results").mkdir(parents=True, exist_ok=True)
        self.state_path, self.events_path = self.work / "state.json", self.work / "scheduler.jsonl"
        self.state = self._load_state()
        self.items_by_id = {jid: job["item"] for jid, job in self.state["jobs"].items() if job.get("item")}
        self.lock = threading.Lock()
        self.active = {}
        self.pool = ThreadPoolExecutor(max_workers=self.max_active)
        self.session_launches = 0
        self._stop_announced = False

    def _load_state(self) -> dict:
        if self.state_path.is_file():
            try:
                st = json.loads(self.state_path.read_text(encoding="utf-8"))
                if isinstance(st, dict) and isinstance(st.get("jobs"), dict):
                    return st
            except ValueError:
                pass
        return {"version": 1, "queue_sha256": None, "jobs": {}}

    def _save_state(self) -> None:
        atomic_write_json(self.state_path, self.state)

    def _event(self, event: str, **fields) -> None:
        row = {"utc": utcnow(), "event": event}
        row.update(fields)
        with open(self.events_path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _write_result(self, item: dict, payload: dict) -> None:
        payload.update({"id": item["id"], "kind": item["kind"], "lane": item.get("lane")})
        atomic_write_json(self.work / "results" / ("%s.json" % safe_name(item["id"])), payload)

    # ---- queue
    def merge_queue(self, items: list[dict], digest: str) -> int:
        """Takes the jobs of a (re)read queue. New -> pending ; a changed line -> pending again (once the running launch, if
        any, is over) ; gone from the file while still waiting -> withdrawn. Returns the number of jobs added or requeued."""
        added, ids = 0, set()
        with self.lock:
            for item in items:
                jid, sha = item["id"], item_sha(item)
                ids.add(jid)
                self.items_by_id[jid] = item
                job = self.state["jobs"].get(jid)
                if job is None:
                    self.state["jobs"][jid] = {"status": "pending", "attempts": 0, "not_before": None, "item_sha": sha, "item": item}
                    added += 1
                    self._event("queued", id=jid, kind=item["kind"], lane=item.get("lane"))
                elif job.get("item_sha") != sha:
                    if job["status"] == "running":
                        job["pending_sha"] = sha                     # played again when this launch is over
                        continue
                    self.state["jobs"][jid] = {"status": "pending", "attempts": 0, "not_before": None, "item_sha": sha, "item": item}
                    added += 1
                    self._event("requeued", id=jid, reason="the queue line changed")
            for jid, job in self.state["jobs"].items():
                if jid not in ids and job["status"] in ("pending", "deferred"):
                    job["status"] = "withdrawn"
                    self._event("withdrawn", id=jid, reason="absent-from-the-queue")
            self.state["queue_sha256"] = digest
            self._save_state()
        return added

    def requeue_interrupted(self) -> int:
        """A job left `running` by an earlier process is pending again : the job is read-only, a replay is harmless."""
        n = 0
        with self.lock:
            for jid, job in self.state["jobs"].items():
                if job["status"] == "running":
                    job["status"] = "pending"
                    n += 1
                    self._event("requeued", id=jid, reason="interrupted-by-a-restart", attempts=job.get("attempts"))
            if n:
                self._save_state()
        return n

    def _eligible(self, now: float) -> list:
        """The waiting jobs a launch could take now, in queue order."""
        out = []
        with self.lock:
            for jid, job in self.state["jobs"].items():
                if job["status"] == "pending" or (job["status"] == "deferred" and (job.get("not_before") or 0) <= now):
                    if jid in self.items_by_id:
                        out.append(jid)
        return out

    # ---- one tick
    def tick(self) -> dict:
        now = self.clock()
        with self.lock:
            for jid, job in self.state["jobs"].items():
                if job["status"] == "deferred" and job.get("attempts", 0) >= self.args.max_attempts:
                    job.update(status="failed", finished=utcnow())
                    self._event("attempts-exhausted", id=jid, attempts=job["attempts"], last_error=job.get("last_error"))
        gate = self.gate()
        self.state["last_gate"] = gate
        eligible = self._eligible(now)
        refused, launched, dry = 0, 0, 0
        # 1. the allowance, before any hold : a refusal costs no call and must not wait for the gate
        for jid in list(eligible):
            item = self.items_by_id[jid]
            verdict, why = self.allowance.verdict_of(item["kind"])
            if verdict != "PROMOTE":
                with self.lock:
                    self.state["jobs"][jid].update(status="refused", finished=utcnow())
                    self._write_result(item, {"status": "refused", "verdict": verdict, "reason": why, "order": []})
                    self._event("refused", id=jid, kind=item["kind"], verdict=verdict, reason=why)
                    self._save_state()
                eligible.remove(jid)
                refused += 1
        # 2. the launches, under the holds
        stop_now = Path(self.args.stop_file).is_file()
        if stop_now and not self._stop_announced:
            self._event("stop-file", action="holding-new-launches", running=len(self.active))
            self._stop_announced = True
        if not stop_now:
            self._stop_announced = False
        held = None
        for jid in eligible:
            item = self.items_by_id[jid]
            if stop_now:
                held = "stop-file"
            elif gate.get("verdict") != "green":
                held = "gate-%s" % gate.get("verdict")
            elif len(self.active) >= self.max_active:
                held = "capacity-target"
            elif self.args.max_launch and self.session_launches >= self.args.max_launch:
                held = "session-max-launch"
            elif self.args.launch_gap_s > 0 and self.state.get("last_launch_ts") is not None \
                    and self.state["last_launch_ts"] + self.args.launch_gap_s > now:
                held = "launch-gap"
            if held:
                break
            if self.args.dry_run:
                self._event("dry-launch", id=jid, kind=item["kind"])
                dry += 1
                continue
            self._launch(jid, item, now)
            launched += 1
        if held:
            self._event("held", reason=held, waiting=len(eligible) - launched - dry, active=len(self.active),
                        gate=gate.get("verdict"))
        with self.lock:
            self._save_state()
        return {"gate": gate.get("verdict"), "launched": launched, "refused": refused, "dry": dry, "held": held,
                "active": len(self.active), "max_active": self.max_active}

    def _launch(self, jid: str, item: dict, now: float) -> None:
        with self.lock:
            job = self.state["jobs"][jid]
            job.update(status="running", attempts=job.get("attempts", 0) + 1, not_before=None, started=utcnow(), item=item,
                       item_sha=item_sha(item))
            self.state["last_launch_ts"] = now
            self.session_launches += 1
            self._event("launch", id=jid, kind=item["kind"], lane=item.get("lane"), attempt=job["attempts"])
            self._save_state()
            fut = self.pool.submit(self._run_job, jid, item)
            self.active[jid] = fut

    def _run_job(self, jid: str, item: dict) -> None:
        """In the worker thread : the job, then its bookkeeping -- whoever waits on the future reads the final status."""
        ok, out, err = self._work(item)
        self._finish(jid, item, ok, out, err)

    def _work(self, item: dict):
        """(ok, answer, error) ; never raises : a failed job is re-offered, the scheduler goes on."""
        try:
            limits = self.allowance.limits_of(item["kind"])
            played = dict(item)
            if limits.get("top") and int(item.get("top") or limits["top"]) > int(limits["top"]):
                # the measured form asks for 5 numbers : a job asking more is played in the measured form
                played["top"] = int(limits["top"])
                self._event("clamped", id=item["id"], field="top", value=limits["top"], reason="allowance limit")
            return True, self.run_job(played), None
        except Exception as exc:  # noqa: BLE001 - the job failed ; the scheduler goes on
            return False, None, "%s: %s" % (type(exc).__name__, str(exc)[:200])

    def _finish(self, jid: str, item: dict, ok: bool, out, err) -> None:
        with self.lock:
            self.active.pop(jid, None)
            job = self.state["jobs"].get(jid)
            if job is None or job["status"] != "running" or job.get("item_sha") != item_sha(item):
                return                                          # not this launch's job any more
            mini = (out or {}).get("mini") or {}
            if ok and mini.get("http") == 200:
                job.update(status="done", finished=utcnow(), last_error=None,
                           mini={k: mini.get(k) for k in ("prompt_tokens", "completion_tokens", "dt", "lazy")})
                self._write_result(item, dict(out, status="done"))
                self._event("done", id=jid, kind=item["kind"], attempt=job["attempts"], picked=len(mini.get("picked") or []),
                            prompt_tokens=mini.get("prompt_tokens"), dt=mini.get("dt"))
            else:
                err = err or "mini HTTP %s" % mini.get("http")
                job["last_error"] = err
                if job["attempts"] >= self.args.max_attempts:
                    job.update(status="failed", finished=utcnow())
                    self._write_result(item, {"status": "failed", "reason": err, "order": []})
                    self._event("failed", id=jid, kind=item["kind"], attempts=job["attempts"], error=err)
                else:
                    wait = self.args.backoff_s * job["attempts"]
                    job.update(status="deferred", not_before=self.clock() + wait)
                    self._event("retry-scheduled", id=jid, kind=item["kind"], attempt=job["attempts"], not_in_s=wait, error=err)
            if job.get("pending_sha"):                           # the queue line changed while it ran : played again
                new = {"status": "pending", "attempts": 0, "not_before": None, "item_sha": job["pending_sha"],
                       "item": self.items_by_id.get(jid, item)}
                self.state["jobs"][jid] = new
                self._event("requeued", id=jid, reason="the queue line changed")
            self._save_state()

    def wait_launched(self) -> None:
        """Lets the jobs launched so far end (used by --once and --dry-run)."""
        with self.lock:
            futs = list(self.active.values())
        for f in futs:
            f.result()

    def unfinished(self) -> bool:
        with self.lock:
            return bool(self.active) or any(job["status"] in OPEN for job in self.state["jobs"].values())

    def counts(self) -> dict:
        out = {}
        for job in self.state["jobs"].values():
            out[job["status"]] = out.get(job["status"], 0) + 1
        return out

    def run(self) -> dict:
        """Reads the queue, then ticks until it is drained (or forever with --watch). Returns the job counts."""
        items, digest = load_queue(Path(self.args.queue))
        self.merge_queue(items, digest)
        self.requeue_interrupted()
        deadline = self.clock() + self.args.timeout_s if self.args.timeout_s else None
        try:
            while True:
                self.tick()
                if self.args.once or self.args.dry_run:
                    self.wait_launched()
                    self._event("tick-done", counts=self.counts())
                    break
                if deadline and self.clock() >= deadline:
                    self.wait_launched()
                    self._event("timeout", counts=self.counts())
                    break
                if not self.args.watch and not self.unfinished():
                    self._event("drained", counts=self.counts())
                    break
                if self.args.watch:
                    # re-read the queue each poll and merge on digest change : a job APPENDED after the queue drained is
                    # picked up without a restart. A read error keeps the last good queue.
                    try:
                        items, digest = load_queue(Path(self.args.queue))
                    except QueueError as exc:
                        self._event("queue-reload-error", error=str(exc)[:200])
                    else:
                        if digest != self.state.get("queue_sha256"):
                            self.merge_queue(items, digest)
                            self._event("queue-reloaded", digest=digest[:12], jobs=len(items))
                self.sleep(self.args.poll_s)
        finally:
            self.pool.shutdown(wait=True)
            self._requeue_for_next_run()
        with self.lock:
            self._save_state()
            return self.counts()

    def _requeue_for_next_run(self):
        """The process is leaving : a job still marked running has in fact been interrupted."""
        with self.lock:
            for jid, job in self.state["jobs"].items():
                if job["status"] == "running":
                    job["status"] = "pending"


def parse_args(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[2])
    ap.add_argument("--queue", required=True, help="JSONL : one appoint job per line")
    ap.add_argument("--workdir", required=True, help="state.json, scheduler.jsonl, results/")
    ap.add_argument("--allowance", default=str(ALLOWANCE))
    ap.add_argument("--max-active", type=int, default=0, help="jobs in flight at most ; default and ceiling = the allowance")
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--backoff-s", type=float, default=30.0, help="wait before a re-offer : backoff x attempts so far")
    ap.add_argument("--poll-s", type=float, default=2.0)
    ap.add_argument("--launch-gap-s", type=float, default=0.0)
    ap.add_argument("--max-launch", type=int, default=0, help="0 = no session ceiling")
    ap.add_argument("--timeout-s", type=float, default=0.0, help="0 = no deadline")
    ap.add_argument("--stop-file", default=None, help="default : <workdir>/STOP")   # filled by Scheduler on an empty value
    ap.add_argument("--mem-floor-gib", type=float, default=1.5)
    ap.add_argument("--base", default=None, help="the mini's base URL ; default = the allowance's")
    ap.add_argument("--key-file", default=None, help="the mini's key file ; default = the capability's")
    ap.add_argument("--env-emb", default=None, help="file giving VLLM_API_KEY and QDRANT_API_KEY ; default = the capability's")
    ap.add_argument("--once", action="store_true", help="one tick, then wait for what it launched")
    ap.add_argument("--watch", action="store_true", help="keep reading the queue instead of stopping when it is drained")
    ap.add_argument("--dry-run", action="store_true", help="one tick, events only : no job is run")
    ap.add_argument("--enqueue", default=None, help="append this job (JSON) to the queue, check it, and exit")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.enqueue:
        try:
            item = json.loads(args.enqueue)
            validate_item(item, "job")
        except ValueError as exc:
            print("refused: %s" % exc)
            return 2
        try:                                                      # the queue as it stands : an invalid line or a known id
            items, _ = load_queue(Path(args.queue)) if Path(args.queue).exists() else ([], "")
        except QueueError as exc:
            print("queue refused: %s" % exc)
            return 2
        if any(it["id"] == item["id"] for it in items):
            print("already queued: %s" % item["id"])              # idempotent : one id, one line
            return 0
        try:                                                      # a hand-written file may lack its last newline
            qpath = Path(args.queue)
            sep = ""
            if qpath.exists():
                raw = qpath.read_bytes()
                if raw and not raw.endswith(b"\n"):
                    sep = "\n"
            with open(qpath, "a", encoding="utf-8", newline="\n") as fh:
                fh.write(sep + json.dumps(item, ensure_ascii=False) + "\n")
        except OSError as exc:
            print("queue refused: %s" % exc)
            return 2
        print("queued: %s" % item["id"])
        return 0
    try:
        load_queue(Path(args.queue))
    except QueueError as exc:
        print("queue refused: %s" % exc)
        return 2
    cap = load_capability()
    allowance = Allowance(Path(args.allowance))
    drift = capability_drift(allowance, cap)
    if drift:
        print("allowance refused: %s" % "; ".join(drift))
        return 2
    keys = {"base": args.base or allowance.table["model"]["base"], "model": allowance.table["model"]["name"]}
    keys["mini"] = cap.read_key(args.key_file or cap.DEFAULT_KEY_FILE)
    env = cap.read_env(args.env_emb or cap.DEFAULT_ENV_EMB)
    keys["emb"], keys["qdrant"] = env.get("VLLM_API_KEY", ""), env.get("QDRANT_API_KEY", "")
    if not args.stop_file:
        args.stop_file = str(Path(args.workdir) / "STOP")
    sched = Scheduler(args, default_runner(cap, keys), lambda: real_gate(keys["base"], args.mem_floor_gib))
    counts = sched.run()
    print("jobs: %s" % json.dumps(counts, sort_keys=True))
    return 1 if counts.get("failed") else 0


if __name__ == "__main__":
    sys.exit(main())
