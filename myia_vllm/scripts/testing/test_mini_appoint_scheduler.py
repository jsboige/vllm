# -*- coding: utf-8 -*-
"""Tests of mini_appoint_scheduler.py (the scheduler of mini appoint jobs, complementary to nb_coder_scheduler.py).
No network, no key, no model : the capability and the gate are replaced by fakes. Standard library only.
    python -I myia_vllm/scripts/testing/test_mini_appoint_scheduler.py"""
import contextlib
import importlib.util
import io
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("mini_appoint_scheduler", HERE / "mini_appoint_scheduler.py")
s = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s)

ALLOWANCE = {
    "model": {"name": "fake-mini", "base": "http://127.0.0.1:9"},
    "kinds": {
        "rerank_listwise": {"verdict": "PROMOTE", "limits": {"max_candidates": 60, "top": 5, "max_tokens": 24, "in_flight": 2}},
        "rerank_pointwise": {"verdict": "INCONCLUSIVE", "why_not": "measured : no significant gain", "limits": {"in_flight": 4}},
    },
}


def ok(item, http=200):
    return {"need": item["need"], "order": [{"rank": 1, "path": "a/%s.py" % item["id"], "search_rank": 3, "score": 0.8}],
            "mini": {"http": http, "picked": [3], "prompt_tokens": 1300, "completion_tokens": 15, "dt": 0.8, "lazy": False}}


def job(jid, kind="rerank_listwise", **more):
    out = {"id": jid, "kind": kind, "lane": "lane:test", "need": "where is %s" % jid}
    out.update(more)
    return out


class StopLoop(Exception):
    pass


UNSET = object()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.queue = self.dir / "appoint.jsonl"
        self.allowance = self.dir / "allowance.json"
        self.allowance.write_text(json.dumps(ALLOWANCE), encoding="utf-8")
        self.work = self.dir / "work"
        self.t = [1000.0]
        self.gate_verdict = ["green"]
        self.played = []

    def write_queue(self, items):
        self.queue.write_text("".join(json.dumps(it) + "\n" for it in items), encoding="utf-8")

    def runner(self, item):
        self.played.append((item["id"], item["need"], item.get("top")))
        return ok(item)

    def scheduler(self, items, *flags, runner=UNSET, gate=None, sleep=None, work=None):
        """A scheduler whose queue was read once (as run() and main() do before the first tick). A sleeping fake
        advances the fake clock : a job waiting for its backoff does not spin forever. `work` : another state directory."""
        self.write_queue(items)
        args = s.parse_args(["--queue", str(self.queue), "--workdir", str(work or self.work), "--allowance", str(self.allowance)] + list(flags))
        gate = gate or (lambda: {"verdict": self.gate_verdict[0], "detail": ""})
        sch = s.Scheduler(args, self.runner if runner is UNSET else runner, gate, sleep=sleep or self.sleep,
                          clock=lambda: self.t[0])
        sch.merge_queue(*s.load_queue(self.queue))
        self.addCleanup(sch.pool.shutdown, wait=True)
        return sch

    def sleep(self, sec):
        self.t[0] += sec

    def status(self, sch, jid):
        return sch.state["jobs"][jid]["status"]

    def events(self):
        path = self.work / "scheduler.jsonl"
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]

    def result(self, jid):
        return json.loads((self.work / "results" / ("%s.json" % jid)).read_text(encoding="utf-8"))


class Queue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "q.jsonl"

    def test_a_closed_set_of_fields(self):
        good = [job("a"), {"id": "b", "kind": "rerank_listwise", "need": "n", "top": 3}]
        self.path.write_text("# a comment\n\n" + "".join(json.dumps(g) + "\n" for g in good), encoding="utf-8")
        items, digest = s.load_queue(self.path)
        self.assertEqual(items, good)
        self.assertEqual(len(digest), 64)
        for text, word in ((json.dumps(job("a", ned="typo")), "unknown field(s) ned"),
                           (json.dumps({"id": "a", "kind": "rerank_listwise"}), "missing field(s) need"),
                           ('{"id": "a", ', "not JSON"),
                           ("[1, 2]", "not an object"),
                           (json.dumps(job("a", top="5")), "field top must be int"),
                           (json.dumps(job("a", top=True)), "field top must be int"),
                           (json.dumps({"id": "", "kind": "rerank_listwise", "need": "n"}), "missing field(s) id")):
            self.path.write_text(text + "\n", encoding="utf-8")
            with self.assertRaisesRegex(s.QueueError, re.escape(word)):
                s.load_queue(self.path)
        self.path.write_text(json.dumps(job("a")) + "\n" + json.dumps(job("a", need="other")) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(s.QueueError, "duplicate id 'a'"):
            s.load_queue(self.path)
        with self.assertRaisesRegex(s.QueueError, "cannot read"):
            s.load_queue(self.path.with_name("absent.jsonl"))

    def test_an_id_outside_the_bounded_format_is_refused(self):
        self.path.write_text(json.dumps(job("c200_a1")) + "\n", encoding="utf-8")
        self.assertEqual(s.load_queue(self.path)[0][0]["id"], "c200_a1")
        for bad in ("c200/a1", "c200 a1", "a" * 121, "\u00e91"):
            self.path.write_text(json.dumps(job(bad)) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(s.QueueError, r"outside \[A-Za-z0-9._-\]\{1,120\}"):
                s.load_queue(self.path)

    def test_two_ids_never_share_a_result_name(self):
        self.assertEqual(s.safe_name("c200-a1"), "c200-a1")           # a lower-case valid id names its own file
        names = {s.safe_name(j) for j in ("c200/a1", "c200_a1", "c200 a1", "c200/a1" * 40)}
        self.assertEqual(len(names), 4)
        # NTFS is case-insensitive : "A" and "a" must not land on one file
        self.assertEqual(s.safe_name("a"), "a")
        self.assertTrue(s.safe_name("A").startswith("a-"))
        self.assertEqual(len({s.safe_name(j).casefold() for j in ("A", "a", "C200-A1", "c200-a1")}), 4)


class Admission(Base):
    def test_only_a_promoted_kind_costs_a_call(self):
        sch = self.scheduler([job("a"), job("b", "rerank_pointwise"), job("c", "summarise_log")])
        summary = sch.tick()
        sch.wait_launched()
        self.assertEqual((summary["launched"], summary["refused"]), (1, 2))
        self.assertEqual(self.played, [("a", "where is a", None)])
        self.assertEqual((self.status(sch, "a"), self.status(sch, "b"), self.status(sch, "c")), ("done", "refused", "refused"))
        self.assertEqual(self.result("a")["status"], "done")
        self.assertEqual(self.result("a")["order"][0]["path"], "a/a.py")
        rb, rc = self.result("b"), self.result("c")
        self.assertEqual((rb["status"], rb["verdict"], rb["order"]), ("refused", "INCONCLUSIVE", []))
        self.assertIn("measured", rb["reason"])
        self.assertEqual((rc["status"], rc["verdict"]), ("refused", "UNMEASURED"))
        self.assertIn("pre-registration", rc["reason"])
        refused = [e for e in self.events() if e["event"] == "refused"]
        self.assertEqual(sorted(e["id"] for e in refused), ["b", "c"])

    def test_refusal_does_not_wait_for_the_gate(self):
        sch = self.scheduler([job("a"), job("b", "summarise_log")], gate=lambda: {"verdict": "red"})
        summary = sch.tick()
        self.assertEqual((summary["launched"], summary["refused"], summary["held"]), (0, 1, "gate-red"))
        self.assertEqual(self.played, [])

    def test_the_allowance_bounds_the_jobs_in_flight(self):
        self.assertEqual(self.scheduler([job("a")]).max_active, 2)
        self.assertEqual(self.scheduler([job("a")], "--max-active", "8").max_active, 2)
        self.assertEqual(self.scheduler([job("a")], "--max-active", "1").max_active, 1)

    def test_more_than_five_numbers_is_not_played(self):
        sch = self.scheduler([job("a", top=9)])
        sch.tick()
        sch.wait_launched()
        self.assertEqual(self.played, [("a", "where is a", 5)])   # the measured form
        self.assertEqual([e["event"] for e in self.events() if e["event"] == "clamped"], ["clamped"])

    def test_dry_run_runs_nothing(self):
        sch = self.scheduler([job("a"), job("b")], "--dry-run")
        counts = sch.run()
        self.assertEqual(counts, {"pending": 2})
        self.assertEqual(self.played, [])
        self.assertEqual([e["event"] for e in self.events()], ["queued", "queued", "dry-launch", "dry-launch", "tick-done"])


class Holds(Base):
    def test_capacity_target(self):
        release = threading.Event()

        def slow(item):
            self.played.append(item["id"])
            release.wait(10)
            return ok(item)

        sch = self.scheduler([job(j) for j in "abcde"], runner=slow)
        first = sch.tick()
        self.assertEqual((first["launched"], first["active"], first["held"]), (2, 2, "capacity-target"))
        self.assertEqual(sorted(self.played), ["a", "b"])
        held = [e for e in self.events() if e["event"] == "held"]
        self.assertEqual((held[-1]["reason"], held[-1]["waiting"], held[-1]["active"]), ("capacity-target", 3, 2))
        release.set()
        sch.wait_launched()
        self.assertEqual([self.status(sch, j) for j in "abcde"], ["done", "done", "pending", "pending", "pending"])
        self.assertEqual(sch.tick()["launched"], 2)
        sch.wait_launched()
        self.assertEqual(sch.tick()["launched"], 1)
        sch.wait_launched()
        self.assertEqual(sch.counts(), {"done": 5})

    def test_stop_file_freezes_new_launches_only(self):
        release = threading.Event()

        def slow(item):
            release.wait(10)
            return ok(item)

        sch = self.scheduler([job("a"), job("b")], runner=slow)
        (self.work / "STOP").write_text("", encoding="utf-8")
        held = sch.tick()
        self.assertEqual((held["launched"], held["held"]), (0, "stop-file"))
        self.assertEqual([e["event"] for e in self.events()], ["queued", "queued", "stop-file", "held"])
        (self.work / "STOP").unlink()
        self.assertEqual(sch.tick()["launched"], 2)               # the jobs were only held, never lost
        release.set()
        sch.wait_launched()

    def test_red_gate_holds_and_never_touches_a_job_in_flight(self):
        release = threading.Event()

        def slow(item):
            release.wait(10)
            return ok(item)

        sch = self.scheduler([job("a"), job("b")], "--max-active", "1", runner=slow)
        sch.tick()
        self.gate_verdict[0] = "red"                              # the mini goes away while `a` runs
        summary = sch.tick()
        self.assertEqual((summary["launched"], summary["held"], summary["active"]), (0, "gate-red", 1))
        self.assertEqual(self.status(sch, "a"), "running")        # not killed, not replayed
        release.set()
        sch.wait_launched()
        self.assertEqual(self.status(sch, "a"), "done")
        self.gate_verdict[0] = "green"
        self.assertEqual(sch.tick()["launched"], 1)

    def test_session_ceiling_and_launch_gap(self):
        sch = self.scheduler([job(j) for j in "abc"], "--max-launch", "1")
        sch.tick()
        sch.wait_launched()
        summary = sch.tick()
        self.assertEqual((summary["launched"], summary["held"]), (0, "session-max-launch"))
        gap = self.scheduler([job(j) for j in "ab"], "--launch-gap-s", "5", work=self.dir / "work-gap")
        self.assertEqual(gap.tick()["launched"], 1)
        gap.wait_launched()
        self.assertEqual(gap.tick()["held"], "launch-gap")
        self.t[0] += 5
        self.assertEqual(gap.tick()["launched"], 1)


class Failures(Base):
    def test_a_failure_is_offered_again_after_a_backoff(self):
        calls = []

        def flaky(item):
            calls.append(item["id"])
            if len(calls) == 1:
                raise RuntimeError("mini down")
            return ok(item)

        sch = self.scheduler([job("a")], "--max-attempts", "3", "--backoff-s", "20", runner=flaky)
        sch.tick()
        sch.wait_launched()
        self.assertEqual((self.status(sch, "a"), sch.state["jobs"]["a"]["attempts"]), ("deferred", 1))
        self.assertEqual(sch.state["jobs"]["a"]["not_before"], 1020.0)
        self.assertEqual(sch.tick()["launched"], 0)               # too early
        self.assertFalse((self.work / "results" / "a.json").is_file())
        self.t[0] += 20
        self.assertEqual(sch.tick()["launched"], 1)
        sch.wait_launched()
        self.assertEqual((calls, self.status(sch, "a")), (["a", "a"], "done"))
        kinds = [e["event"] for e in self.events()]
        self.assertEqual(kinds, ["queued", "launch", "retry-scheduled", "launch", "done"])   # no `held` : nothing was waiting

    def test_a_silent_mini_is_a_failure_of_the_job(self):
        def silent(item):
            return {"need": item["need"], "order": [], "mini": {"http": 503, "picked": []}}

        sch = self.scheduler([job("a")], "--max-attempts", "1", runner=silent)
        sch.tick()
        sch.wait_launched()
        self.assertEqual((self.status(sch, "a"), sch.state["jobs"]["a"]["last_error"]), ("failed", "mini HTTP 503"))
        self.assertEqual((self.result("a")["status"], self.result("a")["order"]), ("failed", []))

    def test_attempts_exhausted(self):
        def always(item):
            raise RuntimeError("search service unavailable")

        sch = self.scheduler([job("a")], "--max-attempts", "2", "--backoff-s", "1", runner=always)
        for _ in range(2):
            sch.tick()
            sch.wait_launched()
            self.t[0] += 10
        self.assertEqual(self.status(sch, "a"), "failed")
        sch.tick()
        self.assertEqual([e["event"] for e in self.events()].count("launch"), 2)
        self.assertIn("failed", [e["event"] for e in self.events()])


class Persistence(Base):
    def test_one_event_per_decision_and_a_reloadable_state(self):
        sch = self.scheduler([job("a"), job("b", "rerank_pointwise")])
        sch.tick()
        sch.wait_launched()
        events = self.events()
        self.assertEqual([e["event"] for e in events], ["queued", "queued", "refused", "launch", "done"])
        self.assertTrue(all(set(("utc", "event")) <= set(e) for e in events))
        state = json.loads((self.work / "state.json").read_text(encoding="utf-8"))
        self.assertEqual({k: v["status"] for k, v in state["jobs"].items()}, {"a": "done", "b": "refused"})
        self.assertEqual(state["jobs"]["a"]["mini"]["prompt_tokens"], 1300)
        self.assertEqual(state["jobs"]["a"]["item"]["need"], "where is a")
        self.assertEqual(len(state["queue_sha256"]), 64)

    def test_a_job_left_running_by_a_crash_is_requeued(self):
        sch = self.scheduler([job("a")])
        sch.tick()
        sch.wait_launched()
        sch.state["jobs"]["a"].update(status="running", attempts=1)   # what a crash leaves behind
        sch._save_state()
        again = self.scheduler([])                                # the queue is empty : nothing new
        self.assertEqual(again.requeue_interrupted(), 1)
        self.assertEqual(again.state["jobs"]["a"]["status"], "pending")
        self.assertEqual(again.tick()["launched"], 1)              # replayed : the job is read-only everywhere
        again.wait_launched()
        self.assertEqual(again.state["jobs"]["a"]["status"], "done")

    def test_watch_mode_reads_the_queue_again(self):
        sch = self.scheduler([job("a")], "--watch")
        steps = []

        def sleep(sec):
            steps.append(sec)
            if len(steps) == 1:                                   # a lane appends a job and changes another line
                self.write_queue([job("a", need="changed"), job("b")])
            elif len(steps) == 3:
                raise StopLoop()

        sch.sleep = sleep
        with self.assertRaises(StopLoop):
            sch.run()
        self.assertEqual((self.status(sch, "a"), self.status(sch, "b")), ("done", "done"))
        self.assertEqual(sorted(self.played), [("a", "changed", None), ("a", "where is a", None), ("b", "where is b", None)])
        kinds = [e["event"] for e in self.events()]
        self.assertIn("queue-reloaded", kinds)
        self.assertIn("requeued", kinds)

    def test_a_job_gone_from_the_queue_is_withdrawn(self):
        sch = self.scheduler([job("a"), job("b")], "--watch")
        (self.work / "STOP").write_text("", encoding="utf-8")
        steps = []

        def sleep(sec):
            steps.append(sec)
            if len(steps) == 1:
                self.write_queue([job("a")])
            else:
                raise StopLoop()

        sch.sleep = sleep
        with self.assertRaises(StopLoop):
            sch.run()
        self.assertEqual((self.status(sch, "a"), self.status(sch, "b")), ("pending", "withdrawn"))
        self.assertEqual(self.played, [])
        gone = [e for e in self.events() if e["event"] == "withdrawn"]
        self.assertEqual([(e["id"], e["reason"]) for e in gone], [("b", "absent-from-the-queue")])

    def test_run_drains_the_queue(self):
        sch = self.scheduler([job(j) for j in "abc"])
        self.assertEqual(sch.run(), {"done": 3})
        self.assertEqual(sorted(p[0] for p in self.played), ["a", "b", "c"])
        self.assertEqual([e["event"] for e in self.events()][-1], "drained")

    def test_once_waits_for_what_it_launched(self):
        # a runner that answers before the tick is over would free its slot mid-tick : the tick could then launch the
        # third job too. Hold the first two until the tick is done, as a real one-second call would.
        release = threading.Event()
        threading.Timer(0.3, release.set).start()

        def slow(item):
            release.wait(10)
            return ok(item)

        sch = self.scheduler([job(j) for j in "abc"], "--once", runner=slow)
        self.assertEqual(sch.run(), {"done": 2, "pending": 1})


class Gate(unittest.TestCase):
    def setUp(self):
        self.saved = (s.http_status, s.mem_avail_gib)
        s.http_status = lambda url, timeout=10.0: 200

    def tearDown(self):
        s.http_status, s.mem_avail_gib = self.saved

    def test_memory_above_the_floor_is_green_and_below_is_red(self):
        s.mem_avail_gib = lambda: 2.0
        g = s.real_gate("http://mini", 1.5)
        self.assertEqual((g["verdict"], g["detail"]), ("green", ""))
        s.mem_avail_gib = lambda: 1.0
        g = s.real_gate("http://mini", 1.5)
        self.assertEqual(g["verdict"], "red")
        self.assertIn("1.00 GiB < 1.5", g["detail"])

    def test_memory_that_cannot_be_measured_closes_the_gate(self):
        s.mem_avail_gib = lambda: None
        g = s.real_gate("http://mini", 1.5)
        self.assertEqual((g["verdict"], g["mem_avail_gib"]), ("red", None))
        self.assertIn("not measurable", g["detail"])


class CommandLine(Base):
    def test_enqueue_checks_the_job_before_appending(self):
        args = ["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue", json.dumps(job("a"))]
        self.assertEqual(s.main(args), 0)
        bad = args[:-1] + [json.dumps(job("b", ned="x"))]
        self.assertEqual(s.main(bad), 2)
        self.assertEqual(self.queue.read_text(encoding="utf-8"), json.dumps(job("a")) + "\n")

    def test_enqueue_refuses_a_job_it_cannot_place_in_a_valid_queue(self):
        self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue", json.dumps(job("a"))]), 0)
        before = self.queue.read_text(encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue", json.dumps(job("a", need="other"))]), 0)
        self.assertEqual(buf.getvalue().strip(), "already queued: a")   # one id, one line
        self.assertEqual(self.queue.read_text(encoding="utf-8"), before)
        self.queue.write_text(before + "{broken line\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue", json.dumps(job("b"))]), 2)
        self.assertIn("queue refused", buf.getvalue())
        self.assertEqual(self.queue.read_text(encoding="utf-8"), before + "{broken line\n")
        self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue",
                                 json.dumps(job("c200/d"))]), 2)                  # bad id : refused like any bad job

    def test_enqueue_keeps_a_file_without_its_final_newline_readable(self):
        self.queue.write_text(json.dumps(job("a")), encoding="utf-8")     # hand-written file, no trailing newline
        self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work), "--enqueue", json.dumps(job("b"))]), 0)
        items, _ = s.load_queue(self.queue)
        self.assertEqual([it["id"] for it in items], ["a", "b"])

    def test_enqueue_into_a_missing_directory_exits_2_without_traceback(self):
        missing = self.work / "absent" / "appoint.jsonl"
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(s.main(["--queue", str(missing), "--workdir", str(self.work), "--enqueue", json.dumps(job("a"))]), 2)
        self.assertIn("queue refused", buf.getvalue())

    def test_the_allowance_and_the_capability_must_agree(self):
        from types import SimpleNamespace
        allowance = s.Allowance(self.allowance)
        good = SimpleNamespace(DEEP_FILES=60, PICK_N=5, PICK_MAX_TOKENS=24)
        self.assertEqual(s.capability_drift(allowance, good), [])
        drift = s.capability_drift(allowance, SimpleNamespace(DEEP_FILES=50, PICK_N=5, PICK_MAX_TOKENS=24))
        self.assertEqual(len(drift), 1)
        self.assertIn("max_candidates=60 but DEEP_FILES=50", drift[0])
        # an INCONCLUSIVE kind is never played : its bench limits (15 candidates) are not compared, a promoted one's are
        drift = s.capability_drift(allowance, SimpleNamespace(DEEP_FILES=60, PICK_N=5, PICK_MAX_TOKENS=99))
        self.assertEqual(len(drift), 1)
        self.assertIn("max_tokens=24 but PICK_MAX_TOKENS=99", drift[0])

    def test_a_queue_that_cannot_be_read_stops_before_any_key_is_opened(self):
        self.queue.write_text("{not json}\n", encoding="utf-8")
        self.assertEqual(s.main(["--queue", str(self.queue), "--workdir", str(self.work)]), 2)
        self.assertFalse(self.work.exists())


if __name__ == "__main__":
    unittest.main()
