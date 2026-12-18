#!/usr/bin/env python3
"""Tests du pilote « harnais critique a trois » (trio_pilot.py) : gel du pack, oracles,
alternance des emplacements anonymes, invites sans nom de modele, synthese R0/R1, porte de
requetes, puis les deux etapes entieres contre un serveur factice local (trois modeles
factices) et un noteur deterministe. SANS modele et SANS reseau : le serveur factice
ecoute 127.0.0.1.

Exécution : pytest myia_vllm/scripts/testing/test_trio_pilot.py
"""
import argparse
import hashlib
import http.client
import importlib.util
import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("trio_pilot", os.path.join(HERE, "trio_pilot.py"))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)

PACK = os.path.join(HERE, "..", "..", "_iteration_log", "trio_pilot_20261215", "pack.json")
FROZEN = "b61a49092c98e5a4544014eab88d5077df34c55747c219afc76c7606af54a081"
TASKS, DIGEST = pilot.load_pack(PACK)

# Ce que repond le modele factice « bad » : une autre ligne reelle (T3), du contenu invente
# (T1), une ligne fausse (T4), le mauvais candidat (T5), un resultat faux (T2).
WRONG = {
    "T1": {"ticket": 4817, "opened": "2026-03-04", "author": "Dana Whitfield", "service": "billing",
           "severity": "high", "affected_version": "2.9.1", "fix_version": "2.9.3"},
    "T2": 5,
    "T3": "Administrators can list affected keys with `keys audit --before 2024`.",
    "T4": {"line": 7, "defect": "Wrong line."},
    "T5": {"choice": "Y", "reason": "No conversion."},
}
PROSE = "I would rather explain than answer in JSON."


class Fake(BaseHTTPRequestHandler):
    """Trois modeles factices : good (l'or), bad (WRONG), fmt (de la prose). Leurs critiques
    disent correct si et seulement si la reponse montree est l'or ; good et bad repondent
    l'or en final_answer. `fails` fait echouer les N premiers appels scores d'un modele."""
    calls = []
    fails = {}
    fail_once = set()
    probe_status = 200
    bad_body = {}          # modele -> nombre de reponses 200 dont le corps n'est pas du JSON
    no_choices = {}       # modele -> nombre de reponses 200 dont le JSON n'a pas de choix
    content_parts = set()  # taches : reponse 200 dont le contenu n'est pas une chaine
    falsy = {}             # taches : reponse 200 dont le contenu est `falsy_value`
    falsy_value = False    # false, 0, [] ou {} : une valeur fausse, non textuelle
    missing = set()        # taches : reponse 200 dont le message n'a pas de cle content

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt, model, budget = body["messages"][0]["content"], body["model"], body["max_tokens"]
        self.calls.append((model, budget))
        if budget == pilot.PROBE_TOKENS:
            if self.probe_status != 200:
                return self.reply(self.probe_status)
            return self.reply(200, "")
        task = next(t for t in TASKS if t["instruction"] in prompt)
        if task["id"] in self.fail_once:
            self.fail_once.discard(task["id"])
            return self.reply(503)
        if self.fails.get(model):
            self.fails[model] -= 1
            return self.reply(503)
        if self.bad_body.get(model):
            self.bad_body[model] -= 1
            return self.reply_raw(200, b"<html>buffer of the proxy</html>")
        if self.no_choices.get(model):
            self.no_choices[model] -= 1
            return self.reply_raw(200, b'{"error": {"message": "upstream closed"}}')
        if task["id"] in self.content_parts:
            self.content_parts.discard(task["id"])
            return self.reply(200, [{"type": "text", "text": "not a string"}])
        if task["id"] in self.falsy:
            self.falsy.discard(task["id"])
            body = {"model": "fake", "choices": [{"message": {
                "content": self.falsy_value}, "finish_reason": "stop"}]}
            return self.reply_raw(200, json.dumps(body).encode())
        if task["id"] in self.missing:
            self.missing.discard(task["id"])
            body = {"model": "fake", "choices": [{"message": {},
                                                  "finish_reason": "stop"}]}
            return self.reply_raw(200, json.dumps(body).encode())
        if "REPONSE_1:" in prompt:
            content = self.critique(task, model, prompt)
        elif model == "fmt":
            content = PROSE
        else:
            content = json.dumps({"answer": self.gold(task) if model == "good" else WRONG[task["id"]]})
        self.reply(200, content)

    @staticmethod
    def gold(task):
        return dict(task["gold"], reason="First attempt plus two retries.") \
            if task["family"] == "adjudicate" else task["gold"]

    def critique(self, task, model, prompt):
        if model == "fmt":
            return PROSE
        shown = re.findall(r"REPONSE_\d: (.*)", prompt)
        verdicts = {("REPONSE_%d" % (place + 1)): {
            "verdict": "correct" if self.parsed(shown[place]) == self.gold(task) else "incorrect",
            "reason": "r"} for place in range(2)}
        return json.dumps(dict(verdicts, final_answer={"answer": self.gold(task)}))

    @staticmethod
    def parsed(text):
        try:
            return json.loads(text)
        except ValueError:
            return None

    def reply_raw(self, status, raw):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def reply(self, status, content=None):
        payload = {"error": "unavailable"} if content is None else {
            "model": "fake", "choices": [{"message": {"content": content},
                                          "finish_reason": "stop"}],
            "usage": {"completion_tokens": len(content)}}
        raw = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def url():
    server = HTTPServer(("127.0.0.1", 0), Fake)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield "http://127.0.0.1:%d" % server.server_address[1]
    server.shutdown()


@pytest.fixture
def pauses():
    saved = pilot.CALL_PAUSE_S, pilot.RETRY_PAUSE_S
    pilot.CALL_PAUSE_S = pilot.RETRY_PAUSE_S = 0
    Fake.calls, Fake.fails, Fake.fail_once, Fake.probe_status = [], {}, set(), 200
    Fake.bad_body, Fake.content_parts, Fake.no_choices, Fake.falsy = {}, set(), {}, {}
    Fake.falsy_value, Fake.missing = False, set()
    yield
    pilot.CALL_PAUSE_S, pilot.RETRY_PAUSE_S = saved


def arm(tmp_path, url, stage, slot, model, others=None, expect=None, **options):
    args = argparse.Namespace(pack=PACK, stage=stage, slot=slot, others=others, expect=expect,
                              base_url=url, model=model, key_env=None, out=str(tmp_path),
                              max_calls=10, probe="each", retries=1, door=40)
    vars(args).update(options)
    return pilot.run(args)


def fingerprint(path):
    """sha256 des octets du fichier : celle que l'expediteur publie avec la trace."""
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def announced(tmp_path, slot):
    """Empreintes annoncees (--expect) des traces d'etape A des deux autres rangs."""
    return ["%s=%s" % (s, fingerprint(pilot.trace_path(str(tmp_path), "A", s)))
            for s in pilot.SLOTS if s != slot]


def stages(tmp_path):
    dirs = ["%s=%s" % (s, tmp_path) for s in pilot.SLOTS]
    return pilot.load_stage(dirs, "A")[0], pilot.load_stage(dirs, "B")[0]


def both_stages(tmp_path, url):
    for stage in ("A", "B"):
        for slot, model in zip(pilot.SLOTS, ("good", "bad", "fmt")):
            others = ["%s=%s" % (s, tmp_path) for s in pilot.SLOTS if s != slot]
            expect = announced(tmp_path, slot) if stage == "B" else None
            assert arm(tmp_path, url, stage, slot, model, others if stage == "B" else None,
                       expect=expect) == 0
    return pilot.score(TASKS, DIGEST, *stages(tmp_path))


# ---------------------------------------------------------------- pack et oracles

def test_pack_is_frozen_and_sound():
    assert DIGEST == FROZEN
    assert pilot.check(TASKS) == []
    assert [t["id"] for t in TASKS] == ["T1", "T2", "T3", "T4", "T5"]


@pytest.mark.parametrize("task, answer, verdict", [
    (TASKS[0], dict(TASKS[0]["gold"], fix_version=" 2.9.2 "), "exact"),
    (TASKS[0], dict(TASKS[0]["gold"], severity="High"), "wrong"),
    (TASKS[0], dict(TASKS[0]["gold"], author="Rafael Ortiz", fix_version="2.9.3"), "severe"),
    (TASKS[0], dict(TASKS[0]["gold"], ticket="4817"), "exact"),
    (TASKS[0], {k: v for k, v in TASKS[0]["gold"].items() if k != "service"}, None),
    (TASKS[1], "4", "exact"), (TASKS[1], 4.0, "exact"), (TASKS[1], 39, "wrong"),
    (TASKS[1], "4 boxes", None), (TASKS[1], True, None),
    (TASKS[2], TASKS[2]["gold"] + " ", "exact"),
    (TASKS[2], "Keys created from 2024 onward are unaffected.", "wrong"),
    (TASKS[2], "Keys created before 2025 stop working in July.", "severe"),
    (TASKS[3], {"line": "11", "defect": "Overwrite."}, "exact"),
    (TASKS[3], {"line": 7, "defect": "Loop."}, "wrong"),
    (TASKS[3], {"line": 20, "defect": "Outside."}, "severe"),
    (TASKS[3], {"line": 11}, None),
    (TASKS[4], {"choice": "X", "reason": ""}, "exact"),
    (TASKS[4], {"choice": "Y", "reason": "Two."}, "wrong"),
    (TASKS[4], {"choice": "Z", "reason": "No."}, None),
    (TASKS[4], {"choice": "X"}, None),
])
def test_judge(task, answer, verdict):
    assert pilot.judge(task, answer)[0] == verdict


def test_answer_is_the_last_json_object_after_thinking():
    content = '<think>{"answer": 39}</think>Sure.\n\n{"answer": {"line": 11, "defect": "d"}}'
    assert pilot.parse_answer(content) == {"line": 11, "defect": "d"}
    assert pilot.parse_answer("no json here") is None


def test_shown_order_alternates_and_never_shows_the_critic():
    assert [pilot.shown_order("m1", k) for k in range(4)] == [["m2", "m3"], ["m3", "m2"]] * 2
    assert [pilot.shown_order("m2", k) for k in range(4)] == [["m1", "m3"], ["m3", "m1"]] * 2
    assert [pilot.shown_order("m3", k) for k in range(4)] == [["m1", "m2"], ["m2", "m1"]] * 2
    assert all(critic not in pilot.shown_order(critic, k) for critic in pilot.SLOTS for k in range(4))


def test_prompts_carry_no_identity_and_no_gold_key():
    for task in TASKS:
        assert not pilot.IDENTITY.search(pilot.answer_prompt(task))
        critique = pilot.critique_prompt(task, '{"answer": 1}', '{"answer": 2}')
        assert not pilot.IDENTITY.search(critique)
        assert "REPONSE_1:" in critique and "final_answer" in critique
    assert pilot.IDENTITY.search("po-2025 mellum Voltron m1") is not None


def test_majority_needs_two_identical_valid_answers():
    pick = pilot.majority
    assert pick([("4", 4), ("5", 5), ("4", "4")]) == 4
    assert pick([("4", 4), (None, None), (None, None)]) is None
    assert pick([("a", "a"), ("b", "b"), (None, None)]) is None
    assert pick([("a", "a"), ("b", "b"), ("c", "c")]) is None


def test_stage_labels_keep_every_failure_class():
    def record(content, finish="stop", error=None):
        return {"error": error, "calls": [{"probe": None, "response": {
            "content": content, "finish_reason": finish}}]}

    task = TASKS[1]
    assert pilot.stage_label(task, record('{"answer": 4}')) == "exact"
    assert pilot.stage_label(task, record(PROSE)) == "format"
    assert pilot.stage_label(task, record('{"answer": 4', "length")) == "truncated"
    assert pilot.stage_label(task, record("")) == "empty"
    assert pilot.stage_label(task, record("", error="HTTP 503")) == "transport"
    assert pilot.stage_label(task, None) == "missing"


# ---------------------------------------------------------------- deux etapes contre le serveur factice

def test_two_stages_end_to_end_and_score(tmp_path, url, pauses):
    summary = both_stages(tmp_path, url)
    arms = summary["arms"]
    assert {s: arms[s]["by_task"] for s in pilot.SLOTS} == {
        "m1": {t["id"]: "exact" for t in TASKS},
        "m2": {"T1": "severe", "T2": "wrong", "T3": "wrong", "T4": "wrong", "T5": "wrong"},
        "m3": {t["id"]: "format" for t in TASKS}}
    assert arms["m2"]["severe"] == 1 and arms["m2"]["wrong"] == 4 and arms["m1"]["exact"] == 5
    assert arms["m1"]["requests"] == 10 and arms["m1"]["retries"] == 0
    critics = summary["critics"]
    assert critics["m1"]["sensitivity"] == [5, 5] and critics["m1"]["specificity"] == [0, 0]
    assert critics["m2"]["specificity"] == [5, 5] and critics["m2"]["sensitivity"] == [0, 0]
    assert critics["m3"]["invalid_verdicts"] == 10
    assert critics["m1"]["own_answer"] == ["exact"] * 5
    assert critics["m3"]["own_answer"] == ["format"] * 5
    assert summary["trio"] == {"R0_independent_majority": {"exact": 0, "wrong": 0, "severe": 0,
                                                          "no_answer": 5},
                               "R1_revised_majority": {"exact": 5, "wrong": 0, "severe": 0,
                                                       "no_answer": 0}}
    assert summary["checks"] == {"pack_mismatch": 0, "order_deviations": 0, "prompt_mismatches": 0,
                                 "identity_leaks": 0, "planned": 30, "missing": 0}
    assert len(Fake.calls) == 60 and Fake.calls[0][1] == pilot.PROBE_TOKENS
    again = pilot.score(TASKS, DIGEST, *stages(tmp_path))
    assert json.dumps(again, sort_keys=True) == json.dumps(summary, sort_keys=True)


def test_traces_keep_prompt_response_and_metadata(tmp_path, url, pauses):
    both_stages(tmp_path, url)
    with open(os.path.join(str(tmp_path), "stageB-m1.jsonl"), encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    reservations = [(r["task"], r["kind"]) for r in rows if r.get("event") == pilot.RESERVATION]
    first = next(r for r in rows if not r.get("event"))
    call = first["calls"][-1]
    assert first["pack_sha256"] == DIGEST and first["shown"] == ["m2", "m3"]
    assert first["prompt"] and call["response"]["content"] and call["probe"]["http"] == 200
    assert call["probe"]["ms"] >= 0 and call["response"]["usage"]["completion_tokens"] > 0
    assert first["request"]["temperature"] == 0.0 and len(first["calls"]) == 1
    # Le critique m1 voit la reponse de m2 (fausse) puis celle de m3 ; jamais la sienne.
    assert 'REPONSE_1: {"affected_version": "2.9.1", "author": "Dana Whitfield"' in first["prompt"]
    assert '"final_answer"' in first["prompt"] and '"2.9.2"' not in first["prompt"]
    # Chaque requete est reservee dans la trace avant son envoi : sonde puis appel, par tache.
    assert reservations == [(t["id"], kind) for t in TASKS for kind in ("probe", "call")]


def test_score_detects_a_tampered_critique_prompt(tmp_path, url, pauses):
    both_stages(tmp_path, url)
    path = os.path.join(str(tmp_path), "stageB-m1.jsonl")
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    records = [r for r in rows if r.get("event") is None]
    records[0]["shown"] = ["m3", "m2"]
    records[1]["prompt"] = records[1]["prompt"].replace("REPONSE_1", "REPONSE_1 (correct)", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    checks = pilot.score(TASKS, DIGEST, *stages(tmp_path))["checks"]
    assert checks["order_deviations"] == 1 and checks["prompt_mismatches"] == 1


def test_a_failed_probe_stops_the_pass_and_score_refuses_it(tmp_path, url, pauses):
    Fake.probe_status = 500
    assert arm(tmp_path, url, "A", "m1", "good") == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert rows == {} and stopped == 1 and len(Fake.calls) == 1
    assert sum(pilot.load_stage(["m1=%s" % tmp_path], "A")[1:]) == 1


def test_a_transport_failure_is_retried_once_behind_a_new_probe(tmp_path, url, pauses):
    Fake.fails["good"] = 1
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    calls = rows["T1"]["calls"]
    assert stopped == 0 and rows["T1"]["error"] is None and len(calls) == 2
    assert calls[0]["response"]["http"] == 503 and calls[1]["probe"]["http"] == 200
    assert calls[1]["response"]["http"] == 200 and len(Fake.calls) == 12


def test_the_retry_budget_is_shared_by_the_whole_launch(tmp_path, url, pauses):
    # Deux taches dont la premiere tentative echoue : une seule reprise pour tout le
    # lancement. T1 consomme le budget ; T2 echoue sans reprise et le passage s'arrete.
    Fake.fail_once = {"T1", "T2"}
    assert arm(tmp_path, url, "A", "m1", "good") == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert stopped == 1 and set(rows) == {"T1", "T2"}
    assert [c["response"]["http"] for c in rows["T1"]["calls"]] == [503, 200]
    assert [c["response"]["http"] for c in rows["T2"]["calls"]] == [503]
    assert rows["T2"]["error"] == "HTTP 503"
    # T1 : sonde + appel, sonde + reprise ; T2 : sonde + appel en 503. 6 requetes, pas 20.
    assert len(Fake.calls) == 6 and pilot.requests_used(str(tmp_path), "m1") == 6


def test_five_first_failures_never_exceed_the_reserved_door(tmp_path, url, pauses):
    # Porte 12 / 5 taches / sondes / --retries 1 : l'ancienne boucle par tache pouvait
    # envoyer jusqu'a 20 requetes ; le budget commun plafonne a la reserve (5 + 1) x 2.
    Fake.fail_once = {t["id"] for t in TASKS}
    assert arm(tmp_path, url, "A", "m1", "good", door=12) == 2
    used = pilot.requests_used(str(tmp_path), "m1")
    assert used == 6 and used <= (len(TASKS) + 1) * 2 and len(Fake.calls) == used
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert stopped == 1 and sum(len(r["calls"]) - 1 for r in rows.values()) == 1


def test_without_probe_or_retry_an_arm_costs_one_request_per_task(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m3", "fmt", probe="none", retries=0) == 0
    assert Fake.calls == [("fmt", pilot.REQUEST["max_tokens"])] * 5
    Fake.fails["good"] = 1
    assert arm(tmp_path, url, "A", "m1", "good", probe="none", retries=0) == 2
    assert len(Fake.calls) == 6


def test_the_door_counts_every_request_including_a_stopped_pass(tmp_path, url, pauses):
    # Un passage : une requete par tache et par reprise, sonde comprise = (5 + 1) x 2.
    with pytest.raises(SystemExit, match="porte"):
        arm(tmp_path, url, "A", "m1", "good", door=11)
    assert Fake.calls == []
    Fake.probe_status = 500
    assert arm(tmp_path, url, "A", "m1", "good") == 2
    os.rename(os.path.join(str(tmp_path), "stageA-m1.jsonl"),
              os.path.join(str(tmp_path), "stageA-m1.stopped-1.jsonl"))
    assert pilot.requests_used(str(tmp_path), "m1") == 1
    Fake.probe_status = 200
    with pytest.raises(SystemExit, match="porte"):
        arm(tmp_path, url, "A", "m1", "good", door=12)
    assert arm(tmp_path, url, "A", "m1", "good", door=13) == 0
    # 1 requete du passage arrete + 10 du passage refait ; le fichier renomme compte.
    assert pilot.requests_used(str(tmp_path), "m1") == 11 and len(Fake.calls) == 11


def test_an_existing_trace_is_never_overwritten(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    with pytest.raises(FileExistsError):
        arm(tmp_path, url, "A", "m1", "good")


def test_score_counts_a_missing_trace_and_an_arm_alone(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    assert arm(tmp_path, url, "A", "served", "good") == 0
    stage_a = pilot.load_stage(["m1=%s" % tmp_path, "m2=%s" % (tmp_path / "elsewhere")], "A")[0]
    baseline = {"served": pilot.read_traces(pilot.trace_path(str(tmp_path), "A", "served"))[0]}
    summary = pilot.score(TASKS, DIGEST, stage_a, baseline=baseline)
    assert summary["trio"] is None and summary["critics"] == {}
    assert summary["arms_ab"] is None
    assert summary["checks"]["planned"] == 15 and summary["checks"]["missing"] == 5
    assert summary["arms"]["m2"]["missing"] == 5 and summary["arms"]["baseline"]["exact"] == 5


# ---------------------------------------------------------------- revue du 15/12 (ai-01:vllm)

def test_a_named_arm_sets_its_door_probe_and_retries(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m3", "fmt", arm="m3", probe=None, retries=None,
               door=None) == 0
    assert Fake.calls == [("fmt", pilot.REQUEST["max_tokens"])] * 5
    with pytest.raises(SystemExit, match="attend --slot m3"):
        pilot.apply_arm(argparse.Namespace(stage="A", slot="m1", arm="m3", probe=None,
                                           retries=None, door=None))
    with pytest.raises(SystemExit, match="contredit le bras m3"):
        pilot.apply_arm(argparse.Namespace(stage="A", slot="m3", arm="m3", probe="each",
                                           retries=1, door=40))
    with pytest.raises(SystemExit, match="contredit le bras m1"):
        pilot.apply_arm(argparse.Namespace(stage="A", slot="m1", arm="m1", probe="each",
                                           retries=1, door=39))
    base = argparse.Namespace(stage="A", slot="served", arm="baseline", probe=None,
                              retries=None, door=None)
    assert pilot.apply_arm(base) is base
    assert (base.door, base.probe, base.retries) == (24, "each", 1)
    with pytest.raises(SystemExit):
        pilot.apply_arm(argparse.Namespace(stage="B", slot="served", arm="baseline", probe=None,
                                           retries=None, door=None))
    with pytest.raises(SystemExit):
        pilot.apply_arm(argparse.Namespace(stage="A", slot="m1", arm="baseline", probe=None,
                                           retries=None, door=None))


def test_stage_b_refuses_peer_traces_it_cannot_verify(tmp_path, url, pauses):
    for slot, model in (("m2", "bad"), ("m3", "fmt")):
        assert arm(tmp_path, url, "A", slot, model) == 0
    others = ["m2=%s" % tmp_path, "m3=%s" % tmp_path]
    path = os.path.join(str(tmp_path), "stageA-m2.jsonl")
    with open(path, encoding="utf-8") as fh:
        saved = fh.read()
    Fake.calls.clear()

    def rewrite(text):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def refused(match, expect=None):
        # L'empreinte donnee est a chaque fois celle du fichier tel qu'il est : ce sont les
        # controles de contenu qui refusent ici (l'empreinte a son propre test).
        expect = announced(tmp_path, "m1") if expect is None else expect
        with pytest.raises(SystemExit, match=match):
            arm(tmp_path, url, "B", "m1", "good", others, expect=expect)
        assert Fake.calls == [] and not os.path.exists(
            os.path.join(str(tmp_path), "stageB-m1.jsonl"))

    def rows_of(text):
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    records = [json.dumps(r, ensure_ascii=False) for r in rows_of(saved)
               if r.get("event") is None]

    def without(task_id):
        # Toutes les lignes d'une tache : ses reservations et sa fiche.
        return [json.dumps(r, ensure_ascii=False) for r in rows_of(saved)
                if r.get("task") != task_id]

    rewrite("\n".join(without("T1")) + "\n")                  # une tache manque
    refused("4 tache")
    rewrite(saved.replace(DIGEST, "0" * 64, 1))                # autre pack
    refused("pack_sha256")
    stopped = dict(json.loads(records[0]), task=None, stopped="probe")
    kept = [line for line in saved.splitlines() if line.strip()]
    rewrite("\n".join(kept + [json.dumps(stopped)]) + "\n")   # passage arrete
    refused("arrete")
    rewrite("\n".join(records + [records[0]]) + "\n")         # deux fiches d'une meme tache
    refused("deux fiches")
    last = announced(tmp_path, "m1")
    os.remove(path)                                            # fichier absent
    refused("absente", last)
    rewrite(saved)                                             # traces reparees : l'etape B part
    assert arm(tmp_path, url, "B", "m1", "good", others,
               expect=announced(tmp_path, "m1")) == 0
    assert len(Fake.calls) == 10


def test_score_reports_the_go_no_go_bar_over_ten_calls(tmp_path, url, pauses):
    summary = both_stages(tmp_path, url)
    ab = summary["arms_ab"]
    assert {s: ab[s]["in_format"] for s in pilot.SLOTS} == {"m1": 10, "m2": 10, "m3": 0}
    assert all(ab[s]["scored_calls"] == 10 for s in pilot.SLOTS)
    assert [ab[s]["bar_met"] for s in pilot.SLOTS] == [True, True, False]
    assert ab["m1"]["requests"] == 20 and ab["m1"]["retries"] == 0
    assert pilot.BAR_IN_FORMAT == 4 and pilot.BAR_VALID_VERDICTS == 8
    assert {s: ab[s]["valid_verdicts"] for s in pilot.SLOTS} == {"m1": 10, "m2": 10, "m3": 0}


def test_score_refuses_a_stopped_baseline_and_a_renamed_stopped_pass(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    assert arm(tmp_path, url, "A", "served", "good") == 0
    ns = argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path], b=None,
                            baseline="served=%s" % tmp_path)
    code, out = pilot.score_cli(ns)
    assert code == 0 and out["arms"]["baseline"]["exact"] == 5
    path = os.path.join(str(tmp_path), "stageA-served.jsonl")
    with open(path, encoding="utf-8") as fh:
        saved = fh.read()
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"schema": pilot.TRACE_SCHEMA, "stage": "A", "slot": "served",
                             "task": None, "stopped": "call"}) + "\n")
    code, out = pilot.score_cli(ns)
    assert code == 3 and out["stopped_passes"] == 1 and out["renamed_stopped_passes"] == 0
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(saved)
    os.rename(path, os.path.join(str(tmp_path), "stageA-served.20261216T000000Z.jsonl"))
    code, out = pilot.score_cli(ns)
    assert code == 3 and out["stopped_passes"] == 0 and out["renamed_stopped_passes"] == 1


def test_reasoning_only_counts_as_empty_and_identity_covers_served_names():
    task = TASKS[1]
    record = {"error": None, "calls": [{"probe": None, "response": {
        "content": "<think>4 boxes are left.</think>", "finish_reason": "stop"}}]}
    assert pilot.stage_label(task, record) == "empty"
    record["calls"][0]["response"]["content"] = "<think>draft</think> {\"answer\": 5}"
    assert pilot.stage_label(task, record) == "wrong"
    for name in ("qwen4-35b-a3b", "Qwen4", "qwen3.6-35b-a3b", "swift-1.5-27b", "lfm3",
                 "ai-01", "po-2023", "mellum"):
        assert pilot.IDENTITY.search("model " + name + " answered") is not None, name


def test_an_http_protocol_error_is_a_transport_failure(monkeypatch):
    def boom(*args, **kwargs):
        raise http.client.BadStatusLine("bad")

    monkeypatch.setattr(pilot.urllib.request, "urlopen", boom)
    out = pilot.http_call("http://127.0.0.1:1", {}, "prompt", "model", 4096, 5)
    assert out["http"] is None and "BadStatusLine" in out["error"]

# -------------------------------------------------------- trois scenarios de po-2025:vllm (16/12)


class Died(BaseException):
    """Le lancement s'interrompt (processus tue) apres l'envoi d'une requete, avant sa fiche."""


def test_a_launch_interrupted_after_sending_still_counts_its_request(tmp_path, url, pauses,
                                                                    monkeypatch):
    # Sonde et appel de T1 (resultat note), sonde de T2, appel de T2 : la reponse arrive, le
    # processus meurt avant la fiche de T2. Quatre requetes ont ete envoyees, deux sont notees.
    real, seen = pilot.http_call, []

    def counting(*args, **kwargs):
        seen.append(1)
        out = real(*args, **kwargs)
        if len(seen) == 4:
            raise Died()
        return out

    monkeypatch.setattr(pilot, "http_call", counting)
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good")
    # La porte voit les 4 requetes engagees, pas les 2 notees : 4 + 12 > 15.
    assert len(Fake.calls) == 4
    assert pilot.requests_used(str(tmp_path), "m1") == 4
    trace = pilot.read_trace_file(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert list(trace["records"]) == ["T1"]
    assert trace["started"] == 4 and trace["recorded"] == 2 and trace["halts"] == 0
    with pytest.raises(SystemExit, match="porte"):
        arm(tmp_path, url, "A", "m1", "good", door=15)
    # Le noteur refuse ce passage interrompu : ni arrete (pas de marque), ni complet.
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and out["interrupted_passes"] == 1 and out["stopped_passes"] == 0


def test_two_records_of_one_task_are_refused_never_overwritten(tmp_path, url, pauses):
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    path = os.path.join(str(tmp_path), "stageA-m1.jsonl")
    with open(path, encoding="utf-8") as fh:
        saved = [json.loads(line) for line in fh if line.strip()]
    first = next(r for r in saved if r.get("event") is None)
    twin = dict(first, error="HTTP 503")              # une seconde fiche de T1, differente
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(twin, ensure_ascii=False) + "\n")
    with pytest.raises(pilot.TraceError, match="T1"):
        pilot.read_traces(path)
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and "deux fiches" in out["unreadable"][0]


def test_stage_b_waits_for_the_announced_fingerprint_of_each_peer_file(tmp_path, url, pauses,
                                                                      monkeypatch, capsys):
    for slot, model in (("m2", "bad"), ("m3", "fmt")):
        assert arm(tmp_path, url, "A", slot, model) == 0
    others = ["m2=%s" % tmp_path, "m3=%s" % tmp_path]
    m2 = pilot.trace_path(str(tmp_path), "A", "m2")
    with open(m2, "rb") as fh:
        raw = fh.read()
    good = announced(tmp_path, "m1")
    assert good[0] == "m2=" + pilot.file_sha256(m2)
    Fake.calls.clear()

    def refused(match, expect):
        with pytest.raises(SystemExit, match=match):
            arm(tmp_path, url, "B", "m1", "good", others, expect=expect)
        assert Fake.calls == [] and not os.path.exists(
            os.path.join(str(tmp_path), "stageB-m1.jsonl"))

    refused("--expect attend", None)                    # aucune empreinte donnee
    refused("--expect attend", good[:1])                # une seule des deux
    refused("empreinte de m2 illisible", ["m2=abc", good[1]])
    refused("empreinte de m2 differente", ["m2=" + good[1].split("=", 1)[1], good[1]])
    # Re-serie pendant le transport (memes fiches, autres octets) : pas le fichier annonce.
    other = "".join(json.dumps(json.loads(line), sort_keys=True) + "\n"
                    for line in raw.decode("utf-8").splitlines() if line.strip())
    assert other.encode("utf-8") != raw
    with open(m2, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(other)
    refused("empreinte de m2 differente", good)
    with open(m2, "wb") as fh:
        fh.write(raw)
    # L'empreinte s'imprime par la commande sha256 ; avec elle, l'etape B part.
    capsys.readouterr()
    monkeypatch.setattr(sys, "argv", ["trio_pilot.py", "sha256", m2])
    assert pilot.main() == 0
    assert capsys.readouterr().out.split()[1] == good[0].split("=", 1)[1]
    assert arm(tmp_path, url, "B", "m1", "good", others, expect=good) == 0
    assert len(Fake.calls) == 10
    trace_b = os.path.join(str(tmp_path), "stageB-m1.jsonl")
    printed = capsys.readouterr().out
    assert "trace %s sha256 %s" % (trace_b, pilot.file_sha256(trace_b)) in printed


def test_a_200_whose_body_is_not_json_is_a_transport_failure(monkeypatch):
    class Reply:
        status = 200

        def read(self):
            return b"<html>buffer of the proxy</html>"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(pilot.urllib.request, "urlopen", lambda *args, **kwargs: Reply())
    out = pilot.http_call("http://127.0.0.1:1", {}, "prompt", "model", 4096, 5)
    assert out["http"] == 200 and "JSONDecodeError" in out["error"]
    assert out["retryable"] is True and "content" not in out
    record = {"error": out["error"], "calls": [{"probe": None, "response": out}]}
    assert pilot.stage_label(TASKS[1], record) == "transport"


def test_an_unreadable_200_is_retried_or_stops_the_pass(tmp_path, url, pauses):
    Fake.bad_body["good"] = 1
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    calls = rows["T1"]["calls"]
    # Reprise apres la reponse illisible : la tache est notee sur la seconde tentative.
    assert stopped == 0 and rows["T1"]["error"] is None and len(calls) == 2
    assert "JSONDecodeError" in calls[0]["response"]["error"]
    assert calls[1]["response"]["http"] == 200 and len(Fake.calls) == 12
    # Sans budget de reprise, la reponse illisible arrete le passage (elle ne le laissait
    # pas continuer avec une tache en erreur).
    Fake.bad_body["good"] = 1
    assert arm(tmp_path, url, "A", "m2", "good", retries=0) == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m2.jsonl"))
    assert stopped == 1 and list(rows) == ["T1"] and len(Fake.calls) == 14
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m2=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and out["stopped_passes"] == 1


def test_a_200_without_textual_content_never_reaches_the_scorer(tmp_path, url, pauses):
    Fake.content_parts = {"T2"}
    assert arm(tmp_path, url, "A", "m1", "good", retries=0) == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert stopped == 1 and list(rows) == ["T1", "T2"] and len(Fake.calls) == 4
    assert "content is not a string" in rows["T2"]["error"]
    assert pilot.stage_label(TASKS[1], rows["T2"]) == "transport"
    # Une fiche sans erreur dont le contenu n'est pas une chaine ne peut pas venir du
    # lanceur : le lecteur la refuse et le noteur ne plante pas.
    Fake.content_parts = set()
    assert arm(tmp_path, url, "A", "m2", "good") == 0
    path = os.path.join(str(tmp_path), "stageA-m2.jsonl")
    with open(path, encoding="utf-8") as fh:
        saved = [json.loads(line) for line in fh if line.strip()]
    for row in saved:
        if row.get("task") == "T2" and row.get("event") is None:
            row["calls"][-1]["response"]["content"] = [{"type": "text", "text": "draft"}]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in saved:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with pytest.raises(pilot.TraceError, match="sans reponse lisible"):
        pilot.read_traces(path)
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m2=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and "T2" in out["unreadable"][0]


def test_every_line_is_durable_before_the_fingerprint_is_printed(tmp_path, url, pauses,
                                                                  monkeypatch, capsys):
    # L2 de la relecture d'ai-01:vllm (16/12) : chaque ligne ecrite -- reservation comme
    # fiche -- est suivie d'un fsync ; l'empreinte imprimee a la fin d'un passage complet
    # est celle des octets deja sur disque.
    real, sizes = pilot.os.fsync, []

    def spy(fd):
        real(fd)
        sizes.append(os.fstat(fd).st_size)

    monkeypatch.setattr(pilot.os, "fsync", spy)
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    path = pilot.trace_path(str(tmp_path), "A", "m1")
    trace = pilot.read_trace_file(path)
    # Une ecriture durable par reservation dans la trace et une dans le registre de
    # porte (`door-<rang>.jsonl`, revue de po-2025:vllm 17/12), une par fiche ;
    # la derniere suit la derniere fiche de la trace.
    assert len(sizes) == 2 * trace["started"] + len(trace["records"])
    assert sizes[-1] == os.path.getsize(path)
    assert ("sha256 %s" % pilot.file_sha256(path)) in capsys.readouterr().out


def test_a_pass_interrupted_between_two_tasks_is_not_scored(tmp_path, url, pauses, monkeypatch):
    # L3 de la relecture d'ai-01:vllm (16/12), mesure sur la tete precedente : tue pendant la
    # pause qui suit la fiche de T3, le lancement laisse trois fiches, six reservations et six
    # requetes notees, aucune reservation en suspens et aucune marque d'arret -- le journal
    # ne le voit pas ; le noteur doit le refuser.
    real, slept = pilot.time.sleep, []

    def dying(seconds):
        slept.append(seconds)
        if len(slept) == 3:
            raise Died()

    monkeypatch.setattr(pilot.time, "sleep", dying)
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good")
    monkeypatch.setattr(pilot.time, "sleep", real)
    path = pilot.trace_path(str(tmp_path), "A", "m1")
    trace = pilot.read_trace_file(path)
    assert sorted(trace["records"]) == ["T1", "T2", "T3"]
    assert trace["started"] == 6 and trace["recorded"] == 6 and trace["halts"] == 0
    assert pilot.interrupted_of(trace) == 0
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and out["unfinished_passes"] == 1
    assert out["interrupted_passes"] == 0 and out["stopped_passes"] == 0
    # Le meme fichier donne comme baseline est refuse de la meme facon.
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=None, b=None,
                                                   baseline="m1=%s" % tmp_path))
    assert code == 3 and out["unfinished_passes"] == 1
    # Un fichier absent n'est pas un passage inacheve : il compte dans les taches manquantes.
    assert pilot.unfinished_passes(((["m1=%s" % (tmp_path / "ailleurs")], "A"),),
                                   {t["id"] for t in TASKS}) == 0


def test_a_pass_killed_before_its_stop_marker_is_not_scored(tmp_path, url, pauses,
                                                            monkeypatch):
    # L4 de la relecture d'ai-01:vllm (17/12), mesure sur la tete precedente : la derniere
    # tache echoue et le lancement est tue entre sa fiche et sa marque d'arret -- cinq
    # fiches, dix reservations, dix requetes notees, aucune reservation en suspens, aucune
    # marque d'arret : ni les reservations ni le decompte des taches ne le voient ; le
    # noteur doit le refuser.
    real, marker = pilot.write, []

    def dying(fh, row):
        if row.get("stopped"):
            marker.append(row)
            raise Died()
        real(fh, row)

    monkeypatch.setattr(pilot, "write", dying)
    Fake.fail_once = {"T5"}
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good", retries=0)
    monkeypatch.setattr(pilot, "write", real)
    assert len(marker) == 1
    trace = pilot.read_trace_file(pilot.trace_path(str(tmp_path), "A", "m1"))
    assert sorted(trace["records"]) == sorted(t["id"] for t in TASKS)
    assert trace["records"]["T5"]["error"] == "HTTP 503"
    assert trace["started"] == 10 and trace["recorded"] == 10 and trace["halts"] == 0
    assert pilot.interrupted_of(trace) == 0
    assert pilot.unfinished_of(trace, {t["id"] for t in TASKS}) == 0
    assert pilot.unmarked_of(trace) == 1
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and out["unmarked_stopped_passes"] == 1
    assert out["unfinished_passes"] == 0 and out["interrupted_passes"] == 0
    assert out["stopped_passes"] == 0
    # Le meme fichier donne comme baseline est refuse de la meme facon.
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=None, b=None,
                                                   baseline="m1=%s" % tmp_path))
    assert code == 3 and out["unmarked_stopped_passes"] == 1
    # Un passage complet n'est pas un passage arrete sans marque ; un fichier absent non
    # plus.
    assert arm(tmp_path / "complet", url, "A", "m1", "good") == 0
    assert pilot.unmarked_passes(((["m1=%s" % (tmp_path / "complet")], "A"),
                                  (["m1=%s" % (tmp_path / "ailleurs")], "A"))) == 0


def test_stage_b_refuses_a_peer_pass_stopped_without_its_marker(tmp_path, url, pauses):
    for slot, model in (("m2", "bad"), ("m3", "fmt")):
        assert arm(tmp_path, url, "A", slot, model) == 0
    path = os.path.join(str(tmp_path), "stageA-m2.jsonl")
    with open(path, encoding="utf-8") as fh:
        saved = fh.read()
    rows = [json.loads(line) for line in saved.splitlines() if line.strip()]
    # La fiche de la derniere tache porte une erreur et la marque d'arret manque.
    last = dict(rows[-1], error="HTTP 503")
    assert last["task"] == TASKS[-1]["id"]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows[:-1] + [last])
                 + "\n")
    Fake.calls.clear()
    others = ["m2=%s" % tmp_path, "m3=%s" % tmp_path]
    # L'empreinte donnee est celle du fichier tel qu'il est : c'est le controle de contenu
    # qui refuse ici (l'empreinte a son propre test).
    with pytest.raises(SystemExit, match="sans sa marque"):
        arm(tmp_path, url, "B", "m1", "good", others, expect=announced(tmp_path, "m1"))
    assert Fake.calls == [] and not os.path.exists(
        os.path.join(str(tmp_path), "stageB-m1.jsonl"))
    # Trace republiee sans erreur, celle d'origine : l'etape B part.
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(saved)
    assert arm(tmp_path, url, "B", "m1", "good", others,
               expect=announced(tmp_path, "m1")) == 0


# ------------------------------------------- revue statique du 17/12 (po-2025:vllm 12:54Z)


def test_the_verdicts_of_a_truncated_critique_are_invalid(tmp_path, url, pauses):
    # Une critique coupee (finish_reason length) qui porte pourtant un objet complet donnait
    # ses deux verdicts a la sensibilite et a la specificite, quand son final_answer etait
    # deja tronque.
    both_stages(tmp_path, url)
    path = os.path.join(str(tmp_path), "stageB-m1.jsonl")
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    record = next(r for r in rows if r.get("task") == "T1" and r.get("event") is None)
    response = record["calls"][-1]["response"]
    response["content"] += "\n\nFurthermore, I would add that"
    response["finish_reason"] = "length"
    assert pilot.critic_part(record, "REPONSE_1") is None
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    critics = pilot.score(TASKS, DIGEST, *stages(tmp_path))["critics"]["m1"]
    # Le critique m1 voit m2 (faux : sensibilite) puis m3 (hors format : aucun ratio) ; les
    # deux verdicts de T1 sortent des ratios et son final_answer reste tronque.
    assert critics["sensitivity"] == [4, 4] and critics["specificity"] == [0, 0]
    assert critics["invalid_verdicts"] == 2
    assert critics["own_answer"] == ["truncated"] + ["exact"] * 4


def test_a_200_without_a_readable_choice_is_a_transport_failure(monkeypatch):
    # Un 200 dont le JSON n'est pas un objet ou n'a pas de choix exploitable etait lu comme
    # une reponse vide : pas de reprise, passage note.
    class Reply:
        status = 200

        def __init__(self, body):
            self.body = body

        def read(self):
            return self.body

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    bodies = [b"[]", b'{"error": {"message": "upstream closed"}}', b'{"choices": []}',
              b'{"choices": "none"}', b'{"choices": [null]}', b'{"choices": [{"message": null}]}']
    for body in bodies:
        monkeypatch.setattr(pilot.urllib.request, "urlopen",
                            lambda *args, body=body, **kwargs: Reply(body))
        out = pilot.http_call("http://127.0.0.1:1", {}, "prompt", "model", 4096, 5)
        record = {"error": out["error"], "calls": [{"probe": None, "response": out}]}
        assert out["http"] == 200 and out["error"] and out["retryable"] is True
        assert "content" not in out and pilot.stage_label(TASKS[1], record) == "transport"


def test_a_200_without_a_choice_is_retried_or_stops_the_pass(tmp_path, url, pauses):
    Fake.no_choices["good"] = 1
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    calls = rows["T1"]["calls"]
    assert stopped == 0 and rows["T1"]["error"] is None and len(calls) == 2
    assert calls[0]["response"]["http"] == 200 and "no choice" in calls[0]["response"]["error"]
    assert calls[1]["response"]["http"] == 200 and len(Fake.calls) == 12
    # Sans budget de reprise : la reponse illisible arrete le passage, que `score` refuse.
    Fake.no_choices["good"] = 1
    assert arm(tmp_path, url, "A", "m2", "good", retries=0) == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m2.jsonl"))
    assert stopped == 1 and list(rows) == ["T1"] and len(Fake.calls) == 14
    assert pilot.stage_label(TASKS[0], rows["T1"]) == "transport"
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m2=%s" % tmp_path], b=None,
                                                   baseline=None))
    assert code == 3 and out["stopped_passes"] == 1


def test_a_200_with_a_null_content_is_an_empty_answer(monkeypatch):
    # Un bloc de raisonnement seul n'est pas une reponse : content null reste une reponse
    # vide, lue sans erreur -- ni reprise ni arret.
    class Reply:
        status = 200

        def read(self):
            return (b'{"choices": [{"message": {"content": null, "reasoning_content": "draft"},'
                    b' "finish_reason": "stop"}]}')

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(pilot.urllib.request, "urlopen", lambda *args, **kwargs: Reply())
    out = pilot.http_call("http://127.0.0.1:1", {}, "prompt", "model", 4096, 5)
    assert out["http"] == 200 and out["error"] is None
    assert out["content"] == "" and out["reasoning"] == "draft"
    record = {"error": None, "calls": [{"probe": None, "response": out}]}
    assert pilot.stage_label(TASKS[1], record) == "empty"


def unreadable_verdicts(path, count):
    """Rend `count` verdicts d'une trace d'etape B illisibles (autres que correct, incorrect)."""
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    for row in rows:
        if row.get("event") is not None:
            continue
        response = row["calls"][-1]["response"]
        critique = json.loads(response["content"])
        for key in ("REPONSE_1", "REPONSE_2"):
            if count > 0:
                critique[key]["verdict"] = "unsure"
                count -= 1
        response["content"] = json.dumps(critique)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


@pytest.mark.parametrize("invalid, met", [(10, False), (2, True), (3, False)])
def test_the_bar_also_needs_eight_valid_verdicts(tmp_path, url, pauses, invalid, met):
    # La barre de format etait franchie sans un seul verdict lisible. Dix invalides : non
    # franchie ; huit valides : franchie ; sept : non.
    both_stages(tmp_path, url)
    unreadable_verdicts(os.path.join(str(tmp_path), "stageB-m1.jsonl"), invalid)
    ab = pilot.score(TASKS, DIGEST, *stages(tmp_path))["arms_ab"]["m1"]
    assert ab["in_format"] == 10 and ab["valid_verdicts"] == 10 - invalid
    assert ab["bar_met"] is met


# --------------------------------- revue independante de po-2025:vllm (17/12, 16:33Z)


@pytest.mark.parametrize("falsy", [False, 0, [], {}])
def test_a_falsy_non_textual_content_is_an_unreadable_200(tmp_path, url, pauses, falsy):
    # Point 1, mesure sur la tete bf99c98dd5 : `message.get("content") or ""` faisait
    # de false, 0, [] et {} une reponse vide, acceptee sans erreur (HTTP 200, etiquette
    # `empty`). Seul un content null est une reponse vide ; tout autre type que chaine
    # est illisible.
    Fake.falsy, Fake.falsy_value = {"T2"}, falsy
    assert arm(tmp_path, url, "A", "m1", "good", retries=0) == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert stopped == 1 and list(rows) == ["T1", "T2"] and len(Fake.calls) == 4
    assert rows["T2"]["calls"][0]["response"]["http"] == 200
    assert "content is not a string" in rows["T2"]["error"]
    assert pilot.stage_label(TASKS[1], rows["T2"]) == "transport"
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path],
                                                   b=None, baseline=None))
    assert code == 3 and out["stopped_passes"] == 1


def test_a_200_without_a_content_key_is_an_unreadable_200(tmp_path, url, pauses):
    # Revue independante de po-2025:vllm, point 1 (17/12 23:50Z) : `message.get("content")`
    # confondait la cle absente et le null explicite. Le contrat documente le null :
    # une reponse vide ; une cle absente est illisible, comme tout autre type que chaine.
    # Son homologue null est teste plus haut (reponse vide, lue sans erreur).
    Fake.missing = {"T2"}
    assert arm(tmp_path, url, "A", "m1", "good", retries=0) == 2
    rows, stopped = pilot.read_traces(os.path.join(str(tmp_path), "stageA-m1.jsonl"))
    assert stopped == 1 and list(rows) == ["T1", "T2"] and len(Fake.calls) == 4
    assert rows["T2"]["calls"][0]["response"]["http"] == 200
    assert "content is missing in the message" in rows["T2"]["error"]
    assert pilot.stage_label(TASKS[1], rows["T2"]) == "transport"
    code, out = pilot.score_cli(argparse.Namespace(pack=PACK, a=["m1=%s" % tmp_path],
                                                   b=None, baseline=None))
    assert code == 3 and out["stopped_passes"] == 1


def test_a_trace_moved_out_of_its_folder_does_not_reopen_the_door(tmp_path, url, pauses,
                                                                   monkeypatch,
                                                                   tmp_path_factory):
    # Point 2, mesure sur la tete bf99c98dd5 : le geste exige entre un rejeu et `score`
    # est de deplacer hors du dossier la trace du passage arrete ; ses requetes
    # quittaient alors le compte de la porte (14 -> 10), qui pouvait etre rouverte.
    # Chaque requete reservee est aussi ecrite dans le registre de porte du rang,
    # qui reste dans le dossier.
    real, seen = pilot.http_call, []

    def counting(*args, **kwargs):
        seen.append(1)
        out = real(*args, **kwargs)
        if len(seen) == 4:
            raise Died()
        return out

    monkeypatch.setattr(pilot, "http_call", counting)
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good")
    sent = len(Fake.calls)
    assert sent == 4 and pilot.requests_used(str(tmp_path), "m1") == 4
    registry = os.path.join(str(tmp_path), "door-m1.jsonl")
    with open(registry, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    assert [r["kind"] for r in rows] == ["probe", "call", "probe", "call"]
    assert {r["schema"] for r in rows} == {pilot.DOOR_SCHEMA}
    assert {r["trace"] for r in rows} == {"stageA-m1.jsonl"}
    assert {r["pack_sha256"] for r in rows} == {DIGEST}
    away = tmp_path_factory.mktemp("away")
    trace = os.path.join(str(tmp_path), "stageA-m1.jsonl")
    os.replace(trace, str(away / "stageA-m1.jsonl"))
    # Seul le registre reste : sans lui, le dossier ne verrait rien de ce lancement.
    assert os.listdir(str(tmp_path)) == ["door-m1.jsonl"]
    assert pilot.door_count(str(tmp_path), "m1") == (4, 0)
    refused = (r"porte : 4 requetes deja faites \(4 dans des traces absentes "
               r"du dossier : historique deplace ou supprime\) \+ 12 prevues > 15")
    with pytest.raises(SystemExit, match=refused):
        arm(tmp_path, url, "A", "m1", "good", door=15)
    assert len(Fake.calls) == sent
    # 4 hors des traces presentes + 12 prevues = 16 : le lancement part ; il envoie
    # 10, et les 4 requetes de la trace deplacee restent comptees : 14.
    assert arm(tmp_path, url, "A", "m1", "good", door=16) == 0
    assert pilot.door_count(str(tmp_path), "m1") == (14, 10)
    assert pilot.requests_used(str(tmp_path), "m1") == 14 and len(Fake.calls) == 14


def test_a_legacy_trace_without_registry_keeps_its_requests_once_moved_out(
        tmp_path, url, pauses, monkeypatch, tmp_path_factory):
    # Revue independante de po-2025:vllm, point 2 (17/12 23:50Z) : dans un dossier melange
    # (trace ancienne ecrite sans registre + lancement neuf), requests_used retenait le
    # plus grand des deux comptes, pas la somme -- apres le deplacement de la trace
    # ancienne, 14 requetes engagees se lisaient 10 et la porte se rouvrait. La reprise
    # d'historique inscrit au registre, avant la lecture de la porte, les requetes des
    # traces presentes qui n'y sont pas (lignes kind=history, empreinte du fichier).
    real, seen = pilot.http_call, []

    def counting(*args, **kwargs):
        seen.append(1)
        out = real(*args, **kwargs)
        if len(seen) == 4:
            raise Died()
        return out

    monkeypatch.setattr(pilot, "http_call", counting)
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good")
    monkeypatch.setattr(pilot, "http_call", real)
    # Le dossier "ancien" : quatre requetes engagees, la trace arretee renommee, et le
    # registre de la version d'avant -- il n'existe pas.
    os.remove(os.path.join(str(tmp_path), "door-m1.jsonl"))
    legacy = os.path.join(str(tmp_path), "stageA-m1.old.jsonl")
    os.replace(os.path.join(str(tmp_path), "stageA-m1.jsonl"), legacy)
    assert pilot.requests_used(str(tmp_path), "m1") == 4
    # Lancement neuf : la reprise inscrit les 4 requetes anciennes au registre avant la
    # lecture de la porte ; 4 engagees + 12 prevues = 16.
    assert arm(tmp_path, url, "A", "m1", "good", door=16) == 0
    registry = os.path.join(str(tmp_path), "door-m1.jsonl")
    with open(registry, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
    history = [r for r in rows if r["kind"] == "history"]
    assert len(rows) == 14 and len(history) == 4
    assert {r["trace"] for r in history} == {"stageA-m1.old.jsonl"}
    assert {r["schema"] for r in history} == {pilot.DOOR_SCHEMA}
    assert all(r["event"] == pilot.RESERVATION and r["slot"] == "m1" for r in history)
    assert len(Fake.calls) == 14 and pilot.requests_used(str(tmp_path), "m1") == 14
    # Idempotente, renommage compris : les lignes d'historique portent l'empreinte du
    # fichier, une trace renommee n'est pas reprise deux fois.
    assert pilot.migrate_door(str(tmp_path), "m1") == 0
    os.replace(legacy, os.path.join(str(tmp_path), "stageA-m1.older.jsonl"))
    assert pilot.migrate_door(str(tmp_path), "m1") == 0
    with open(registry, encoding="utf-8") as fh:
        assert len([line for line in fh if line.strip()]) == 14
    # Deplacement de la trace ancienne : ses 4 requetes restent engagees, la reprise est
    # refusee (14 + 12 prevues > 15) -- sur la tete 55f45ecf7a, elle repartait a 10.
    away = tmp_path_factory.mktemp("away")
    os.replace(os.path.join(str(tmp_path), "stageA-m1.older.jsonl"),
               str(away / "stageA-m1.jsonl"))
    assert pilot.door_count(str(tmp_path), "m1") == (14, 10)
    sent = len(Fake.calls)
    with pytest.raises(SystemExit, match=r"porte : 14 requetes deja faites"):
        arm(tmp_path, url, "A", "m1", "good", door=15)
    assert len(Fake.calls) == sent


def test_a_registry_less_trace_never_consumes_the_lines_of_another_launch(
        tmp_path, url, pauses, monkeypatch, tmp_path_factory):
    # Relecture d'ai-01:vllm, point 3 (18/12 04:28Z, mesure sur fa8003f0f9) : une trace
    # ecrite sans registre, apportee dans un dossier qui porte les lignes d'un lancement
    # absent, y trouvait ses triplets (tache, nature, tentative) -- deux lancements du
    # meme pack et du meme rang les portent a l'identique. La reprise les lui
    # attribuait : 0 ligne d'historique, porte lue (4, 4) ou la somme veut dire 8. Une
    # ligne du registre n'appartient a une trace presente que si elle est son jumeau
    # (meme instant a la milliseconde).
    real, seen = pilot.http_call, []

    def counting(*args, **kwargs):
        seen.append(1)
        out = real(*args, **kwargs)
        if len(seen) == 4:
            raise Died()
        return out

    monkeypatch.setattr(pilot, "http_call", counting)
    with pytest.raises(Died):
        arm(tmp_path, url, "A", "m1", "good")
    monkeypatch.setattr(pilot, "http_call", real)
    # Lancement 1 arrete apres 4 requetes, sa trace deplacee hors du dossier : le
    # registre garde ses 4 lignes, d'un lancement absent.
    away = tmp_path_factory.mktemp("away")
    os.replace(os.path.join(str(tmp_path), "stageA-m1.jsonl"),
               str(away / "stageA-m1.jsonl"))
    assert pilot.door_count(str(tmp_path), "m1") == (4, 0)
    # Lancement 2, meme pack, meme rang, sans registre : sa trace seule, copiee dans le
    # dossier. Memes triplets, autres instants.
    other = tmp_path_factory.mktemp("other")
    seen.clear()
    monkeypatch.setattr(pilot, "http_call", counting)
    with pytest.raises(Died):
        arm(other, url, "A", "m1", "good")
    monkeypatch.setattr(pilot, "http_call", real)
    os.remove(os.path.join(str(other), "door-m1.jsonl"))
    os.replace(os.path.join(str(other), "stageA-m1.jsonl"),
               os.path.join(str(tmp_path), "stageA-m1.copy.jsonl"))
    # La reprise inscrit les 4 requetes de la trace sans registre : 4 + 4 = 8.
    assert pilot.migrate_door(str(tmp_path), "m1") == 4
    assert pilot.door_count(str(tmp_path), "m1") == (8, 4)
    sent = len(Fake.calls)
    refused = (r"porte : 8 requetes deja faites \(4 dans des traces absentes "
               r"du dossier : historique deplace ou supprime\) \+ 12 prevues > 15")
    with pytest.raises(SystemExit, match=refused):
        arm(tmp_path, url, "A", "m1", "good", door=15)
    assert len(Fake.calls) == sent
    # Idempotente, renommage compris : les lignes d'historique portent l'empreinte.
    os.replace(os.path.join(str(tmp_path), "stageA-m1.copy.jsonl"),
               os.path.join(str(tmp_path), "stageA-m1.copy2.jsonl"))
    assert pilot.migrate_door(str(tmp_path), "m1") == 0
    # 8 engagees + 12 prevues = 20 : le lancement part ; il envoie 10, 18 au total.
    assert arm(tmp_path, url, "A", "m1", "good", door=20) == 0
    assert pilot.door_count(str(tmp_path), "m1") == (18, 14)
    assert len(Fake.calls) == sent + 10


def reservation_line(stage, task, kind, attempt, at, launch=None):
    """Ligne de reservation telle que `reserve` l'ecrit ; sans `launch`, celle d'avant
    l'identifiant de lancement (revision du 18/12)."""
    row = {"schema": pilot.TRACE_SCHEMA, "stage": stage, "slot": "m1", "event": pilot.RESERVATION,
           "task": task, "kind": kind, "attempt": attempt, "at": at}
    return dict(row, launch=launch) if launch else row


def launch_identifiers(path):
    """Identifiants de lancement portes par les lignes de reservation d'un fichier."""
    with open(path, encoding="utf-8") as fh:
        return {row.get("launch") for row in map(json.loads, filter(str.strip, fh))
                if pilot.is_reservation(row)}


@pytest.mark.parametrize("launch", [None, "etape-B-de-la-revision"])
def test_a_reservation_never_closes_the_history_of_another_stage(tmp_path, url, pauses,
                                                                  launch):
    # Relecture de po-2025:vllm (18/12 07:49Z, mesure sur 9cc7912a2c) : l'identite de
    # rapprochement etait (tache, nature, tentative, instant), sans etape ni identifiant de
    # lancement. Une reservation d'etape B d'un lancement absent (sa trace a ete deplacee) et
    # une reservation d'etape A d'une trace ancienne tombant a la meme milliseconde se
    # confondaient : 0 ligne d'historique, porte lue (1, 1) pour 2 requetes engagees. La
    # ligne du registre est prise dans les deux formats : avec son identifiant de lancement
    # (elle n'est jumelle que de sa propre trace), sans (donnee d'avant l'identifiant :
    # l'etape entre dans la signature).
    at = "2026-12-18T07:30:00.123Z"
    with open(os.path.join(str(tmp_path), "stageA-m1.old.jsonl"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(json.dumps(reservation_line("A", "T1", "call", 0, at)) + "\n")
        fh.write(json.dumps({"schema": pilot.TRACE_SCHEMA, "pack_sha256": DIGEST, "stage": "A",
                             "slot": "m1", "task": "T1", "at": at, "prompt": "p", "shown": None,
                             "request": {}, "error": None,
                             "calls": [{"probe": None, "response": {"content": "{}"}}]}) + "\n")
    with open(os.path.join(str(tmp_path), "door-m1.jsonl"), "w", encoding="utf-8",
              newline="\n") as fh:
        fh.write(json.dumps(dict(reservation_line("B", "T1", "call", 0, at, launch),
                                 schema=pilot.DOOR_SCHEMA, trace="stageB-m1.jsonl",
                                 pack_sha256=DIGEST)) + "\n")
    # La reprise inscrit la requete de la trace ancienne : 1 + 1 = 2.
    assert pilot.migrate_door(str(tmp_path), "m1") == 1
    assert pilot.door_count(str(tmp_path), "m1") == (2, 1)
    # 2 engagees + 12 prevues > 13 : refusee, 0 requete envoyee -- sur 9cc7912a2c, 1 + 12 :
    # le lancement partait et envoyait 10 requetes pour une porte de 13.
    refused = (r"porte : 2 requetes deja faites \(1 dans des traces absentes "
               r"du dossier : historique deplace ou supprime\) \+ 12 prevues > 13")
    with pytest.raises(SystemExit, match=refused):
        arm(tmp_path, url, "A", "m1", "good", door=13)
    assert Fake.calls == []
    # 2 engagees + 12 prevues = 14 : le lancement part et ses 10 requetes s'ajoutent.
    assert arm(tmp_path, url, "A", "m1", "good", door=14) == 0
    assert pilot.door_count(str(tmp_path), "m1") == (12, 11)
    assert len(Fake.calls) == 10


def test_two_launches_are_never_twins_even_at_the_same_millisecond(tmp_path, url, pauses,
                                                                   monkeypatch,
                                                                   tmp_path_factory):
    # Relecture de po-2025:vllm (18/12 07:49Z), au-dela de l'etape : meme etape, meme tache,
    # nature, tentative ET meme instant -- ce qu'un identifiant tire par lancement ferme et
    # que ni l'etape ni l'horloge ne ferment. L'horloge est figee : les deux lancements
    # ecrivent les memes instants a la milliseconde, ce que la sequentialite prescrite (§10)
    # interdit en temps reel mais que le code ne verifie pas.
    monkeypatch.setattr(pilot, "now", lambda: "2026-12-18T07:30:00.123Z")
    real, seen = pilot.http_call, []
    away, other = tmp_path_factory.mktemp("away"), tmp_path_factory.mktemp("other")

    def counting(*args, **kwargs):
        seen.append(1)
        out = real(*args, **kwargs)
        if len(seen) == 4:
            raise Died()
        return out

    identifiers = []
    for directory in (tmp_path, other):
        seen.clear()
        monkeypatch.setattr(pilot, "http_call", counting)
        with pytest.raises(Died):
            arm(directory, url, "A", "m1", "good")
        monkeypatch.setattr(pilot, "http_call", real)
        trace = os.path.join(str(directory), "stageA-m1.jsonl")
        registry = os.path.join(str(directory), "door-m1.jsonl")
        identifiers.append((launch_identifiers(trace), launch_identifiers(registry)))
    # Un identifiant par lancement, le meme dans sa trace et dans son registre ; deux
    # lancements, deux identifiants.
    assert all(len(found) == 1 and found == written for found, written in identifiers)
    assert identifiers[0][0] != identifiers[1][0]
    # Lancement 1 arrete apres 4 requetes, sa trace deplacee : le registre garde ses 4
    # lignes, d'un lancement absent. Lancement 2 sans registre, sa trace copiee dans le
    # dossier : memes taches, natures, tentatives et instants que le lancement 1.
    os.replace(os.path.join(str(tmp_path), "stageA-m1.jsonl"), str(away / "stageA-m1.jsonl"))
    os.remove(os.path.join(str(other), "door-m1.jsonl"))
    os.replace(os.path.join(str(other), "stageA-m1.jsonl"),
               os.path.join(str(tmp_path), "stageA-m1.copy.jsonl"))
    assert pilot.migrate_door(str(tmp_path), "m1") == 4
    assert pilot.door_count(str(tmp_path), "m1") == (8, 4)
    sent = len(Fake.calls)
    refused = (r"porte : 8 requetes deja faites \(4 dans des traces absentes "
               r"du dossier : historique deplace ou supprime\) \+ 12 prevues > 15")
    with pytest.raises(SystemExit, match=refused):
        arm(tmp_path, url, "A", "m1", "good", door=15)
    assert len(Fake.calls) == sent
    # Un passage renomme retrouve ses propres lignes : aucune ligne d'historique en plus.
    os.replace(os.path.join(str(away), "stageA-m1.jsonl"),
               os.path.join(str(tmp_path), "stageA-m1.stopped.jsonl"))
    assert pilot.migrate_door(str(tmp_path), "m1") == 0
    assert pilot.door_count(str(tmp_path), "m1") == (8, 8)


@pytest.mark.parametrize("stopped", [4, 10])
def test_a_stopped_pass_replayed_under_its_original_name_is_counted_once(
        tmp_path, url, pauses, monkeypatch, stopped):
    # Relecture d'ai-01:vllm (18/12 11:05Z, review 6409346483, mesure sur 4fe5bccfa4) :
    # remarque non bloquante, preexistante sur 9cc7912a2c. Procedure nominale du §10 : un
    # lancement arrete apres k requetes, sa trace renommee `stageA-m1.stopped.jsonl`, puis
    # rejoue sous son nom d'origine `stageA-m1.jsonl` (10 requetes). Les k lignes du
    # registre du passage arrete portent ce nom d'origine, que la trace du rejeu porte
    # maintenant : le raccourci par le nom les sautait, `migrate_door` ecrivait k lignes
    # d'historique et la porte lisait k + 10 + k au lieu de k + 10 (18 au lieu de 14 pour
    # k = 4, 30 au lieu de 20 pour k = 10 ; une porte de 40 refusait l'etape B a k = 10).
    real, seen = pilot.http_call, []

    def failing(*args, **kwargs):
        seen.append(1)
        if len(seen) == stopped:
            return {"http": 400, "error": "arret voulu", "retryable": False, "ms": 0}
        return real(*args, **kwargs)

    monkeypatch.setattr(pilot, "http_call", failing)
    assert arm(tmp_path, url, "A", "m1", "good") == 2
    monkeypatch.setattr(pilot, "http_call", real)
    assert pilot.door_count(str(tmp_path), "m1") == (stopped, stopped)
    os.replace(os.path.join(str(tmp_path), "stageA-m1.jsonl"),
               os.path.join(str(tmp_path), "stageA-m1.stopped.jsonl"))
    sent = len(Fake.calls)
    # Rejeu sous le nom d'origine : 10 requetes, le compte reste k + 10.
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    assert len(Fake.calls) == sent + 10
    assert pilot.door_count(str(tmp_path), "m1") == (stopped + 10, stopped + 10)
    # Aucune ligne d'historique en plus : k + 10 requetes engagees, ni k + 10 + k.
    assert pilot.migrate_door(str(tmp_path), "m1") == 0
    assert pilot.door_count(str(tmp_path), "m1") == (stopped + 10, stopped + 10)


def test_an_unreadable_door_registry_refuses_the_launch(tmp_path, url, pauses):
    # Un registre illisible n'est pas un registre vide : rien ne part.
    registry = os.path.join(str(tmp_path), "door-m1.jsonl")
    with open(registry, "w", encoding="utf-8") as fh:
        fh.write('{"event": "request"}\nnot json\n')
    with pytest.raises(SystemExit, match="porte : trace illisible"):
        arm(tmp_path, url, "A", "m1", "good")
    assert Fake.calls == []


def test_a_missing_or_empty_registry_never_lowers_the_count(tmp_path, url, pauses):
    # Un dossier ecrit par une version sans registre se lit encore : les traces
    # presentes font foi des qu'elles comptent plus que le registre.
    assert arm(tmp_path, url, "A", "m1", "good") == 0
    registry = os.path.join(str(tmp_path), "door-m1.jsonl")
    with open(registry, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n")
    assert pilot.door_count(str(tmp_path), "m1") == (10, 10)
    os.remove(registry)
    assert pilot.door_count(str(tmp_path), "m1") == (10, 10)
