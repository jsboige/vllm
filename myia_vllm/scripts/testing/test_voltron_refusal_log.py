#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A turn the gate refuses leaves one `gate-refusal` line in the service log.

Measured on 28/12 (#624, c.8134050779): of 32 one-key `diff` probes, 8 answers
took a second turn or a second reader, and the cause of the first refusal was
written nowhere — the response keeps only the last `detail`. The service log
(stdout, `[HH:MM:SSZ] ...` like the access log) now carries one
`gate-refusal type=... stage=... turn=... motif=...` line per refused turn, on
both paths (task and classify), at every stage (a, b, c). The excerpt of the
refused draft derives from the caller's data: it is written only when the
service runs with VOLTRON_LOG_REFUSED_EXCERPT=1 (160 characters, one line).
The response, /v1/usage and the access log do not change.

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_refusal_log.py -v
Red proof: VOLTRON_SERVER_SRC=<server before the change, next to
real_task_bench.py> python -m pytest <this file> -v — 17 of the 18 fail there;
the one that passes is the guard (an accepted turn logs nothing).
"""
import json
import re
import sys
import tempfile
import urllib.error

from test_voltron_diff_truncated import engine
from test_voltron_duo import COORD, DUO, KEY, arm, always_fail, classify_task, extract_task, \
    load_module, static

A = {"pids_limit": None}
B = {"pids_limit": 512}
DIFF = {"type": "diff", "a": json.dumps(A), "b": json.dumps(B)}
# the gate's own "absent value" case (test_voltron_diff_period): the key is
# cited, the value of B is not
REFUSED = "pids_limit garde son ancienne valeur en A comme en B."
ACCEPTED = "pids_limit est null en A et vaut 512."
CUT = "We need to report: pids_limit null -> 512. So the answer should"
FORGED = '{"classe": "panne", "ligne_cle": "une ligne inventee de toutes pieces"}'


def server():
    return load_module(tempfile.mkdtemp(prefix="vrl_"))


def refusals(out):
    return [ln for ln in out.splitlines() if "gate-refusal " in ln]


def stage_turns(lines):
    return ["%s:%s" % (re.search(r"stage=(\w+)", ln).group(1), re.search(r"turn=(\d+)", ln).group(1))
            for ln in lines]


class Hub:
    """Fake `chat` for `diff`: the `diff` contract passes `require_stop` to the
    engine, which the router of test_voltron_duo does not take."""

    def __init__(self, mod, engine_script, duo_script, coord_script):
        mod.DUO_MODEL, mod.HUB_KEY, mod.chat = DUO, KEY, self
        self.scripts = {mod.ENGINE_MODEL: engine_script, DUO: duo_script, COORD: coord_script}
        self.n = {}

    def __call__(self, url, model, messages, max_tokens=400, timeout=120, api_key=None,
                 prefill=None, extra_body=None, user_agent=None, **_):
        self.n[model] = self.n.get(model, 0) + 1
        return self.scripts[model](self.n[model])


def down(_n):
    raise urllib.error.URLError("hub muet")


# --------------------------------------------------------- stage a, task path

def test_a_refused_first_turn_is_logged_with_its_reason(capsys, monkeypatch):
    monkeypatch.delenv("VOLTRON_LOG_REFUSED_EXCERPT", raising=False)
    mod = server()
    with engine(mod, (REFUSED, "stop"), (ACCEPTED, "stop")):
        res = mod.run_task(dict(DIFF))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is True and res["turns"] == 2, res
    assert len(lines) == 1, lines
    assert re.match(r"^\[\d\d:\d\d:\d\dZ\] gate-refusal type=diff stage=a turn=1 motif=", lines[0]), \
        lines[0]
    assert "clés non citées ou valeurs absentes" in lines[0] and "pids_limit" in lines[0], lines[0]
    assert "extrait=" not in lines[0], "the refused draft is written only on opt-in"


def test_an_accepted_first_turn_logs_nothing(capsys):
    mod = server()
    with engine(mod, (ACCEPTED, "stop")):
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is True and res["turns"] == 1, res
    assert refusals(capsys.readouterr().out) == []


def test_every_refused_round_of_phase_a_is_logged(capsys):
    mod = server()
    with engine(mod, (REFUSED, "stop")) as bodies:
        res = mod.run_task(dict(DIFF, max_stage="a"))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "a" and res["turns"] == 3, res
    assert len(bodies) == 1 + mod.MAX_REPAIR_ROUNDS
    assert stage_turns(lines) == ["a:1", "a:2", "a:3"], lines
    assert all("type=diff " in ln for ln in lines), lines


def test_a_cut_answer_is_logged_with_the_cut_reason(capsys):
    """A cut answer never reaches the gate: its reason is the cut itself."""
    mod = server()
    with engine(mod, (CUT, "length")):
        res = mod.run_task(dict(DIFF, max_stage="a"))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["turns"] == 3, res
    assert stage_turns(lines) == ["a:1", "a:2", "a:3"], lines
    assert all("réponse coupée à la limite de" in ln for ln in lines), lines


# ------------------------------------------------------- stages b and c, diff

def test_the_second_reader_refusal_is_logged_at_stage_b(capsys):
    mod = server()
    hub = Hub(mod, lambda n: REFUSED, lambda n: "le second lecteur ne cite aucune valeur",
              lambda n: ACCEPTED)
    res = mod.run_task(dict(DIFF, max_stage="b"))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "b" and res["turns"] == 4, res
    assert hub.n == {mod.ENGINE_MODEL: 3, DUO: 1}, hub.n
    assert stage_turns(lines) == ["a:1", "a:2", "a:3", "b:4"], lines
    assert lines[-1].startswith(re.match(r"^\[[^\]]+\] ", lines[-1]).group(0)
                                + "gate-refusal type=diff stage=b turn=4 motif="), lines[-1]
    assert "clés non citées ou valeurs absentes" in lines[-1], lines[-1]


def test_the_coordinator_refusal_is_logged_at_stage_c(capsys):
    mod = server()
    hub = Hub(mod, lambda n: REFUSED, lambda n: "le second lecteur ne cite aucune valeur",
              lambda n: "le coordinateur non plus")
    res = mod.run_task(dict(DIFF))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "c" and res["turns"] == 5, res
    assert hub.n == {mod.ENGINE_MODEL: 3, DUO: 1, COORD: 1}, hub.n
    assert stage_turns(lines) == ["a:1", "a:2", "a:3", "b:4", "c:5"], lines
    assert "type=diff stage=c turn=5 motif=" in lines[-1], lines[-1]


# ----------------------------------------------- stages b and c, a reader that fails

def test_a_second_reader_that_fails_to_answer_is_logged_at_stage_b(capsys):
    mod = server()
    arm(mod, always_fail, static(urllib.error.URLError("hub muet")), static("{}"))
    res = mod.run_task(dict(extract_task(), max_stage="b"))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "b" and res["turns"] == 4, res
    assert stage_turns(lines) == ["a:1", "a:2", "a:3", "b:4"], lines
    assert "type=extract stage=b turn=4 motif=" in lines[-1], lines[-1]
    assert "appel hub échoué" in lines[-1], lines[-1]


def test_a_coordinator_that_fails_to_answer_is_logged_at_stage_c(capsys):
    mod = server()
    arm(mod, always_fail, static("aucun JSON ici"), static(urllib.error.URLError("hub muet")))
    res = mod.run_task(extract_task())
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "c" and res["turns"] == 5, res
    assert stage_turns(lines) == ["a:1", "a:2", "a:3", "b:4", "c:5"], lines
    assert "type=extract stage=c turn=5 motif=" in lines[-1], lines[-1]
    assert "coordinateur hub échoué" in lines[-1], lines[-1]


# ------------------------------------------------------------ the classify path

def test_every_refused_classify_turn_is_logged(capsys):
    mod = server()
    arm(mod, always_fail, static("{}"), static("{}"))
    res = mod.run_task(classify_task(max_stage="a"))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "a" and res["turns"] == 4, res
    assert stage_turns(lines) == ["a:2", "a:3", "a:4"], lines
    assert all(ln.split("] ", 1)[1].startswith("gate-refusal type=classify stage=a ") for ln in lines), \
        lines


def test_a_forged_line_of_the_second_reader_is_logged_at_stage_b(capsys):
    mod = server()
    arm(mod, always_fail, static(FORGED), static("{}"))
    res = mod.run_task(classify_task())
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is False and res["stage"] == "c" and res["turns"] == 6, res
    assert stage_turns(lines) == ["a:2", "a:3", "a:4", "b:5", "c:6"], lines
    assert "type=classify stage=b turn=5 motif=" in lines[3], lines[3]
    assert "ligne_cle introuvable" in lines[3], lines[3]
    assert "type=classify stage=c turn=6 motif=" in lines[4], lines[4]


def test_a_classify_accepted_by_the_second_reader_logs_no_stage_c(capsys):
    mod = server()
    arm(mod, always_fail, static('{"classe": "panne", "ligne_cle": "FileNotFoundError: le disque est plein"}'),
        static("{}"))
    res = mod.run_task(classify_task())
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is True and res["stage"] == "b", res
    assert stage_turns(lines) == ["a:2", "a:3", "a:4"], lines


# ----------------------------------------------------------- the refused draft

def test_the_refused_draft_is_written_on_opt_in(capsys, monkeypatch):
    monkeypatch.setenv("VOLTRON_LOG_REFUSED_EXCERPT", "1")
    mod = server()
    with engine(mod, (REFUSED, "stop"), (ACCEPTED, "stop")):
        res = mod.run_task(dict(DIFF))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is True and res["turns"] == 2, res
    assert len(lines) == 1 and lines[0].endswith("extrait=" + repr(REFUSED)), lines


def test_the_refused_draft_stays_out_of_the_log_on_opt_out(capsys, monkeypatch):
    monkeypatch.setenv("VOLTRON_LOG_REFUSED_EXCERPT", "0")
    mod = server()
    with engine(mod, (REFUSED, "stop"), (ACCEPTED, "stop")):
        mod.run_task(dict(DIFF))
    lines = refusals(capsys.readouterr().out)
    assert len(lines) == 1 and "extrait=" not in lines[0], lines


def test_the_excerpt_is_one_flat_line_of_at_most_160_characters(capsys, monkeypatch):
    monkeypatch.setenv("VOLTRON_LOG_REFUSED_EXCERPT", "1")
    mod = server()
    long_refusal = "pids_limit\n\n" + "mot " * 120      # 480 characters over two lines
    with engine(mod, (long_refusal, "stop"), (ACCEPTED, "stop")):
        res = mod.run_task(dict(DIFF))
    lines = refusals(capsys.readouterr().out)
    assert res["ok"] is True and res["turns"] == 2, res
    (line,) = lines
    excerpt = line.split("extrait=", 1)[1]
    assert len(excerpt) == 160 + 2 and excerpt.startswith("'pids_limit mot"), excerpt
    assert "\n" not in excerpt and "\r" not in excerpt, excerpt


def test_the_reason_is_bounded_to_200_characters(capsys):
    mod = server()
    Hub(mod, lambda n: REFUSED, down, lambda n: ACCEPTED)
    mod.run_task(dict(DIFF, max_stage="b"))
    (line,) = [ln for ln in refusals(capsys.readouterr().out) if "stage=b" in ln]
    motif = line.split("motif=", 1)[1]
    assert len(motif) <= 200 + 2, line


# ------------------------------------------------------------- the helper itself

def test_the_helper_bounds_its_two_fields(capsys, monkeypatch):
    monkeypatch.setenv("VOLTRON_LOG_REFUSED_EXCERPT", "1")
    mod = server()
    mod._log_gate_refusal("diff", "b", 4, "x" * 500, "y" * 500)
    (line,) = refusals(capsys.readouterr().out)
    assert " motif=" + repr("x" * 200) + " extrait=" + repr("y" * 160) in line, line


def test_a_refusal_without_a_reason_writes_nothing(capsys, monkeypatch):
    monkeypatch.setenv("VOLTRON_LOG_REFUSED_EXCERPT", "1")
    mod = server()
    mod._log_gate_refusal("diff", "a", 1, "", "brouillon")
    assert refusals(capsys.readouterr().out) == []


def test_a_log_line_that_cannot_be_written_raises_nothing(monkeypatch):
    """The log is an observer: a closed stdout must not fail the task."""
    mod = server()

    class Closed:
        def write(self, _text):
            raise OSError("stdout fermé")

        def flush(self):
            pass

    monkeypatch.setattr(sys, "stdout", Closed())
    mod._log_gate_refusal("diff", "a", 1, "refusé", "brouillon")
