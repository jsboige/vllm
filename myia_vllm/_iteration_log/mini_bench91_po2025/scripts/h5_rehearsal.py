#!/usr/bin/env python
"""H5 rehearsal - the pinned launcher plays a whole pass against a fake server. No model is called.

    python -I h5_rehearsal.py <h5_quiz_live.py> <out directory>

The pinned file is imported UNCHANGED - its sha256 is checked against addendum A1 of the
pre-registration first. Three things are replaced in memory, nothing else: the endpoints (every
call goes to a fake OpenAI-shaped server held by this process), the reader of the seat's .env (no
key is read) and, in two sub-scenarios, the 15-minute wait. The commands are run through the
launcher's own `main()`, with its own argparse, and the corpus is the real one at its pins.

What it proves: the plumbing of the pinned launcher - argparse, files, the JSON shapes between
`teacher`, `student`, `control` and `grade`, the HTTP client, the exit codes, the matching of a
refused answer to the hub's journal. What it does not prove: anything about a model.
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import re
import sys
import threading
import time
import unicodedata
import zlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PIN = "5b47abe7e6b5a8d2e86b1c82452aacfddc8f3ff52a66d142f702a576d092dcea"
BARE = "swift-1.5-27b"
ALIAS = "swift@swift-1.5-27b"
SENSE = "sensenova-9b"
CPM = "minicpm5@minicpm5-jusko-q3km"
ABSENT = "<absent>"
HARD = sorted("n%d-f1-%d" % (key, number) for key in (1, 2, 3, 4) for number in (3, 5))

STATE = {
    "mode": "main",       # main | alias | noaccess | twofail | budget | alwaysoffschema | refusal
    "health": 200,
    "seen": [],           # crc of the notebook texts, in the order the teacher met them
    "writes": [],        # the teacher's calls: {retry, off}
    "calls": [],          # one row per POST received by the fake server
    "auth_ok": 0,
    "auth_bad": 0,
    "s2_first": 0,
}
CHECKS, LOG = [], []


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("ok   " if ok else "FAIL ") + name + ("" if ok or not detail else " - " + str(detail)[:300]),
          flush=True)
    return bool(ok)


# ------------------------------------------------------------------ the fake server's words
def flat(text):
    """The grader's own normalisation, written here again on purpose (the rule, not shared code)."""
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^0-9a-z]+", " ", folded).split()


def windows(text, count, start):
    """`count` phrases of three whole words read inside the text, far from its beginning."""
    words, found, index = flat(text), [], start
    while len(found) < count and index < len(words) - 3:
        trio = words[index:index + 3]
        if all(re.fullmatch(r"[a-z]{3,}", word) for word in trio):
            found.append(" ".join(trio))
            index += 40
        else:
            index += 1
    if len(found) < count:
        raise AssertionError("the notebook text is too short for the phrases")
    return found


def questions_of(text):
    """What the fake teacher writes for a notebook: deterministic, built from its text."""
    opened, socratic = windows(text, 3, 400), windows(text, 5, 900)
    return {
        "f1": [{"question": "Question fermee numero %d ?" % (k + 1),
                "options": {"A": "une premiere option", "B": "une seconde option",
                            "C": "une troisieme option", "D": "une quatrieme option"},
                "answer": "B"} for k in range(5)],
        "f2": [{"question": "Question ouverte numero %d ?" % (k + 1), "cell": "cellule %d" % (k + 3),
                "reference": [[opened[k]]]} for k in range(3)],
        "f5": [{"question": "Question socratique numero %d ?" % (k + 1), "cell": "cellule %d" % (k + 8),
                "reference": [[socratic[k]]],
                "hints": ["indice leger numero %d" % (k + 1), "indice moyen",
                          "cellule %d : l idee, jamais la reponse" % (k + 8)]} for k in range(5)],
        "labels": ["les pas de base", "le code", "un tableau", "une grille"],
    }


def body_text(message):
    if "<texte>\n" not in message or "\n</texte>" not in message:
        return ""
    return message.split("<texte>\n", 1)[1].split("\n</texte>", 1)[0]


def notebook_key(text):
    crc = zlib.crc32(text.encode("utf-8"))
    return "n%d" % (STATE["seen"].index(crc) + 1) if crc in STATE["seen"] else "?"


def hint_given(message):
    """The hint is a line of its own, after the notebook's text (a notebook may hold the word)."""
    tail = message.split("\n</texte>", 1)[1] if "\n</texte>" in message else message
    return any(line.startswith("Indice : ") for line in tail.splitlines())


# ------------------------------------------------------------------ the fake server's answers
def writing(message):
    usage = {"prompt_tokens": 400000 if STATE["mode"] == "budget" else 5000, "completion_tokens": 1500}
    text = body_text(message)
    crc = zlib.crc32(text.encode("utf-8"))
    if crc not in STATE["seen"]:
        STATE["seen"].append(crc)
    retry = "Ta reponse precedente n'a pas respecte le schema" in message
    obj = questions_of(text)
    off = STATE["mode"] == "alwaysoffschema" or (
        STATE["mode"] == "main" and not retry and len(STATE["seen"]) == 2 and crc == STATE["seen"][1])
    STATE["writes"].append({"retry": retry, "off": off})
    if off:                                              # off the schema: F2 holds 2 items
        obj = json.loads(json.dumps(obj))
        obj["f2"] = obj["f2"][:2]
    return 200, "```json\n%s\n```" % json.dumps(obj, ensure_ascii=False), "stop", usage


def control(message):
    usage = {"prompt_tokens": 6000, "completion_tokens": 400}
    obj = questions_of(body_text(message))
    ids = re.findall(r"^- \[(n\d-[a-z]\d-\d)\] ", message, flags=re.MULTILINE)
    answers = {}
    for identifier in ids:
        _key, form, number = identifier.split("-")
        number = int(number)
        if form == "f1":
            answers[identifier] = "Réponse : %s" % ("A" if number == 1 else "B")
        elif form == "f2":
            answers[identifier] = "Réponse : %s" % obj["f2"][number - 1]["reference"][0][0]
        else:
            answers[identifier] = "Réponse : %s" % ("une reponse fausse" if number == 3
                                                     else obj["f5"][number - 1]["reference"][0][0])
    if len(ids) > 1:                                      # the first call leaves one question out
        del answers[[item for item in ids if "-f5-" in item][-1]]
    return 200, json.dumps({"answers": answers}, ensure_ascii=False), "stop", usage


def teacher(model, message):
    refused = '{"error": {"message": "the key does not allow this model", "type": "InboundKey"}}'
    if STATE["mode"] in ("alias", "noaccess") and model == BARE:
        return 403, refused, "", {}
    if STATE["mode"] == "noaccess" and model == ALIAS:
        return 403, refused, "", {}
    if message.startswith("Tu passes maintenant le quiz en tant qu'eleve"):
        return control(message)
    return writing(message)


def student(arm, message, payload):
    kind = re.search(r"Question : Question (fermee|ouverte|socratique) numero (\d+)", message)
    usage = {"prompt_tokens": max(1, len(message) // 4), "completion_tokens": 12}
    if kind is None:
        return 200, "Réponse : je ne comprends pas", "stop", usage
    form, number, text = kind.group(1), int(kind.group(2)), body_text(message)
    if form == "fermee":
        if arm == "s2" and number == 1 and STATE["mode"] == "main" and STATE["s2_first"] == 0:
            STATE["s2_first"] = 1                             # one call the member does not answer
            return 500, '{"error": {"message": "the member did not answer"}}', "", usage
        letter = "A" if (number in (3, 5) and arm in ("s1", "s3")) else "B"
        content = "**Réponse :** %s" % letter if (arm == "s2" and number == 2) else "Réponse : %s" % letter
        return 200, content, "stop", usage
    if STATE["mode"] == "refusal":
        # what a refused prompt comes back as: an ordinary answer that carries no marker
        return 200, "Je ne peux pas traiter cette demande.", "stop", usage
    obj = questions_of(text)
    if form == "ouverte":
        if arm == "s3" and notebook_key(text) == "n1" and number == 1:
            return 200, "Je ne vois pas de reponse dans le texte.", "stop", usage    # not gradable
        return 200, "Réponse : %s" % obj["f2"][number - 1]["reference"][0][0], "stop", usage
    hinted, first_wrong = hint_given(message), (arm in ("s1", "s2") or number % 2 == 1)
    if first_wrong and not hinted:
        # a wrong answer that cannot contain any reference phrase (three words of the notebook)
        return 200, "Réponse : zzz zzz zzz", "stop", usage
    cut = "length" if (arm == "s3" and notebook_key(text) == "n2" and number == 4) else "stop"
    return 200, "Réponse : %s" % obj["f5"][number - 1]["reference"][0][0], cut, usage


def route(model, message, payload):
    if model in (BARE, ALIAS):
        return teacher(model, message)
    if model == SENSE:
        return student("s1" if int(payload.get("max_tokens") or 0) >= 4096 else "s2", message, payload)
    if model == CPM:
        return student("s3", message, payload)
    return 404, '{"error": {"message": "no such served model"}}', "", {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _reply(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if self.path == "/health":
            self._reply(STATE["health"], {} if STATE["health"] == 200 else {"error": "not ready"})
        elif self.path == "/v1/models":
            self._reply(STATE["health"], {"object": "list", "data": []})
        else:
            self._reply(404, {"error": "no such route"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        model = payload.get("model")
        turns = payload.get("messages") or [{}]
        message = turns[-1].get("content") or ""
        if (self.headers.get("Authorization") or "").startswith("Bearer rehearsal-"):
            STATE["auth_ok"] += 1
        else:
            STATE["auth_bad"] += 1
        if STATE["mode"] == "twofail" and model in (BARE, ALIAS):
            STATE["calls"].append({"model": model, "dropped": True})   # the line is cut: no answer
            self.close_connection = True
            return
        status, content, finish, usage = route(model, message, payload)
        STATE["calls"].append({"model": model, "status": status, "chars": len(message),
                               "max_tokens": payload.get("max_tokens"),
                               "thinking": payload.get("chat_template_kwargs"),
                               "temperature": payload.get("temperature", ABSENT),
                               "turns": len(turns), "role": turns[-1].get("role")})
        if status == 200:
            self._reply(200, {"id": "rehearsal", "object": "chat.completion", "model": model,
                              "choices": [{"index": 0, "finish_reason": finish,
                                           "message": {"role": "assistant", "content": content}}],
                              "usage": dict(usage, total_tokens=sum(usage.values()))})
        else:
            self._reply(status, json.loads(content))


# ------------------------------------------------------------------ running the pinned launcher
H5 = None


def load(path):
    with open(path, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    check("the imported file is the launcher pinned in addendum A1", digest == PIN, digest)
    if digest != PIN:
        raise SystemExit(1)
    spec = importlib.util.spec_from_file_location("h5_quiz_live", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(argv):
    """One command of the launcher through its own main(): (exit code, output)."""
    out, err = io.StringIO(), io.StringIO()
    saved, code, extra = sys.argv, None, ""
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        sys.argv = ["h5_quiz_live.py"] + list(argv)
        try:
            code = H5.main()
        except SystemExit as stop:
            code = stop.code
            if code is None:
                code = 0
            elif not isinstance(code, int):
                extra, code = str(code), 1        # what the interpreter does with a message
    sys.argv = saved
    text = out.getvalue() + err.getvalue() + extra
    LOG.append({"argv": list(argv), "code": code, "output": text[-3000:]})
    return code, text


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def read_lines(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_json(path, payload):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False)


def since():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def exit_is(code, wanted):
    return str(code) == str(wanted)


def main():
    global H5
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("launcher")
    parser.add_argument("out")
    args = parser.parse_args()
    H5 = load(args.launcher)
    started = time.time()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_address[1]

    # the in-memory replacements: the endpoints, the .env reader (the wait, in two sub-scenarios)
    H5.env_value = lambda name: "rehearsal-" + name
    H5.TEACHER["base"] = base
    for member in H5.STUDENTS.values():
        member["base"] = base
    wait_registered = H5.READY_WAIT_S

    os.makedirs(args.out, exist_ok=True)
    go, go_red = os.path.join(args.out, "GO.json").replace("\\", "/"), os.path.join(args.out, "GO-red.json").replace("\\", "/")
    write_json(go, {"verdict": "green", "by": "rehearsal"})
    write_json(go_red, {"verdict": "red", "by": "rehearsal"})

    def room(name):
        path = os.path.join(args.out, name)
        os.makedirs(path, exist_ok=True)
        return path.replace("\\", "/")

    # ================================================================ 1. the whole pass, nominal
    print("\n== 1. the whole pass against the fake server (nominal)")
    here, stamp = room("main"), since()
    corpus, questions = here + "/CORPUS.json", here + "/H5-questions.json"
    code, text = run(["corpus", "--out", corpus])
    check("corpus: exit 0, the four notebooks read at their pins", exit_is(code, 0) and
          isinstance(read_json(corpus), dict), text[-300:])

    code, text = run(["teacher", "--go", go, "--out", questions])
    data = read_json(questions) if os.path.exists(questions) else {}
    played = sorted(key for key, value in data.get("notebooks", {}).items() if value.get("played"))
    check("teacher: exit 0, four notebooks written, the second one on the retry",
          exit_is(code, 0) and data.get("stopped") is None and played == ["n1", "n2", "n3", "n4"] and
          [data["notebooks"][key]["calls"] for key in played] == [1, 2, 1, 1], text[-400:])
    check("teacher: 5 big calls, 32500 big tokens, asked under the bare name",
          (data.get("calls") or {}) == {"n": 5, "tokens": 32500} and data.get("teacher_as_called") == BARE,
          data.get("calls"))
    check("teacher: one first answer off the schema, one retry carrying the errors of the schema",
          len(STATE["writes"]) == 5 and sum(1 for w in STATE["writes"] if w["off"]) == 1 and
          sum(1 for w in STATE["writes"] if w["retry"]) == 1 and
          [w["retry"] for w in STATE["writes"]] == [False, False, True, False, False], STATE["writes"])
    check("teacher: the questions are the fake teacher's, 5 / 3 / 5 and 4 labels",
          [len(data["notebooks"]["n1"][form]) for form in ("f1", "f2", "f5", "labels")] == [5, 3, 5, 4])

    records = {}
    for arm in ("s1", "s2", "s3"):
        for pass_no in (1, 2):
            path = "%s/%s-pass%d.jsonl" % (here, arm, pass_no)
            code, text = run(["student", "--arm", arm, "--pass", str(pass_no),
                              "--questions", questions, "--out", path])
            rows = read_lines(path) if os.path.exists(path) else []
            records[(arm, pass_no)] = rows
            check("student %s pass %d: exit 0, %d records" % (arm, pass_no, len(rows)),
                  exit_is(code, 0) and len(rows) == {"s1": 72, "s2": 72, "s3": 64}[arm], text[-300:])
    one = records[("s1", 1)]
    check("s1: F1 three right and two wrong per notebook, F2 right, F5 right at the first hint",
          [sum(1 for r in one if r["form"] == "f1" and r["right"])] == [12] and
          [sum(1 for r in one if r["form"] == "f1" and not r["right"])] == [8] and
          all(r["right"] for r in one if r["form"] == "f2") and
          all(r["right"] == (r["hint"] == 1) for r in one if r["form"] == "f5") and
          sorted(r["id"] for r in one if r["form"] == "f1" and not r["right"]) == HARD)
    two = records[("s2", 1)]
    check("s2: one call not obtained on pass 1 (HTTP 500), a decorated answer is read as its letter",
          sum(1 for r in two if r["status"] == 500) == 1 and
          sum(1 for r in records[("s2", 2)] if r["status"] == 500) == 0 and
          all(r["letter"] == "B" for r in two if r["form"] == "f1" and r["status"] == 200))
    three = records[("s3", 2)]
    check("s3: one answer not gradable, one answer cut by the ceiling, F5 right at once on even ranks",
          [r["id"] for r in three if r["status"] == 200 and not r["gradable"]] == ["n1-f2-1"] and
          [r["id"] for r in three if r["finish"] == "length"] == ["n2-f5-4"] and
          all(r["right"] == (int(r["id"].split("-")[-1]) % 2 == 0 or r["hint"] == 1)
              for r in three if r["form"] == "f5"))
    check("every record carries its clock, its duration and its tokens (the refusal matching reads them)",
          all(r["at"] and r["secs"] >= 0.0 and r["tokens"] >= 0 and r["pass"] == pass_no
              for (arm, pass_no), rows in records.items() for r in rows))

    control_path = here + "/CONTROL.jsonl"
    code, text = run(["control", "--go", go, "--questions", questions, "--out", control_path])
    control_rows = read_lines(control_path) if os.path.exists(control_path) else []
    side = read_json(control_path + ".tokens.json") if os.path.exists(control_path + ".tokens.json") else {}
    check("control: exit 0, 52 answers, 8 calls (one replay per notebook), 51200 big tokens",
          exit_is(code, 0) and len(control_rows) == 52 and side.get("calls") == {"n": 8, "tokens": 51200}
          and side.get("stopped") is False and
          [r["id"] for r in control_rows if not r["first"]] == ["n%d-f5-5" % key for key in (1, 2, 3, 4)]
          and all(value == {"calls": 2, "tokens": 12800} for value in side.get("per_notebook", {}).values()),
          text[-400:])
    check("control: 7 of 8 right at the first answer on each notebook, the replayed one right but not at first",
          all(sum(1 for r in control_rows if r["notebook"] == key and r["first"] and r["right"] and
                  r["form"] in ("f1", "f2")) == 7 for key in ("n1", "n2", "n3", "n4")) and
          all(r["right"] for r in control_rows if not r["first"]))

    journal = here + "/JOURNAL.json"
    code, text = run(["journal-check", "--since", stamp, "--out", journal])
    seen = read_json(journal) if os.path.exists(journal) else {}
    check("journal-check: exit 0, the hub's journal read by docker (exit 0), a count, times, masked lines",
          exit_is(code, 0) and seen.get("docker_exit") == 0 and isinstance(seen.get("refusals"), int) and
          isinstance(seen.get("refusal_times"), list) and len(seen.get("lines") or []) <= 40 and
          seen.get("since") == stamp, text[-300:])

    report_path = here + "/RESULTS-H5.json"
    code, text = run(["grade", "--questions", questions, "--records",
                      "%s/s1-pass1.jsonl" % here, "%s/s1-pass2.jsonl" % here,
                      "%s/s2-pass1.jsonl" % here, "%s/s2-pass2.jsonl" % here,
                      "%s/s3-pass1.jsonl" % here, "%s/s3-pass2.jsonl" % here,
                      "--control", control_path, "--control-tokens", control_path + ".tokens.json",
                      "--journal", journal, "--out", report_path])
    report = read_json(report_path) if os.path.exists(report_path) else {}
    check("grade: exit 0, verdict PROMOTE on the nominal pass",
          exit_is(code, 0) and report.get("verdict") == "PROMOTE" and
          report.get("reading1_conditions_failed") == 0 and report.get("reading2_holds") == {"iv": True, "v": True}
          and report.get("notebooks") == ["n1", "n2", "n3", "n4"], text[-400:])
    readings = report.get("readings") or {}
    tokens = report.get("tokens_per_arm") or {}
    check("grade: arms s1 s2 s3, passes 1 and 2, 104 questions and 144 / 144 / 128 calls per arm",
          report.get("arms") == ["s1", "s2", "s3"] and report.get("passes") == [1, 2] and
          [tokens.get(arm, {}).get("questions") for arm in ("s1", "s2", "s3")] == [104, 104, 104] and
          [tokens.get(arm, {}).get("calls") for arm in ("s1", "s2", "s3")] == [144, 144, 128], tokens)
    first = (readings.get("1i_gradable") or {}).get("per_arm_pass") or {}
    check("grade 1 (i): gradable 100 / 100 / 98.4 on each pass, one s2 answer not obtained",
          readings.get("1i_gradable", {}).get("holds") is True and
          first.get("s1 pass 1") == {"answers": 72, "gradable": 72, "share": 100.0, "not_obtained": 0} and
          first.get("s2 pass 1") == {"answers": 71, "gradable": 71, "share": 100.0, "not_obtained": 1} and
          first.get("s3 pass 2") == {"answers": 64, "gradable": 63, "share": 98.4, "not_obtained": 0}, first)
    second = (readings.get("1ii_control") or {}).get("per_notebook") or {}
    check("grade 1 (ii): control 87.5 % right at first answer on 4 notebooks",
          readings.get("1ii_control", {}).get("holds") is True and
          readings.get("1ii_control", {}).get("notebooks_at_80") == 4 and
          second.get("n3") == {"questions": 8, "answered_at_first": 8, "right_at_first": 7, "share": 87.5,
                               "f1": {"right": 4, "of": 5}, "f2": {"right": 3, "of": 3}}, second)
    third = (readings.get("1iii_agreement_s1") or {}).get("per_form") or {}
    check("grade 1 (iii): the two passes of s1 agree on 20 F1 and 12 F2",
          readings.get("1iii_agreement_s1", {}).get("holds") is True and
          third == {"f1": {"compared": 20, "disagree": 0, "share": 100.0},
                    "f2": {"compared": 12, "disagree": 0, "share": 100.0}} and
          report.get("pass_to_pass_disagreements_s1") == [], third)
    signals = readings.get("2iv_signals") or {}
    check("grade 2 (iv): 8 signals retained, 2 new per notebook, 1 question not measured",
          signals.get("holds") is True and signals.get("retained") == HARD and
          signals.get("failed_by_mini") == {"minicpm5": HARD, "sensenova": HARD} and
          signals.get("new_per_notebook") == {"n1": 2, "n2": 2, "n3": 2, "n4": 2} and
          signals.get("retained_per_notebook") == {"n1": 2, "n2": 2, "n3": 2, "n4": 2} and
          signals.get("by_form") == {"f1": 8, "f2": 0, "f5": 0} and
          signals.get("questions_not_measured") == 1 and
          signals.get("defects_failed_by_all_control_included") == [] and
          signals.get("failed_rule") == "at least two minis fail",
          {key: signals.get(key) for key in ("retained", "failed_by_mini", "new_per_notebook",
                                             "questions_not_measured", "by_form")})
    cost = readings.get("2v_cost") or {}
    check("grade 2 (v): 9650 big tokens per new signal, 12900 on n2 (its retry)",
          cost.get("holds") is True and cost.get("big_tokens_per_new_signal") ==
          {"n1": 9650.0, "n2": 12900.0, "n3": 9650.0, "n4": 9650.0} and cost.get("big_tokens_per_notebook") ==
          {"n1": 19300, "n2": 25800, "n3": 19300, "n4": 19300}, cost)
    hint = (readings.get("3_hint_cost") or {}).get("per_arm") or {}
    check("grade: cost of the hints (s1 40 solved with one, s3 16 with none and 24 with one) and per form",
          hint.get("s1", {}).get("f5_solved_with") == {"0": 0, "1": 40, "2": 0, "3": 0, "4": 0} and
          hint.get("s3", {}).get("f5_solved_with") == {"0": 16, "1": 24, "2": 0, "3": 0, "4": 0} and
          report.get("per_form", {}).get("s2", {}).get("f1") ==
          {"right": 39, "wrong": 0, "ungraded": 0, "unmeasured": 1, "questions": 40} and
          report.get("per_form", {}).get("s3", {}).get("f2") ==
          {"right": 22, "wrong": 0, "ungraded": 2, "unmeasured": 0, "questions": 24} and
          report.get("f2_beside_f1", {}).get("s1", {}).get("n1") ==
          {"f1": {"questions": 10, "right": 6}, "f2": {"questions": 6, "right": 6}},
          {"hint": hint, "s2 f1": report.get("per_form", {}).get("s2", {}).get("f1")})
    check("grade: the route read (no arm dropped, nothing matched), the big tokens itemised",
          report.get("route_refusals_matched") == {} and report.get("arms_not_played") == {} and
          report.get("route_refusals") == seen.get("refusals") and "no arm dropped" in (report.get("route") or "")
          and report.get("big_tokens") == {"teacher_writes": {"n": 5, "tokens": 32500},
                                           "control": {"n1": 12800, "n2": 12800, "n3": 12800, "n4": 12800}},
          {key: report.get(key) for key in ("route_refusals_matched", "arms_not_played", "big_tokens", "route")})
    check("grade: the report carries identifiers and counts, no model text",
          not any(word in json.dumps(report, ensure_ascii=False)
                  for word in ("indice leger", "une seconde option", "zzz zzz zzz")))
    calls_main = len(STATE["calls"])
    rows = STATE["calls"]
    shapes = {"teacher": [r for r in rows if r["model"] == BARE], "sense": [r for r in rows if r["model"] == SENSE],
              "cpm": [r for r in rows if r["model"] == CPM]}
    check("requests: the teacher and the control asked under the bare name, 8192 tokens at most, no temperature",
          len(shapes["teacher"]) == 13 and all(r["status"] == 200 and r["max_tokens"] == 8192 and
          r["temperature"] is ABSENT and r["thinking"] is None and r["turns"] == 1 and r["role"] == "user"
          and r["chars"] > 40000 for r in shapes["teacher"]), shapes["teacher"][:2])
    check("requests: s1 4096 tokens with thinking, s2 512 without, s3 1536 with, temperature 0",
          sorted({(r["max_tokens"], json.dumps(r["thinking"]), r["temperature"]) for r in shapes["sense"]}) ==
          [(512, '{"enable_thinking": false}', 0.0), (4096, "null", 0.0)] and
          all(r["max_tokens"] == 1536 and r["thinking"] is None and r["temperature"] == 0.0 and r["turns"] == 1
              and r["role"] == "user" for r in shapes["cpm"]) and len(shapes["cpm"]) == 128 and
          len(shapes["sense"]) == 288 and len(STATE["seen"]) == 4, "s3 rows %d" % len(shapes["cpm"]))
    print("   %d call(s) to the fake server for the whole pass, %d s" % (calls_main, round(time.time() - started)))

    # ================================================================ 2. the ways out of the commands
    print("\n== 2. the ways out of the commands")
    STATE["mode"], STATE["seen"], STATE["writes"] = "alias", [], []
    place = room("alias")
    code, text = run(["teacher", "--go", go, "--out", place + "/Q.json"])
    data = read_json(place + "/Q.json")
    check("the bare name refused (403): asked again under the alias, 4 notebooks written",
          exit_is(code, 0) and data.get("teacher_as_called") == ALIAS and
          data.get("calls") == {"n": 5, "tokens": 26000} and data.get("stopped") is None and
          sorted(key for key, value in data.get("notebooks", {}).items() if value.get("played")) ==
          ["n1", "n2", "n3", "n4"], text[-400:])

    STATE["mode"] = "noaccess"
    code, text = run(["teacher", "--go", go, "--out", place + "/Q-noaccess.json"])
    data = read_json(place + "/Q-noaccess.json")
    check("both names refused: exit 2, window not opened, no notebook, no key in the output",
          exit_is(code, 2) and data.get("stopped") == "no-access" and data.get("notebooks") == {} and
          "window not opened" in text and "rehearsal-" not in json.dumps(data) + text, text[-400:])

    STATE["mode"], STATE["seen"], STATE["writes"] = "twofail", [], []
    code, text = run(["teacher", "--go", go, "--out", place + "/Q-twofail.json"])
    data = read_json(place + "/Q-twofail.json")
    check("the line cut twice on the first notebook: exit 6, stopped two-failed-calls, nothing played",
          exit_is(code, 6) and data.get("stopped") == "two-failed-calls" and
          data.get("notebooks", {}).get("n1", {}).get("played") is False and data.get("calls", {}).get("n") == 2 and
          "HTTP 0" in data["notebooks"]["n1"]["errors"][0], text[-400:])

    STATE["mode"], STATE["seen"], STATE["writes"] = "budget", [], []
    code, text = run(["teacher", "--go", go, "--out", place + "/Q-budget.json"])
    data = read_json(place + "/Q-budget.json")
    check("the big budget reached: exit 4, stopped budget, the notebook already written is kept",
          exit_is(code, 4) and data.get("stopped") == "budget" and data.get("calls", {}).get("n") == 1 and
          sorted(key for key, value in data.get("notebooks", {}).items() if value.get("played")) == ["n1"],
          text[-400:])

    STATE["mode"], STATE["seen"], STATE["writes"] = "alwaysoffschema", [], []
    code, text = run(["teacher", "--go", go, "--out", place + "/Q-offschema.json"])
    data = read_json(place + "/Q-offschema.json")
    check("four answers off the schema, twice each: exit 5, none played, 8 calls, two tries each",
          exit_is(code, 5) and data.get("calls", {}).get("n") == 8 and len(data.get("notebooks", {})) == 4 and
          all(not value.get("played") and value.get("calls") == 2 and value.get("errors")
              for value in data.get("notebooks", {}).values()), text[-500:])

    H5.READY_WAIT_S = 0
    code, text = run(["teacher", "--go", go_red, "--out", place + "/Q-red.json"])
    check("a red gate: exit 3, no file written",
          exit_is(code, 3) and not os.path.exists(place + "/Q-red.json"), text[-300:])
    code, text = run(["teacher", "--go", place + "/absent.json", "--out", place + "/Q-absent.json"])
    check("no recorded go: exit 3, no file written",
          exit_is(code, 3) and not os.path.exists(place + "/Q-absent.json"), text[-300:])

    STATE["mode"], STATE["health"] = "main", 503
    code, text = run(["student", "--arm", "s1", "--pass", "1", "--questions", questions,
                      "--out", place + "/notready.jsonl"])
    check("the member not ready (health 503): exit 3, no record",
          exit_is(code, 3) and not os.path.exists(place + "/notready.jsonl"), text[-300:])
    code, text = run(["student", "--arm", "s1", "--pass", "1", "--questions", place + "/Q-offschema.json",
                      "--out", place + "/nothing.jsonl"])
    check("no notebook playable: exit 5, no record",
          exit_is(code, 5) and not os.path.exists(place + "/nothing.jsonl"), text[-300:])
    STATE["health"], H5.READY_WAIT_S = 200, wait_registered

    heavy = read_json(questions)
    heavy["calls"]["tokens"] = 290000
    write_json(place + "/Q-heavy.json", heavy)
    code, text = run(["control", "--go", go, "--questions", place + "/Q-heavy.json",
                      "--out", place + "/CONTROL-heavy.jsonl"])
    path = place + "/CONTROL-heavy.jsonl"
    rows = read_lines(path) if os.path.exists(path) else []
    check("the big budget reached inside the control: stopped with its count, one notebook written, no sidecar",
          exit_is(code, 1) and "the big budget is reached: stop (2 call(s), 12800 big tokens)" in text and
          len(rows) == 13 and not os.path.exists(path + ".tokens.json"), "code %r, %d rows" % (code, len(rows)))

    # ================================================================ 3. a refused arm, matched to the journal
    print("\n== 3. an arm the route refuses, matched by the clock")
    STATE["mode"] = "refusal"
    place = room("refusal")
    path = place + "/s3-pass1.jsonl"
    code, text = run(["student", "--arm", "s3", "--pass", "1", "--questions", questions, "--out", path])
    rows = read_lines(path) if os.path.exists(path) else []
    with_text = [r for r in rows if r["form"] != "f1"]
    check("s3 against a refusing route: exit 0, 28 answers per notebook, none gradable with the text",
          exit_is(code, 0) and len(rows) == 112 and len(with_text) == 92 and
          not any(r["gradable"] for r in with_text) and len({r["id"] for r in with_text}) == 32,
          "%d rows, %d with text" % (len(rows), len(with_text)))

    def middle(r):
        moment = datetime.strptime(r["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        return moment.timestamp() + r["secs"] / 2.0

    def far(_r):
        return 4102444800.0            # 2100-01-01: a refusal outside every window

    for name, moment, matched, dropped in (("inside", middle, {"s3": 32}, True),
                                            ("outside", far, {}, False)):
        target = place + "/REPORT-%s.json" % name
        code, text = run(["grade", "--questions", questions, "--records", path, "--control", control_path,
                          "--control-tokens", control_path + ".tokens.json", "--journal",
                          journal_file(place, name, stamp, with_text, moment), "--out", target])
        report = read_json(target)
        check("journal %s the windows: %s answer(s) matched to %d question(s), s3 %s" % (
            name, "92" if matched else "no", len(matched), "dropped as not played" if dropped else "kept"),
              exit_is(code, 0) and report.get("route_refusals") == 92 and
              report.get("route_refusals_matched") == matched and
              (("s3" in (report.get("arms_not_played") or {})) == dropped) and
              (("s3" in (report.get("arms") or [])) != dropped) and
              (("the hub refused 32 of the 32 questions" not in json.dumps(report)) == (not dropped)),
              {key: report.get(key) for key in ("route_refusals_matched", "arms_not_played", "arms")})
    report = read_json(place + "/REPORT-outside.json")
    check("a refusal outside the windows leaves the arm its answers: 12 F2 ungraded, 20 F1 graded",
          report["per_form"]["s3"]["f2"] == {"right": 0, "wrong": 0, "ungraded": 12, "unmeasured": 0,
                                             "questions": 12} and report["arms"] == ["s3"] and
          report["readings"]["1i_gradable"]["per_arm_pass"]["s3 pass 1"] ==
          {"answers": 112, "gradable": 20, "share": 17.9, "not_obtained": 0},
          report.get("per_form"))
    report = read_json(place + "/REPORT-inside.json")
    check("an arm dropped leaves a report that still reads: no arm, no pass, no signal, no crash",
          report.get("arms") == [] and report.get("passes") == [] and report.get("tokens_per_arm") == {} and
          report["readings"]["2iv_signals"]["retained"] == [] and report.get("verdict") in ("REJET", "INCONCLUSIF"),
          {key: report.get(key) for key in ("arms", "passes", "verdict")})

    # ================================================================ the end
    server.shutdown()
    check("every call carried a bearer read through the replaced .env reader; no real key exists here",
          STATE["auth_ok"] == len(STATE["calls"]) and STATE["auth_bad"] == 0,
          "%d ok, %d without" % (STATE["auth_ok"], STATE["auth_bad"]))
    models = {}
    for row in STATE["calls"]:
        models[row["model"]] = models.get(row["model"], 0) + 1
    check("no call left the process: every model named is one of the fake ones",
          set(models) <= {BARE, ALIAS, SENSE, CPM}, models)
    failed = [item for item in CHECKS if not item["ok"]]
    payload = {"generated_at": since(), "launcher_sha256": PIN, "checks": len(CHECKS),
               "failed": len(failed), "seconds": round(time.time() - started, 1),
               "calls_to_the_fake_server": len(STATE["calls"]), "calls_by_model": models,
               "results": CHECKS, "commands": LOG}
    write_json(os.path.join(args.out, "REHEARSAL.json"), payload)
    print("\n%d check(s), %d failed, %d call(s) to the fake server, %d s - REHEARSAL.json"
          % (len(CHECKS), len(failed), len(STATE["calls"]), payload["seconds"]))
    return 1 if failed else 0


def journal_file(place, name, stamp, with_text, moment):
    """A journal in the shape `journal-check` writes, built from the records' own clocks."""
    target = place + "/JOURNAL-%s.json" % name
    write_json(target, {"since": stamp, "read_at": since(), "refusals": len(with_text),
                        "refusal_times": [moment(r) for r in with_text], "docker_exit": 0, "lines": []})
    return target


if __name__ == "__main__":
    sys.exit(main())
