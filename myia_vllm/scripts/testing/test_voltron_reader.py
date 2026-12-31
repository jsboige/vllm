# -*- coding: utf-8 -*-
"""Tests of voltron_reader.py: a script narrows, the mini copies, a script checks.

No network, no engine, no service: the pure functions are tested directly, and
the service is replaced by a fake client (or an unreachable loopback port).
No test launches Docker.

The regression at the heart of it (measured on seat po-2028, 2026-12-28): the
service gate accepts a value that FIGURES in the data, whoever's line it comes
from. A mini left to read a log chunk by chunk filled absent fields with
numbers copied from other lines (113 of 216 cells). The source check must
refuse every one of them.

Execution: python -m pytest myia_vllm/scripts/testing/test_voltron_reader.py -v
"""
import importlib.util
import io
import json
import os
import tempfile
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("VOLTRON_READER_SRC") or os.path.join(HERE, "voltron_reader.py")


def load():
    spec = importlib.util.spec_from_file_location("voltron_reader_test", SRC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)   # __name__ != "__main__" -> no main()
    return mod


R = load()

# Same lines as a real vLLM boot (the 2026-12-28 log), shorter banner.
LOG = "\n".join([
    "(APIServer pid=1) INFO 12-27 13:45:19 [startup.py:38] banner version 0.34.0rc1.dev672+g8ca766326",
    "(EngineCore pid=77) INFO 12-27 13:46:21 [default_loader.py:539] Loading weights took 43.67 seconds",
    "(EngineCore pid=77) INFO 12-27 13:46:22 [model_runner.py:449] Model loading took 3.85 GiB memory and 46.084332 seconds",
    "(EngineCore pid=77) INFO 12-27 13:46:24 [kv_cache_utils.py:1134] GPU KV cache size: 111,542 tokens, "
    "Maximum concurrency for 32,768 tokens per request: 3.40x",
    "(EngineCore pid=77) INFO 12-27 13:46:27 [model_runner.py:1227] Graph capturing finished in 2 secs, took 0.39 GiB",
    "(EngineCore pid=77) INFO 12-27 13:46:29 [core.py:436] init engine (profile, create kv cache, warmup model) "
    "took 7.59 s (compilation: 0.46 s)",
])
# Lines of a log that carry NONE of the eight fields.
NOISE = "\n".join([
    "INFO 12-27 13:46:30 [default_loader.py:539] non_canonical weights took 12.3 seconds",
    'INFO 12-27 13:47:02 [client.py:88] POST /v1/task from 172.17.0.1:56444 -> 200, 0.4% of the KV cache',
])
ANSWER = {
    "version": "0.34.0rc1.dev672+g8ca766326", "kv_cache_tokens": "111,542",
    "max_concurrency": "3.40x", "weights_load_seconds": "43.67", "model_load_memory": "3.85 GiB",
    "model_load_seconds": "46.084332", "graph_capture_memory": "0.39 GiB", "init_engine_seconds": "7.59",
}


# --- text -------------------------------------------------------------------
def test_chunk_lines_cut_on_line_boundaries_and_lose_nothing():
    text = "\n".join("line %02d" % i for i in range(40))
    chunks = R.chunk_lines(text, 100)
    assert all(len(c) <= 100 for c in chunks)
    assert "\n".join(chunks) == text                 # the text is rebuilt exactly
    assert all(c.startswith("line ") for c in chunks)  # every chunk starts at a line start


def test_chunk_lines_hard_split_a_line_over_the_limit():
    chunks = R.chunk_lines("x" * 45 + "\n" + "short", 20)
    assert [len(c) for c in chunks] == [20, 20, 11]   # 20 + 20, then the last 5 with 'short'
    assert "".join(chunks) == "x" * 45 + "\nshort"


def test_chunk_lines_empty_text_gives_no_chunk():
    assert R.chunk_lines("") == []


def test_prefilter_keeps_the_line_numbers_and_names_the_fields():
    hits = R.prefilter(LOG, R.BOOT_SOURCES)
    assert [h["line"] for h in hits] == [1, 2, 3, 4, 5, 6]
    assert hits[0]["fields"] == ["version"]
    assert hits[3]["fields"] == ["kv_cache_tokens", "max_concurrency"]   # one line, two fields
    assert hits[2]["fields"] == ["model_load_memory", "model_load_seconds"]
    assert R.prefilter(NOISE, R.BOOT_SOURCES) == []
    assert R.prefilter(NOISE, {"line": ["non_canonical", "client.py"]})[1]["line"] == 2


def test_boot_reference_reads_the_fields_and_none_when_absent():
    reference = R.boot_reference(LOG)
    assert reference["version"] == "0.34.0rc1.dev672+g8ca766326"
    assert reference["kv_cache_tokens"] == "111,542"
    assert reference["max_concurrency"] == "3.40x"
    assert reference["model_load_memory"] == "3.85 GiB"
    assert reference["init_engine_seconds"] == "7.59"
    assert all(v is None for v in R.boot_reference(NOISE).values())


# --- last boot ---------------------------------------------------------------
BANNER = "[startup.py:38] banner version "
DONE = "INFO:     Application startup complete."


def test_boot_segment_takes_the_last_boot_of_a_log_that_keeps_every_boot():
    """A container's log keeps every boot since its creation."""
    text = ("noise\n" + BANNER + "0.33.0\nold boot\n" + DONE + "\nrequests\n"
            + BANNER + "1.2\nnew boot\n" + DONE + "\nrequests served since\n")
    segment = R.boot_segment(text)
    assert segment == {"first_line": 6, "text": BANNER + "1.2\nnew boot\n" + DONE + "\n"}


def test_boot_segment_of_an_unfinished_boot_runs_to_the_end_and_none_without_banner():
    segment = R.boot_segment("noise\n" + BANNER + "1.2\nloading\n")
    assert segment == {"first_line": 2, "text": BANNER + "1.2\nloading\n"}
    assert R.boot_segment("no banner here") is None
    assert R.boot_segment("") is None


# --- checks -----------------------------------------------------------------
def test_extract_gate_accepts_copied_strings_numbers_and_null():
    data = "GPU KV cache size: 111,542 tokens ; took 46.08 seconds"
    values = {"a": "111,542", "b": 111542, "c": 46.08, "d": None}
    assert R.extract_gate(values, data, ["a", "b", "c", "d"]) == []


def test_extract_gate_lists_every_kind_of_bad_answer():
    data = "took 46.08 seconds"
    problems = R.extract_gate({"a": "46.08 seconds", "b": 12.5, "c": "reformulated", "e": 1},
                              data, ["a", "b", "c", "d"])
    assert "missing keys ['d']" in problems
    assert "extra keys ['e']" in problems
    assert "b: number absent from the data" in problems
    assert "c: not copied from the data" in problems
    assert len(problems) == 4


def test_source_check_accepts_a_value_from_the_line_of_its_own_field():
    assert R.source_check(ANSWER, LOG, R.BOOT_SOURCES) == {}


def test_source_check_refuses_a_value_copied_from_another_line():
    """The measured failure: every field filled on a text that has no source line."""
    filled = {f: "12.3" for f in R.BOOT_FIELDS}
    filled["version"] = "172.17.0.1"
    problems = R.source_check(filled, NOISE, R.BOOT_SOURCES)
    assert set(problems) == set(R.BOOT_FIELDS)
    assert all(why == "no source line in the data" for why in problems.values())


def test_source_check_refuses_a_value_of_the_right_kind_but_the_wrong_line():
    """The source line IS in the data, the value comes from another one."""
    values = dict(ANSWER, weights_load_seconds="12.3")     # 12.3 is on the 'non_canonical' line
    problems = R.source_check(values, LOG + "\n" + NOISE, R.BOOT_SOURCES)
    assert problems == {"weights_load_seconds": "value not on a source line of its own"}


def test_checked_fields_sets_the_refused_ones_to_null_and_counts_empty_as_null():
    values = dict(ANSWER, weights_load_seconds="12.3", graph_capture_memory="")
    checked, problems = R.checked_fields(values, LOG + "\n" + NOISE, R.BOOT_FIELDS, R.BOOT_SOURCES,
                                         R.BOOT_REFERENCE)
    assert checked["weights_load_seconds"] is None
    assert checked["graph_capture_memory"] is None
    assert problems == ["weights_load_seconds: value not on a source line of its own"]
    assert checked["version"] == ANSWER["version"]


def test_numbers_and_as_number_read_units_and_separators():
    assert R.as_number("3.85 GiB memory") == 3.85
    assert R.as_number("111,542 tokens") == 111542.0
    assert R.as_number(True) is None and R.as_number("none") is None
    assert R.as_number(7) == 7.0
    assert 111542.0 in R.numbers_in("GPU KV cache size: 111,542 tokens")


# --- capture regex check: two fields on one line ------------------------------
# The limit measured in review of #1025: one line carries two fields, and the
# source check asks only that a value be on the line of its own field.
SHARED = ("(EngineCore pid=77) INFO 12-27 13:46:22 [model_runner.py:449] "
          "Model loading took 7.21 GiB memory and 88.70 seconds")
SWAPPED = {"model_load_memory": "88.70", "model_load_seconds": "7.21"}
DIFFERS = "value differs from what its capture regex reads on its line"


def test_the_source_check_alone_accepts_two_values_swapped_on_a_shared_line():
    """Why the reference check exists."""
    assert R.source_check(SWAPPED, SHARED, R.BOOT_SOURCES) == {}
    checked, problems = R.checked_fields(dict(SWAPPED), SHARED, list(SWAPPED), R.BOOT_SOURCES, {})
    assert problems == [] and checked == SWAPPED


def test_reference_check_refuses_two_values_swapped_on_a_shared_line():
    problems = R.reference_check(SWAPPED, SHARED, R.BOOT_SOURCES, R.BOOT_REFERENCE)
    assert problems == {"model_load_memory": DIFFERS, "model_load_seconds": DIFFERS}
    right = {"model_load_memory": "7.21 GiB", "model_load_seconds": 88.7}
    assert R.reference_check(right, SHARED, R.BOOT_SOURCES, R.BOOT_REFERENCE) == {}
    checked, problems = R.checked_fields(dict(SWAPPED), SHARED, list(SWAPPED), R.BOOT_SOURCES,
                                         R.BOOT_REFERENCE)
    assert checked == {"model_load_memory": None, "model_load_seconds": None}
    assert problems == ["model_load_memory: " + DIFFERS, "model_load_seconds: " + DIFFERS]


def test_reference_check_reads_a_value_written_differently_and_stays_silent_without_a_capture():
    """The mini may write a right value its own way (a number, a unit dropped);
    a line the regex does not know gives no verdict."""
    text = LOG + "\n(EngineCore pid=77) INFO torch version 2.9.0+cu128"
    values = {"version": "0.34.0", "kv_cache_tokens": 111542, "max_concurrency": "3.40"}
    assert R.reference_check(values, text, R.BOOT_SOURCES, R.BOOT_REFERENCE) == {
        "version": DIFFERS}                        # a truncated version is not the version
    values["version"] = "v2.9.0+cu128"              # the torch line is a version line too
    assert R.reference_check(values, text, R.BOOT_SOURCES, R.BOOT_REFERENCE) == {}
    flat = "INFO [model_runner.py:449] Model loading took 88 seconds flat"
    assert R.reference_check({"model_load_memory": "88"}, flat, R.BOOT_SOURCES, R.BOOT_REFERENCE) == {}


def test_same_as_reference_is_the_rule_the_bench_scores_with():
    assert R.same_as_reference("version", "v0.34.0rc1", "0.34.0rc1")
    assert not R.same_as_reference("version", "0.34.0rc1.dev2", "0.34.0rc1")
    assert R.same_as_reference("kv_cache_tokens", 111542, "111,542")
    assert R.same_as_reference("model_load_memory", "3.85 GiB memory", "3.85 GiB")
    assert not R.same_as_reference("model_load_seconds", "7.21", "88.70 seconds")
    assert not R.same_as_reference("init_engine_seconds", True, "7.59")
    # a capture that holds no number (a name, a path): compared as a string,
    # the reference check of a grain's string field could not work before
    assert R.same_as_reference("container", "voltron-harness", "voltron-harness")
    assert R.same_as_reference("organ", "alpha", "alpha")
    assert not R.same_as_reference("organ", "lane", "alpha")
    assert not R.same_as_reference("organ", None, "alpha")
    assert R.same_as_reference("path", "file2.py", "file2.py")
    assert not R.same_as_reference("path", "other2.py", "file2.py")
    assert not R.same_as_reference("commit", "xy12", "ab12")


# --- service client -----------------------------------------------------------
class FakeResponse:
    def __init__(self, status, payload):
        self.status = status
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_opener(*responses):
    responses, calls = list(responses), []

    def open_(request, timeout):
        calls.append(request)
        return responses.pop(0)

    return open_, calls


def test_facade_client_sends_the_caller_and_the_probe_only_when_asked():
    served = {"ok": True, "stage": "a", "answer": "{}", "detail": "", "turns": 1, "dt_s": 0.2}
    opener, calls = fake_opener(FakeResponse(200, served), FakeResponse(200, served))
    client = R.FacadeClient(opener=opener, caller="seat:test")
    out = client.task({"type": "numbers", "data": "12", "fields": ["n"]})
    assert out == {"status": 200, "latency_s": out["latency_s"], "ok": True, "stage": "a",
                   "answer": "{}", "detail": "", "turns": 1, "dt_s": 0.2}
    request = calls[0]
    assert request.full_url == R.DEFAULT_BASE + "/v1/task"
    assert request.get_header("X-voltron-caller") == "seat:test"
    assert request.get_header("X-voltron-probe") is None       # a real call is counted
    assert request.get_header("X-voltron-key") is None         # loopback: no key
    assert json.loads(request.data.decode("utf-8"))["type"] == "numbers"
    client.probe, client.key = True, "not-a-real-key"
    client.task({"type": "numbers", "data": "12", "fields": ["n"]})
    assert calls[1].get_header("X-voltron-probe") == "1"
    assert calls[1].get_header("X-voltron-key") == "not-a-real-key"


def test_facade_client_reports_an_http_error_and_an_unparsable_body():
    opener, _ = fake_opener(
        urllib.error.HTTPError("http://x/v1/task", 503, "Service Unavailable", None,
                               io.BytesIO(b'{"ok": false, "stage": "engine-down", "detail": "down"}')),
        FakeResponse(200, "not json at all"))
    client = R.FacadeClient(opener=opener)
    out = client.task({})
    assert (out["status"], out["ok"], out["stage"], out["detail"]) == (503, False, "engine-down", "down")
    out = client.task({})
    assert (out["status"], out["ok"], out["answer"]) == (200, None, None)


def test_counter_delta_subtracts_and_defaults_to_zero():
    before = {"prompt_tokens_total": 10.0, "requests_ok": 3.0}
    after = {"prompt_tokens_total": 25.5, "generation_tokens_total": 4.0, "requests_ok": 5.0}
    assert R.counter_delta(before, after) == {"prompt_tokens_total": 15.5,
                                              "generation_tokens_total": 4.0, "requests_ok": 2.0}


# --- the boot grain, end to end with a fake service ------------------------------
class FakeClient:
    metrics_url = None

    def __init__(self, answer, ok=True, status=200):
        self.answer, self.ok, self.status = answer, ok, status
        self.sent = None

    def task(self, task):
        self.sent = task
        return {"status": self.status, "latency_s": 0.01, "ok": self.ok, "stage": "a",
                "answer": self.answer, "detail": "" if self.ok else "plafond", "turns": 1, "dt_s": 0.01}


def test_read_boot_fields_sends_the_six_lines_once_under_the_stage_cap():
    client = FakeClient(json.dumps(ANSWER))
    out = R.read_boot_fields(client, LOG + "\n" + NOISE)
    assert out["exit"] == R.EXIT_OK and out["fields"] == ANSWER and out["problems"] == []
    assert out["lines"] == [1, 2, 3, 4, 5, 6]
    assert out["data_chars"] == len(LOG)                # NOISE is not sent
    assert out["mini_tokens"] is None                   # no metrics URL: nothing is invented
    sent = client.sent
    assert sent["type"] == "extract" and sent["max_stage"] == "b"
    assert sent["fields"] == R.BOOT_FIELDS and sent["data"] == LOG
    assert "{fields}" not in sent["instruction"] and "mets null" in sent["instruction"]
    assert "max_stage" not in R.boot_task(LOG, "chain")


def test_read_boot_fields_sets_a_wrong_line_value_to_null():
    """The value was on a noise line, which the script did not send: the mini
    invented it as far as the data goes. One problem, the field set to null."""
    client = FakeClient(json.dumps(dict(ANSWER, weights_load_seconds="12.3")))
    out = R.read_boot_fields(client, LOG + "\n" + NOISE)
    assert out["exit"] == R.EXIT_UNTRUSTED
    assert out["fields"]["weights_load_seconds"] is None
    assert out["fields"]["version"] == ANSWER["version"]
    assert out["problems"] == ["weights_load_seconds: not copied from the data"]


def test_read_boot_fields_sets_a_swapped_pair_on_a_shared_line_to_null():
    """The repro of review #1025: both values are copied and on the line of
    their field, only the capture regex of each field tells them apart."""
    swapped = dict(ANSWER, model_load_memory="46.084332", model_load_seconds="3.85")
    client = FakeClient(json.dumps(swapped))
    out = R.read_boot_fields(client, LOG)
    assert out["exit"] == R.EXIT_UNTRUSTED
    assert out["fields"]["model_load_memory"] is None and out["fields"]["model_load_seconds"] is None
    assert out["fields"]["version"] == ANSWER["version"]
    assert out["problems"] == ["model_load_memory: " + DIFFERS, "model_load_seconds: " + DIFFERS]


def test_read_boot_fields_reads_the_last_boot_and_numbers_the_lines_of_the_whole_log():
    earlier = "old version 0.33.0\nINFO Application startup complete\nnoise\n"
    client = FakeClient(json.dumps(ANSWER))
    out = R.read_boot_fields(client, earlier + LOG)
    assert out["lines"] == [4, 5, 6, 7, 8, 9]          # banner on line 4 of the log
    assert client.sent["data"] == LOG                   # the earlier boot is not sent


def test_checked_fields_nulls_a_value_that_fails_either_check():
    values = dict(ANSWER, weights_load_seconds="about 43 seconds",   # reformulated
                  graph_capture_memory=True, init_engine_seconds=["7.59"])
    checked, problems = R.checked_fields(values, LOG, R.BOOT_FIELDS, R.BOOT_SOURCES, R.BOOT_REFERENCE)
    assert checked["weights_load_seconds"] is None and checked["graph_capture_memory"] is None
    assert checked["init_engine_seconds"] is None and checked["version"] == ANSWER["version"]
    assert problems == ["weights_load_seconds: not copied from the data",
                        "graph_capture_memory: neither string, number nor null",
                        "init_engine_seconds: neither string, number nor null"]


def test_read_boot_fields_refuses_the_whole_filled_answer_on_a_text_without_source():
    client = FakeClient(json.dumps({f: "12.3" for f in R.BOOT_FIELDS}))
    out = R.read_boot_fields(client, NOISE)
    assert out["exit"] == R.EXIT_NOTHING and out["fields"] == {f: None for f in R.BOOT_FIELDS}
    assert client.sent is None                       # nothing to read: no call at all


def test_read_boot_fields_reports_a_refusal_and_an_http_error():
    out = R.read_boot_fields(FakeClient("", ok=False), LOG)
    assert out["exit"] == R.EXIT_UNTRUSTED and out["problems"] == ["refused by the service: plafond"]
    out = R.read_boot_fields(FakeClient("", status=503), LOG)
    assert out["exit"] == R.EXIT_SERVICE and out["problems"] == ["service answered HTTP 503"]


def test_read_boot_fields_reads_engine_counters_around_the_call(monkeypatch):
    readings = iter([{"prompt_tokens_total": 100.0, "generation_tokens_total": 1.0},
                     {"prompt_tokens_total": 765.0, "generation_tokens_total": 117.0}])
    monkeypatch.setattr(R, "engine_counters", lambda url: next(readings))
    client = FakeClient(json.dumps(ANSWER))
    client.metrics_url = "http://engine/metrics"
    out = R.read_boot_fields(client, LOG)
    assert out["exit"] == R.EXIT_OK
    assert out["mini_tokens"] == {"prompt_tokens_total": 665.0, "generation_tokens_total": 116.0}


# --- CLI ---------------------------------------------------------------------------
def _log_file(text):
    handle, path = tempfile.mkstemp(suffix=".log")
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def test_cli_narrow_prints_the_source_lines_with_their_numbers(capsys):
    path = _log_file(LOG + "\n" + NOISE)
    try:
        assert R.main(["narrow", "--log", path]) == 0
        lines = capsys.readouterr().out.splitlines()
        assert [int(l.split("\t", 1)[0]) for l in lines] == [1, 2, 3, 4, 5, 6]
        assert R.main(["narrow", "--log", path, "--pattern", "client.py"]) == 0
        assert capsys.readouterr().out.splitlines()[0].startswith("8\t")
        assert R.main(["narrow", "--log", path, "--pattern", "nothing-matches-this"]) == R.EXIT_NOTHING
    finally:
        os.remove(path)


def test_cli_boot_exits_3_when_nothing_to_read_and_1_when_the_service_is_down(capsys):
    path = _log_file(NOISE)
    try:
        assert R.main(["boot", "--log", path, "--metrics", "none"]) == R.EXIT_NOTHING
        out = json.loads(capsys.readouterr().out)
        assert out["exit"] == R.EXIT_NOTHING and out["problems"] == ["no source line in the text"]
    finally:
        os.remove(path)
    path = _log_file(LOG)
    try:
        # port 9 (discard) on loopback: refused at once, no service is involved
        code = R.main(["boot", "--log", path, "--base", "http://127.0.0.1:9", "--metrics", "none",
                       "--timeout", "5"])
        assert code == R.EXIT_SERVICE
        out = json.loads(capsys.readouterr().out)
        assert out["exit"] == R.EXIT_SERVICE and out["problems"]
    finally:
        os.remove(path)
