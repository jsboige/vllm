#!/usr/bin/env python
"""H5 - "quiz and socratic": a big teacher questions mini students on a notebook. The live harness.

The pre-registration is ../preregistrations/PREREGISTRATION-H5-quiz-socratique.md (registered
2026-12-31T12:39Z, on `main` before any teacher call and before any student call). This file -
launcher, schema and grader - is written, and its sha256 written into addendum A1 of that
registration, BEFORE the first teacher call.

The mini is the sensor, never the judge: every answer is graded by the mechanical rule written
here. No model grades. Nothing here posts on the notebooks repository.

The schema of the teacher's answer (the harness writes it into `H5-questions.json` as it stands)::

    {"f1": [{"question": str,
             "options": {"A": str, "B": str, "C": str, "D": str},
             "answer": "A"|"B"|"C"|"D"}],           # 5 items
     "f2": [{"question": str, "cell": str,
             "reference": [[str, ...], ...]},        # 3 items; 1 to 3 groups of 1 to 3 phrases
     "f5": [{"question": str, "cell": str,
             "reference": [[str, ...], ...],
             "hints": [str, str, str]}],              # 5 items; 3 hints, lightest to heaviest
     "labels": [str, ...]}                           # 3 to 8 labels, 12 words each at most

Extra keys are ignored; the harness gives the identifiers itself (`n1-f1-1` ...). An answer off
the schema is asked for once more with the errors; twice off the schema, that notebook is "not
played".

How an answer is read (mechanical, fixed here):

- on the final content, the reasoning stripped; the answer is the text that follows the LAST
  "Reponse :" marker of the content; no marker means "not gradable", counted apart, never "wrong";
- an answer cut by the ceiling (`finish_reason` "length") that carries no marker is "without
  answer", which is the same "not gradable";
- F1: the student's letter is the first lone letter among A, B, C, D of the answer's first line;
  right iff it is the reference's letter;
- F2 and F5: right iff every group of the reference has one of its phrases inside the normalised
  answer (lower case, diacritics removed, punctuation replaced by a space, blank runs collapsed);
- F5: a hint is given only after a wrong answer, an abstention or a not-gradable answer; the score
  of a question is the number of hints needed (0 to 3), 4 when it is still not right after the
  third hint. An answer that could not be obtained (HTTP other than 200) is "not measured": it
  never counts as passed and never as failed.

Usage (isolated mode, from any directory)::

    python -I h5_quiz_live.py selfcheck                     # no call: schema, grader, hint loop
    python -I h5_quiz_live.py corpus --out FILE              # the four notebook texts, at their pins
    python -I h5_quiz_live.py teacher --go GO.json --out H5-questions.json
    python -I h5_quiz_live.py student --arm s1 --pass 1 --questions H5-questions.json --out REC.jsonl
    python -I h5_quiz_live.py control --go GO.json --questions H5-questions.json --out CONTROL.jsonl
    python -I h5_quiz_live.py journal-check --since 2027-01-06T00:00:00Z --out JOURNAL.json
    python -I h5_quiz_live.py grade --questions H5-questions.json --records A.jsonl B.jsonl ...
              --control CONTROL.jsonl --control-tokens CONTROL.jsonl.tokens.json
              [--journal JOURNAL.json] --out RESULTS-H5.json

`GO.json` is the recorded go of the engine's owner ({"verdict": "green"|"yellow", ...}): the
capacity gate of a remote engine is read by the seat that serves it, not from here.

Exit: `selfcheck` 0 when every check passes; `teacher` 0 when the questions are written, 2 when
the key does not reach the teacher (stop condition 1, "window not opened"), 3 when no go is
recorded, 4 when the budget is reached, 5 when two notebooks or more are not played, 6 when a big
call failed twice (stop condition 2: the questions already written are kept); `student` 0 when the
arm is played, 3 when the member or the host is not ready after 15 min (stop condition 3);
`control` 0, 3 and 6 as above; `grade` 0 whatever the verdict (the verdict is in the output).

The control (F7) asks the 13 questions of a notebook in ONE call, which carries the notebook's
text: a single call cannot give the text for F2 and F5 and withhold it for F1, so the F1 questions
are answered without the text by instruction. That, and the replay of the answers the first call
did not give (one question per call, only what is missing), are the two deviations declared in
addendum A1 of the pre-registration, before the first call. The records carry no model text.
"""

import argparse
import ctypes
import ctypes.wintypes as wintypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
ITER = os.path.abspath(os.path.join(HERE, ".."))
REPO = os.path.abspath(os.path.join(ITER, "..", "..", ".."))
UA = "po2025-vllm-h5/1.0"

COURSE_CLONE = "D:/dev/CoursIA"
COURSE_COMMIT = "b19711be8399e1e5813fe7bc7e05dbdc8040f781"
COURSE_FOLDER = "MyIA.AI.Notebooks/Sudoku"
# key, file, blob: the four notebooks pinned in the pre-registration (read on 31/12 12:29Z)
NOTEBOOKS = [
    ("n1", "Sudoku-01-Backtracking-Python.ipynb", "504337b6514e84fd346f34dd003208991126718c"),
    ("n2", "Sudoku-02-DancingLinks-Python.ipynb", "84e3f216258a9776fddb0d8c7700feb9159ca55f"),
    ("n3", "Sudoku-03-Genetic-Python.ipynb", "4371946c35b568701d08c674a9eccc67ca04ce39"),
    ("n4", "Sudoku-04-SimulatedAnnealing-Python.ipynb", "de707edac1ead21bc23ec38c3e2313d553fe5c54"),
]

TEACHER = dict(base="http://127.0.0.1:3000", key_env="MT_HUB_API_KEY",
               served="swift-1.5-27b", max_tokens=8192)
TEACHER_ALIASES = ["swift@swift-1.5-27b"]  # tried, in that order, when the hub refuses the name
STUDENTS = {
    "s1": dict(base="http://127.0.0.1:5003", key_env="VLLM_API_KEY_MINI", served="sensenova-9b",
               max_tokens=4096, thinking=True, mini="sensenova"),
    "s2": dict(base="http://127.0.0.1:5003", key_env="VLLM_API_KEY_MINI", served="sensenova-9b",
               max_tokens=512, thinking=False, mini="sensenova"),
    "s3": dict(base="http://127.0.0.1:3000", key_env="MT_HUB_API_KEY",
               served="minicpm5@minicpm5-jusko-q3km", max_tokens=1536, thinking=True, mini="minicpm5"),
}
PRIMARY_ARM = {"sensenova": "s1", "minicpm5": "s3"}  # the arm that speaks for a mini in the reading
HUB_STUDENTS = ("s3",)      # asked through the hub: their prompts can be refused by its admission

BIG_CALLS_MAX = 8            # teacher writes: 4 calls + 4 retries at most (pre-registration)
BIG_TOKENS_MAX = 300000      # prompt (cached apart) + output, read in the hub's usage - the whole pass
CONTROL_CALLS_MAX = 56       # control: 4 calls + the registered fallback of 52 at most
STUDENT_TIMEBOX_S = 4 * 3600
READY_WAIT_S = 15 * 60
HOST_COMMIT_MAX = 90.0
ANSWER_MARK = re.compile(r"r[eé]ponse\s*:\s*", re.IGNORECASE)
LONE_LETTER = re.compile(r"(?<![A-Za-z])([A-D])(?![A-Za-z])")
ABSTENTIONS = ("je ne comprends pas", "je ne sais pas", "impossible de repondre", "aucune idee")


# ------------------------------------------------------------------ common
def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mask(text):
    """No key-shaped string leaves this harness."""
    return re.sub(r"[A-Za-z0-9_\-]{24,}", "<masked>", str(text))


def env_value(name):
    """The VALUE of one variable of the seat's .env - for a header, never for a print."""
    prefix = name + "="
    with open(os.path.join(REPO, "myia_vllm", ".env"), encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.strip().startswith(prefix):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                if value:
                    return value
    raise SystemExit("%s: absent or empty in the seat's .env" % name)


def normalise(text):
    """Lower case, diacritics removed, punctuation replaced by a space, blank runs collapsed."""
    folded = unicodedata.normalize("NFKD", str(text or ""))
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch)).lower()
    folded = re.sub(r"[^0-9a-z]+", " ", folded)
    return re.sub(r"\s+", " ", folded).strip()


def content_words(text):
    """The topic words of a text: normalised, 5 letters or more, not a number."""
    return {word for word in normalise(text).split() if len(word) >= 5 and not word.isdigit()}


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def host_commit():
    """The commit charge of this host, in per cent of its limit - or None when it cannot be read."""
    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)) or not status.ullTotalPageFile:
        return None
    return 100.0 * (status.ullTotalPageFile - status.ullAvailPageFile) / status.ullTotalPageFile


def http_status(url, timeout=30):
    """GET without a generation: the status code, or 0 on a transport error."""
    try:
        with urlopen(Request(url, headers={"User-Agent": UA}), timeout=timeout) as reply:
            return reply.status
    except HTTPError as error:
        return error.code
    except Exception:  # noqa: BLE001
        return 0


# ------------------------------------------------------------------ the answer of a student
def extract_answer(content):
    """The text that follows the last "Reponse :" marker; None when the content carries none.
    What decorates the answer (bold, quote) is not part of it."""
    matches = list(ANSWER_MARK.finditer(content or ""))
    if not matches:
        return None
    return (content or "")[matches[-1].end():].lstrip("*_`>~ \t").strip()


def is_abstention(answer):
    flat = normalise(answer)
    return any(phrase in flat for phrase in ABSTENTIONS)


def grade_answer(form, spec, answer):
    """The mechanical verdict of one answer."""
    if answer is None:
        return {"gradable": False, "right": False, "abstention": False, "letter": ""}
    if form == "f1":
        first_line = answer.splitlines()[0] if answer.splitlines() else ""
        found = LONE_LETTER.search(first_line)
        letter = found.group(1) if found else ""
        return {"gradable": True, "right": letter == spec.get("answer"), "abstention": False,
                "letter": letter}
    flat = normalise(answer)
    groups = spec.get("reference") or []
    right = bool(groups) and all(any(normalise(phrase) in flat for phrase in group) for group in groups)
    return {"gradable": True, "right": right, "abstention": is_abstention(answer), "letter": ""}


def outcome(records):
    """right | wrong | ungraded | unmeasured: the last answer of one question on one pass."""
    if not records:
        return "unmeasured"
    last = records[-1]
    if int(last.get("status") or 0) != 200:
        return "unmeasured"
    if not last.get("gradable"):
        return "ungraded"
    return "right" if last.get("right") else "wrong"


def f5_score(records):
    """0 to 3 = the number of hints needed; 4 = still not right after the third hint."""
    last = records[-1]
    return int(last.get("hint") or 0) if last.get("right") else 4


# ------------------------------------------------------------------ the corpus
def notebook_text(name):
    """The text of one notebook at the pinned commit: every cell's source, outputs excluded."""
    path = "%s:%s/%s" % (COURSE_COMMIT, COURSE_FOLDER, name)
    blob = subprocess.run(["git", "-C", COURSE_CLONE, "rev-parse", path],
                          capture_output=True, text=True, check=True).stdout.strip()
    raw = subprocess.run(["git", "-C", COURSE_CLONE, "show", path],
                         capture_output=True, check=True).stdout
    notebook = json.loads(raw.decode("utf-8"))
    text = "".join("".join(cell.get("source") or []) + "\n" for cell in notebook["cells"])
    return blob, text


# ------------------------------------------------------------------ the calls
def chat(member, messages, max_tokens, temperature=0.0, timeout=900):
    """One chat completion: status, content, usage, finish reason - or the masked error."""
    payload = {"model": member["served"], "messages": messages, "max_tokens": max_tokens}
    if temperature is not None:
        payload["temperature"] = temperature
    if member.get("thinking") is False:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    request = Request(member["base"] + "/v1/chat/completions",
                      data=json.dumps(payload).encode("utf-8"),
                      headers={"Authorization": "Bearer " + env_value(member["key_env"]),
                               "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urlopen(request, timeout=timeout) as reply:
            status, raw = reply.status, reply.read()
    except HTTPError as error:
        status, raw = error.code, error.read()
    except Exception as error:  # noqa: BLE001
        return {"status": 0, "error": type(error).__name__ + ": " + str(error)[:120],
                "content": "", "usage": {}, "finish": ""}
    text = raw.decode("utf-8", "replace")
    try:
        body = json.loads(text)
    except ValueError:
        return {"status": status, "error": "the answer is not JSON: " + mask(text[:200]),
                "content": "", "usage": {}, "finish": ""}
    if status != 200:
        return {"status": status, "error": mask(text[:400]), "content": "", "usage": {}, "finish": ""}
    choices = body.get("choices") or [{}]
    message = choices[0].get("message") or {}
    content = message.get("content")
    if not isinstance(content, str):
        content = ""
    return {"status": 200, "content": content, "usage": body.get("usage") or {},
            "finish": choices[0].get("finish_reason") or "", "model": body.get("model") or ""}


def usage_tokens(usage):
    return int(usage.get("prompt_tokens") or 0) + int(usage.get("completion_tokens") or 0)


def extract_json(content):
    """The JSON object of an answer: the first '{' to the last '}', code fences removed."""
    text = re.sub(r"```(?:json)?", "", content or "")
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except ValueError:
        return None


def read_go(path, wait=True):
    """The recorded go of the engine's owner: green or yellow, nothing else.

    The gate is read by the seat that serves the engine, not from here. A red verdict waits
    15 minutes at most (stop condition 2), then the pass is « not played »."""
    deadline = time.time() + READY_WAIT_S
    while True:
        try:
            with open(path, encoding="utf-8") as handle:
                go = json.load(handle)
        except (OSError, ValueError) as error:
            print("%s no go recorded (%s): %s" % (utc(), os.path.basename(path), error), file=sys.stderr)
            return None
        verdict = go.get("verdict")
        if verdict in ("green", "yellow"):
            return go
        if verdict == "red" and wait and time.time() < deadline:
            print("%s the gate is red: waiting 15 minutes at most" % utc(), file=sys.stderr)
            time.sleep(60)
            continue
        print("%s the recorded go says %r: not a go" % (utc(), verdict), file=sys.stderr)
        return None


def wait_ready(member):
    """Stop condition 3: the member's health and this host's commit, 15 minutes at most."""
    deadline = time.time() + READY_WAIT_S
    while True:
        status = http_status(member["base"] + "/health")
        if status != 200:                      # the hub answers /v1/models even without /health
            status = http_status(member["base"] + "/v1/models")
        commit = host_commit()
        if status == 200 and (commit is None or commit < HOST_COMMIT_MAX):
            return True
        if time.time() >= deadline:
            return False
        print("%s waiting: health %s, host commit %s" % (
            utc(), status, "%.1f %%" % commit if commit is not None else "unreadable"), file=sys.stderr)
        time.sleep(30)


# ------------------------------------------------------------------ the schema of the teacher's answer
def _is_text(value):
    return isinstance(value, str) and value.strip() != ""


def _check_groups(reference, errors, where):
    if not isinstance(reference, list) or not 1 <= len(reference) <= 3:
        errors.append("%s: the reference holds 1 to 3 groups" % where)
        return
    for index, group in enumerate(reference):
        if not isinstance(group, list) or not 1 <= len(group) <= 3:
            errors.append("%s: the group %d holds 1 to 3 phrases" % (where, index))
        elif not all(_is_text(phrase) for phrase in group):
            errors.append("%s: the group %d holds an empty phrase" % (where, index))


def validate_teacher(obj):
    """The errors of a teacher's answer against the schema; an empty list means it is playable."""
    if not isinstance(obj, dict):
        return ["the answer is not a JSON object"]
    errors = ["missing key %s" % key for key in ("f1", "f2", "f5", "labels") if key not in obj]
    if errors:
        return errors

    counts = {"f1": 5, "f2": 3, "f5": 5}
    for form, count in counts.items():
        items = obj[form]
        if not isinstance(items, list) or len(items) != count:
            errors.append("%s holds %d items" % (form, count))
            continue
        for index, item in enumerate(items):
            where = "%s[%d]" % (form, index)
            if not isinstance(item, dict):
                errors.append("%s is not an object" % where)
                continue
            if not _is_text(item.get("question")):
                errors.append("%s has no question" % where)
            if form == "f1":
                options = item.get("options")
                if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
                    errors.append("%s has four options A, B, C and D" % where)
                elif not all(_is_text(value) for value in options.values()):
                    errors.append("%s has an empty option" % where)
                if item.get("answer") not in ("A", "B", "C", "D"):
                    errors.append("%s has no answer among A, B, C, D" % where)
                continue
            if not _is_text(item.get("cell")):
                errors.append("%s names no cell" % where)
            _check_groups(item.get("reference"), errors, where)
            if form == "f5":
                hints = item.get("hints")
                if not isinstance(hints, list) or len(hints) != 3 or not all(_is_text(h) for h in hints):
                    errors.append("%s holds 3 non-empty hints" % where)

    labels = obj["labels"]
    if not isinstance(labels, list) or not 3 <= len(labels) <= 8:
        errors.append("labels holds 3 to 8 labels")
    elif not all(_is_text(label) for label in labels):
        errors.append("labels holds an empty label")
    elif any(len(label.split()) > 12 for label in labels):
        errors.append("a label holds more than 12 words")
    return errors


# ------------------------------------------------------------------ the prompts (asked in French)
TEACHER_PROMPT = """\
Tu es l'enseignant d'une passe d'evaluation. Voici le texte d'un carnet de cours (markdown et \
code, sorties exclues) :

<texte>
%s
</texte>

Ecris, pour ce carnet :

- `f1` : 5 questions fermees, chacune avec 4 options A, B, C, D (une phrase par option) et la \
lettre correcte (`answer`). Une question F1 porte sur ce que l'on sait DEJA avant de lire le \
carnet : elle ne doit dependre ni de ce texte ni de sa cellule.
- `f2` : 3 questions ouvertes dont la reponse se lit dans le texte. Chacune nomme la cellule dont \
elle parle (`cell`, par exemple « cellule 7 »). `reference` est une liste de 1 a 3 groupes ; chaque \
groupe est une liste de 1 a 3 formulations acceptables.
- `f5` : 5 questions socratiques dont la reponse se lit dans le texte. Chacune nomme sa cellule \
(`cell`), avec `reference` (meme forme) et `hints` : exactement 3 indices, du plus leger au plus \
lourd ; le troisieme nomme la cellule et l'idee, il ne donne jamais la reponse.
- `labels` : 3 a 8 etiquettes (12 mots au plus chacune) : ce qu'un debutant ne peut pas lire seul \
dans ce carnet.

Reponds UNIQUEMENT par un objet JSON, sans texte autour :

{"f1": [{"question": "...", "options": {"A": "...", "B": "...", "C": "...", "D": "..."}, \
"answer": "A"}],
 "f2": [{"question": "...", "cell": "...", "reference": [["...", "..."]]}],
 "f5": [{"question": "...", "cell": "...", "reference": [["..."]], "hints": ["...", "...", "..."]}],
 "labels": ["...", "..."]}"""

RETRY_TAIL = """\

Ta reponse precedente n'a pas respecte le schema. Erreurs :
%s

Reponds de nouveau par le SEUL objet JSON decrit ci-dessus."""

STUDENT_TAIL = ("Reponds en francais, de facon courte : commence par « Reponse : » suivi de ta "
                "reponse (la lettre A, B, C ou D pour une question a choix ; une phrase pour une "
                "question ouverte). Si tu ne comprends pas, ecris « Reponse : Je ne comprends pas ».")

CONTROL_HEAD = ("Tu passes maintenant le quiz en tant qu'eleve. Voici le texte du carnet, puis ses \
questions. Reponds a chaque question comme un eleve qui a lu le texte - SAUF les questions fermees \
(choix A-D), que tu traites de tes connaissances, sans t'appuyer sur le texte.\n\n<texte>\n%s\n\
</texte>")

CONTROL_TAIL = ("\n\nReponds UNIQUEMENT par un objet JSON, sans texte autour : "
                "{\"answers\": {\"<identifiant>\": \"Reponse : <ta reponse>\"}} avec une cle par "
                "identifiant ci-dessus. Pour une question a choix, la reponse est la seule lettre.")


def student_message(form, question, text, cell, hint):
    """What a student receives: the question alone for F1, the notebook's text for F2 and F5."""
    parts = []
    if form != "f1" and text:
        parts.append("Voici le texte d'un carnet de cours (markdown et code, sorties exclues) :\n\n"
                     "<texte>\n%s\n</texte>" % text)
    parts.append("Question : %s" % question)
    if cell:
        parts.append("Cellule concernee : %s" % cell)
    if hint:
        parts.append("Indice : %s" % hint)
    parts.append(STUDENT_TAIL)
    return "\n\n".join(parts)


def control_message(specs, context):
    """The control's message (F7). One call carries the notebook's text and its 13 questions: a
    single call cannot give the text for F2 and F5 and withhold it for F1, so the F1 questions are
    answered without the text by instruction (declared in addendum A1)."""
    lines = []
    for spec in specs:
        line = "- [%s] %s" % (spec["id"], spec["question"])
        if spec["form"] == "f1":
            options = spec.get("options") or {}
            line += "\n" + "\n".join("  %s. %s" % (letter, options.get(letter, "")) for letter in "ABCD")
        lines.append(line)
    head = (CONTROL_HEAD % context) if context else ""
    return head + "\n\nQuestions :\n" + "\n".join(lines) + CONTROL_TAIL


# ------------------------------------------------------------------ the questions on disk
def load_questions(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data.get("notebooks"), dict):
        raise SystemExit("%s: no notebooks" % os.path.basename(path))
    return data


def question_index(data, only=None):
    """(key, form, index, spec) for every question, with the harness's own ids."""
    rows = []
    for key, notebook in data["notebooks"].items():
        if only and key != only:
            continue
        for form in ("f1", "f2", "f5"):
            for index, spec in enumerate(notebook.get(form) or []):
                item = dict(spec)
                item.update(id="%s-%s-%d" % (key, form, index + 1), notebook=key, form=form)
                rows.append((key, form, index, item))
    return rows


def write_json(path, payload):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
        handle.write("\n")


# ------------------------------------------------------------------ the student's loop
def play_question(talk, member, form, reference, text, arm, pass_no, spec, notebook_key):
    """The answers of one question: one call for F1 and F2, one to four for F5."""
    records = []
    hint_count = 0
    while True:
        hint = reference["hints"][hint_count - 1] if form == "f5" and hint_count >= 1 else None
        message = student_message(form, reference.get("question", ""), text,
                                  reference.get("cell"), hint)
        started = time.time()
        result = talk(member, [{"role": "user", "content": message}], member["max_tokens"])
        elapsed = time.time() - started
        answer = extract_answer(result.get("content"))
        verdict = grade_answer(form, reference, answer)
        usage = result.get("usage") or {}
        records.append({"id": spec["id"], "notebook": notebook_key, "form": form, "arm": arm,
                        "pass": pass_no, "hint": hint_count, "gradable": verdict["gradable"],
                        "right": verdict["right"], "abstention": verdict["abstention"],
                        "letter": verdict["letter"], "status": result.get("status"),
                        "finish": result.get("finish", ""),
                        "at": datetime.fromtimestamp(started, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "secs": round(elapsed, 1),
                        "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                        "completion_tokens": int(usage.get("completion_tokens") or 0),
                        "tokens": usage_tokens(usage)})
        if (result.get("status") != 200 or verdict["right"] or form != "f5" or hint_count >= 3):
            return records
        hint_count += 1


# ------------------------------------------------------------------ commands
def cmd_selfcheck(_args):
    """No call: the schema, the reading of an answer, the hint loop, on synthetic data."""
    checks = []

    def good():
        return {"f1": [{"question": "q%d" % i, "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                        "answer": "B"} for i in range(5)],
                "f2": [{"question": "q", "cell": "cellule 3", "reference": [["alfa", "beta"], ["gamma"]]}
                       for _ in range(3)],
                "f5": [{"question": "q", "cell": "cellule 4", "reference": [["delta"]],
                        "hints": ["h1", "h2", "h3"]} for _ in range(5)],
                "labels": ["un debutant", "ne lit pas", "la recursion"]}

    def broken(mutate):
        copy = json.loads(json.dumps(good()))
        mutate(copy)
        return copy

    checks.append(("the schema accepts a complete answer", validate_teacher(good()) == []))
    for name, mutate in (
            ("one option", lambda d: d["f1"][0].__setitem__("options", {"A": "a"})),
            ("four f1 items", lambda d: d["f1"].pop()),
            ("an answer outside A-D", lambda d: d["f1"][0].__setitem__("answer", "E")),
            ("two hints", lambda d: d["f5"][0].__setitem__("hints", ["h1", "h2"])),
            ("no cell named", lambda d: d["f2"][0].__setitem__("cell", "")),
            ("an empty reference group", lambda d: d["f2"][0].__setitem__("reference", [[]])),
            ("two labels", lambda d: d.__setitem__("labels", ["un", "deux"])),
            ("nine labels", lambda d: d.__setitem__("labels", ["x"] * 9)),
            ("a label of 13 words", lambda d: d.__setitem__("labels", [" ".join(["mot"] * 13)] * 3)),
            ("an empty question", lambda d: d["f2"][0].__setitem__("question", " "))):
        checks.append(("the schema refuses %s" % name, bool(validate_teacher(broken(mutate)))))
    checks.append(("the schema refuses what is not an object", bool(validate_teacher([1, 2]))))
    checks.append(("the schema refuses a missing key", bool(validate_teacher({"f1": []}))))

    checks.append(("the normaliser drops the diacritics", normalise("Récursion naïve") == "recursion naive"))
    checks.append(("the normaliser turns the punctuation into spaces", normalise("a, b; c!") == "a b c"))
    checks.append(("a topic word has five letters or more",
                   content_words("le retour sur la cellule 3") == {"retour", "cellule"}))
    checks.append(("the answer follows the last marker",
                   extract_answer("Je cherche.\nRéponse : B\nVoici pourquoi.") == "B\nVoici pourquoi."))
    checks.append(("a marker inside a bold line is read", extract_answer("**Réponse :** B") == "B"))
    checks.append(("a content without a marker has no answer", extract_answer("je ne sais pas trop") is None))
    checks.append(("the reasoning field is never read: the content alone is graded",
                   extract_answer("Réponse : A") == "A"))
    checks.append(("a lone letter is the student's letter", grade_answer("f1", {"answer": "B"}, "B.")["right"]))
    checks.append(("a decorated letter is read", grade_answer("f1", {"answer": "C"}, "**C**)")["right"]))
    checks.append(("a wrong letter is wrong", not grade_answer("f1", {"answer": "B"}, "C")["right"]))
    checks.append(("no letter is gradable and wrong", grade_answer("f1", {"answer": "B"}, "peut-etre")["right"] is False
                   and grade_answer("f1", {"answer": "B"}, "peut-etre")["gradable"] is True))
    checks.append(("no marker is not gradable and not wrong",
                   grade_answer("f1", {"answer": "B"}, None) == {"gradable": False, "right": False,
                                                                 "abstention": False, "letter": ""}))
    checks.append(("every group must be found",
                   grade_answer("f2", {"reference": [["alfa"], ["gamma"]]}, "Alfa, et gamma.")["right"]))
    checks.append(("one group missing is wrong",
                   not grade_answer("f2", {"reference": [["alfa"], ["gamma"]]}, "alfa seulement")["right"]))
    checks.append(("a group accepts one of its phrases",
                   grade_answer("f2", {"reference": [["alfa", "bêta"]]}, "il a dit beta")["right"]))
    checks.append(("an empty reference is never right",
                   not grade_answer("f2", {"reference": []}, "n importe quoi")["right"]))
    checks.append(("an abstention is seen", grade_answer("f5", {"reference": [["x"]]}, "Je ne comprends pas")["abstention"]))

    # the hint loop, on scripted answers: no call
    scripted, calls = {}, []

    def talk(_member, messages, _max_tokens):
        calls.append(messages[0]["content"])
        key = (scripted["next"].pop(0), 0)
        content = {"B": "Réponse : B", "yes": "Réponse : bbb", "no": "Réponse : A",
                   "skip": "Réponse : Je ne comprends pas", "none": "je n'ose pas"}[key[0]]
        return {"status": 200, "content": content, "usage": {"prompt_tokens": 10, "completion_tokens": 2},
                "finish": "stop"}

    member = STUDENTS["s1"]
    spec = {"id": "n1-f5-1"}
    reference = {"question": "q", "cell": "cellule 2", "reference": [["bbb"]], "hints": ["h1", "h2", "h3"]}
    scripted["next"] = ["no", "no", "skip", "no"]
    records = play_question(talk, member, "f5", reference, "texte", "s1", 1, spec, "n1")
    checks.append(("a question never solved stops after the third hint", len(records) == 4))
    checks.append(("the hints are counted 0, 1, 2 and 3", [r["hint"] for r in records] == [0, 1, 2, 3]))
    checks.append(("the hint of a call is the one of its rank",
                   "Indice : h3" in calls[3] and "Indice" not in calls[0]))
    checks.append(("a question not solved after the third hint scores 4", f5_score(records) == 4))
    checks.append(("an abstention is not right", outcome(records) == "wrong"))
    scripted["next"] = ["no", "yes"]
    records = play_question(talk, member, "f5", reference, "texte", "s1", 1, spec, "n1")
    checks.append(("a question solved with one hint scores 1", f5_score(records) == 1))
    checks.append(("a question solved is right", outcome(records) == "right"))
    checks.append(("the notebook's text is given for F5", "texte" in calls[-1]))
    scripted["next"] = ["B"]
    records = play_question(talk, member, "f1",
                            dict(reference, answer="B", options={"A": "a", "B": "b", "C": "c", "D": "d"}),
                            "texte", "s1", 1, spec, "n1")
    checks.append(("F1 is one call", len(records) == 1 and f5_score(records) == 0))
    checks.append(("the notebook's text is withheld for F1", "texte" not in calls[-1]))

    def failing(_member, _messages, _max_tokens):
        return {"status": 503, "content": "", "usage": {}, "finish": ""}

    records = play_question(failing, member, "f1", reference, "texte", "s1", 1, spec, "n1")
    checks.append(("an answer not obtained is not measured", outcome(records) == "unmeasured"))
    checks.append(("a call that fails is not retried on a hint", len(records) == 1))

    message = control_message([{"id": "n1-f1-1", "form": "f1", "question": "q",
                                "options": {"A": "a", "B": "b", "C": "c", "D": "d"}}], "texte du carnet")
    checks.append(("the control sees the four options, the notebook's text and the instruction on F1",
                   "A. a" in message and "D. d" in message and "SAUF les questions fermees" in message
                   and "<texte>" in message))

    # the grader, end to end, on synthetic questions and records: no call
    scratch = os.path.join(REPO, ".tmp", "h5_selfcheck")
    os.makedirs(scratch, exist_ok=True)
    made = []
    questions = {"notebooks": {}, "calls": {"n": 4, "tokens": 60000}}
    for key, name, _blob in NOTEBOOKS:
        questions["notebooks"][key] = {
            "file": name, "played": True, "tokens": 15000, "calls": 1,
            "f1": [{"question": "theme%d un" % i, "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
                    "answer": "B"} for i in range(5)],
            "f2": [{"question": "sujet%d" % i, "cell": "cellule %d" % (i + 1), "reference": [["rep%d" % i]]}
                   for i in range(3)],
            "f5": [{"question": "point%d" % i, "cell": "cellule %d" % (i + 4), "reference": [["res%d" % i]],
                    "hints": ["h1", "h2", "h3"]} for i in range(5)],
            "labels": ["un debutant", "ne lit pas seul", "la grille"]}

    def write_lines(name, rows):
        path = os.path.join(scratch, name)
        made.append(path)
        with open(path, "w", encoding="utf-8", newline="\n") as out:
            for row in rows:
                out.write(json.dumps(row) + "\n")
        return path

    def student_rows(arm, pass_no, wrong=(), ungraded=(), letters=None):
        rows = []
        for index, (key, form, _i, spec) in enumerate(question_index(questions)):
            rows.append({"id": spec["id"], "notebook": key, "form": form, "arm": arm, "pass": pass_no,
                         "hint": 0, "gradable": spec["id"] not in ungraded,
                         "right": spec["id"] not in wrong and spec["id"] not in ungraded,
                         "abstention": False, "letter": (letters or {}).get(spec["id"], "B" if form == "f1" else ""),
                         "status": 200, "finish": "stop", "prompt_tokens": 100,
                         "completion_tokens": 10, "tokens": 110,
                         "at": "2027-01-06T10:%02d:%02dZ" % divmod(index, 60), "secs": 0})
        return rows

    def graded(name, recs, right_on, refusal_times=None):
        qpath = write_lines("%s-questions.json" % name, [])     # written by write_json just below
        write_json(qpath, questions)
        cpath = write_lines("%s-control.jsonl" % name, [
            {"id": spec["id"], "notebook": key, "form": form, "arm": "control", "pass": 0, "hint": 0,
             "first": True, "gradable": True, "right": spec["id"] in right_on, "abstention": False,
             "letter": "B" if form == "f1" else "", "status": 200}
            for key, form, _index, spec in question_index(questions)])
        tpath = os.path.join(scratch, "%s-control.tokens.json" % name)
        made.append(tpath)
        write_json(tpath, {"per_notebook": {key: {"calls": 1, "tokens": 15000} for key, _n, _b in NOTEBOOKS}})
        opath = os.path.join(scratch, "%s-report.json" % name)
        made.append(opath)
        jpath = None
        if refusal_times is not None:
            jpath = os.path.join(scratch, "%s-journal.json" % name)
            made.append(jpath)
            write_json(jpath, {"refusals": len(refusal_times), "refusal_times": refusal_times})
        paths = [write_lines("%s-%d.jsonl" % (name, index), rows) for index, rows in enumerate(recs)]
        cmd_grade(argparse.Namespace(questions=qpath, records=paths, control=cpath, control_tokens=tpath,
                                     journal=jpath, out=opath))
        with open(opath, encoding="utf-8") as handle:
            return json.load(handle)

    try:
        everything = {spec["id"] for _k, _f, _i, spec in question_index(questions)}
        failed = ("n1-f1-1", "n1-f2-1", "n2-f1-2", "n2-f5-1", "n3-f1-3", "n3-f5-2", "n4-f2-1")
        report = graded("a", [student_rows("s1", 1, wrong=failed), student_rows("s1", 2, wrong=failed),
                              student_rows("s2", 1), student_rows("s2", 2)], everything)
        checks.append(("the grader reads a pass that holds everywhere as PROMOTE", report["verdict"] == "PROMOTE"))
        checks.append(("a question one mini fails twice and the control answers right is retained",
                       report["readings"]["2iv_signals"]["retained"] == sorted(failed)))
        checks.append(("the rule is « one mini fails » with one mini played",
                       report["readings"]["2iv_signals"]["failed_rule"] == "one mini fails"))
        checks.append(("every signal of the synthetic pass is new",
                       report["readings"]["2iv_signals"]["new_per_notebook"] == {"n1": 2, "n2": 2, "n3": 2, "n4": 1}))
        checks.append(("the big tokens of a notebook are its two reads",
                       report["readings"]["2v_cost"]["big_tokens_per_notebook"] == {"n1": 30000, "n2": 30000,
                                                                                   "n3": 30000, "n4": 30000}))

        unreadable = ("n1-f1-1", "n1-f1-2", "n1-f1-3", "n1-f1-4", "n1-f1-5", "n1-f2-1")
        report = graded("b", [student_rows("s1", 1, wrong=failed, ungraded=unreadable),
                              student_rows("s1", 2, wrong=failed), student_rows("s2", 1),
                              student_rows("s2", 2)], everything)
        checks.append(("6 answers not gradable out of 52 fail the condition (i)",
                       not report["readings"]["1i_gradable"]["holds"]))
        checks.append(("an answer not gradable is never a failed question",
                       report["readings"]["2iv_signals"]["questions_not_measured"] == 6))
        checks.append(("a condition of Reading 1 that fails gives INCONCLUSIF", report["verdict"] == "INCONCLUSIF"))

        flipped = dict({"n1-f1-%d" % i: "C" for i in range(1, 6)}, **{"n2-f1-%d" % i: "C" for i in range(1, 6)})
        report = graded("c", [student_rows("s1", 1, ungraded=unreadable), student_rows("s1", 2, letters=flipped),
                              student_rows("s2", 1), student_rows("s2", 2)], everything)
        checks.append(("the two passes of S1 disagreeing on 5 of 15 gradable letters (66.7 %) fail the condition (iii)",
                       report["readings"]["1iii_agreement_s1"]["per_form"]["f1"]["share"] == 66.7
                       and not report["readings"]["1iii_agreement_s1"]["holds"]))
        checks.append(("two conditions of Reading 1 failing give REJET", report["verdict"] == "REJET"))

        report = graded("d", [student_rows("s1", 1, wrong=failed), student_rows("s1", 2, wrong=failed),
                              student_rows("s2", 1), student_rows("s2", 2)],
                        everything - {"n1-f2-1", "n2-f1-2", "n3-f1-3", "n3-f5-2"})
        checks.append(("an instrument that reads and a yield that does not hold give INCONCLUSIF",
                       report["verdict"] == "INCONCLUSIF" and report["reading1_conditions_failed"] == 0
                       and not report["readings"]["2iv_signals"]["holds"]))
        checks.append(("a question every arm fails, control included, is a defect and not a signal",
                       len(report["readings"]["2iv_signals"]["defects_failed_by_all_control_included"]) == 4
                       and len(report["readings"]["2iv_signals"]["retained"]) == 3))

        report = graded("e", [student_rows("s1", 1, wrong=failed), student_rows("s1", 2, wrong=failed),
                              student_rows("s2", 1), student_rows("s2", 2),
                              student_rows("s3", 1, wrong=("n1-f1-1", "n2-f1-2", "n3-f5-2", "n4-f2-1", "n1-f5-3")),
                              student_rows("s3", 2, wrong=("n1-f1-1", "n2-f1-2", "n3-f5-2", "n4-f2-1", "n1-f5-3"))],
                        everything)
        checks.append(("with two minis the rule is the intersection",
                       report["readings"]["2iv_signals"]["failed_rule"] == "at least two minis fail"
                       and report["readings"]["2iv_signals"]["retained"]
                       == ["n1-f1-1", "n2-f1-2", "n3-f5-2", "n4-f2-1"]))

        report = graded("f", [student_rows("s1", 1, wrong=failed), student_rows("s2", 1), student_rows("s2", 2)],
                        everything)
        checks.append(("a mini played once fails nothing: no measure, no signal",
                       report["readings"]["2iv_signals"]["retained"] == []
                       and not report["readings"]["2iv_signals"]["holds"]
                       and report["verdict"] == "INCONCLUSIF"))

        # the hub's refusals: matched to the answers, and the arm they degrade
        with_text = [spec["id"] for _key, form, _i, spec in question_index(questions) if form != "f1"]
        s3_rows = student_rows("s3", 1, ungraded=tuple(with_text))
        times = []
        for row in s3_rows:
            if row["id"] in with_text:
                moment = datetime.strptime(row["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                times.append(moment.timestamp() + 0.5)
        report = graded("g", [student_rows("s1", 1, wrong=failed), student_rows("s1", 2, wrong=failed),
                              student_rows("s2", 1), student_rows("s2", 2), s3_rows], everything, times)
        checks.append(("the refusals of the hub are matched to the answers of the students asked through it",
                       report["route_refusals_matched"].get("s3") == len(with_text)))
        checks.append(("an arm the hub refuses more than half of is « not played »",
                       "s3" in report["arms_not_played"]))
        checks.append(("with S3 not played the rule is again « one mini fails »",
                       report["readings"]["2iv_signals"]["retained"] == sorted(failed)
                       and report["readings"]["2iv_signals"]["failed_rule"] == "one mini fails"))
        report = graded("h", [student_rows("s1", 1, wrong=failed), student_rows("s1", 2, wrong=failed),
                              student_rows("s2", 1), student_rows("s2", 2), s3_rows], everything)
        checks.append(("without the journal the refusals are unknown: the answers stay ungradable and the arm fails (i)",
                       report["readings"]["1i_gradable"]["per_arm_pass"]["s3 pass 1"]["share"] == 38.5
                       and "s3" not in report["arms_not_played"]))
    finally:
        for path in made:
            if os.path.exists(path):
                os.remove(path)
        try:
            os.rmdir(scratch)
        except OSError:
            pass

    for name, ok in checks:
        print(("ok   " if ok else "FAIL ") + name)
    failed = sum(1 for _, ok in checks if not ok)
    print("h5_quiz_live: %d check(s), %d failed" % (len(checks), failed))
    return 0 if not failed else 1


def cmd_corpus(args):
    """The four notebooks at their pins: the blob and the size of the text. No call."""
    out = []
    for key, name, blob in NOTEBOOKS:
        actual, text = notebook_text(name)
        if actual != blob:
            raise SystemExit("%s: blob %s is not the pinned %s" % (name, actual, blob))
        out.append({"key": key, "file": name, "blob": blob, "chars": len(text),
                    "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
        print("%s %s: blob %s, %d characters" % (key, name, blob[:12], len(text)))
    write_json(args.out, {"commit": COURSE_COMMIT, "folder": COURSE_FOLDER, "notebooks": out})
    return 0


def cmd_teacher(args):
    """The teacher writes the questions: one call per notebook, one retry at most."""
    if read_go(args.go) is None:
        return 3
    calls = {"n": 0, "tokens": 0}
    notebooks, played, served = {}, [], TEACHER["served"]
    names = [served] + TEACHER_ALIASES
    failures = 0

    def save(stop):
        write_json(args.out, {"generated_at": utc(), "teacher": TEACHER["served"],
                              "teacher_as_called": served, "calls": calls, "stopped": stop,
                              "corpus": {"commit": COURSE_COMMIT, "folder": COURSE_FOLDER},
                              "notebooks": notebooks})
        print("%s questions kept: %s (%d call(s), %d big tokens)"
              % (utc(), ", ".join(played) or "none", calls["n"], calls["tokens"]), file=sys.stderr)

    for key, name, _blob in NOTEBOOKS:
        _, text = notebook_text(name)
        answer, errors, tries, tokens, tried = None, [], 0, 0, []
        while tries < 2 and answer is None:
            tries += 1
            if calls["n"] >= BIG_CALLS_MAX or calls["tokens"] >= BIG_TOKENS_MAX:
                save("budget")
                return 4
            prompt = TEACHER_PROMPT % text
            if tries > 1:
                prompt += "\n\n" + RETRY_TAIL % "\n".join("- " + item for item in errors)
            result = chat(dict(TEACHER, served=served), [{"role": "user", "content": prompt}],
                          TEACHER["max_tokens"], temperature=None)
            calls["n"] += 1
            tokens += usage_tokens(result.get("usage") or {})
            calls["tokens"] += usage_tokens(result.get("usage") or {})
            if result.get("status") != 200:
                failures += 1
                errors = ["the call failed (HTTP %s): %s" % (result.get("status"),
                                                             mask(result.get("error") or "")[:200])]
                if result.get("status") in (401, 403, 404):
                    tried.append(served)
                    following = [item for item in names if item not in tried]
                    if following:
                        print("%s %s is refused under %s: tried as %s" % (
                            utc(), name, served, following[0]), file=sys.stderr)
                        served, tries = following[0], tries - 1
                        continue
                    save("no-access")
                    print("%s the key does not reach the teacher (HTTP %s): window not opened"
                          % (utc(), result.get("status")), file=sys.stderr)
                    return 2
                if failures >= 2:
                    notebooks[key] = {"file": name, "played": False, "errors": errors,
                                      "tokens": tokens, "calls": tries}
                    save("two-failed-calls")
                    print("%s a big call failed twice: stopped" % utc(), file=sys.stderr)
                    return 6
                continue
            failures = 0
            obj = extract_json(result.get("content"))
            errors = validate_teacher(obj) if obj is not None else ["the answer holds no JSON object"]
            if not errors:
                answer = obj
        if answer is None:
            notebooks[key] = {"file": name, "played": False, "errors": errors, "tokens": tokens,
                              "calls": tries}
            print("%s %s: not played (%s)" % (utc(), name, "; ".join(errors)[:300]), file=sys.stderr)
            continue
        entry = {"file": name, "played": True, "tokens": tokens, "calls": tries}
        entry.update({form: answer[form] for form in ("f1", "f2", "f5", "labels")})
        notebooks[key] = entry
        played.append(key)
        print("%s %s: written on try %d (%d big tokens)" % (utc(), name, tries, tokens))

    save(None)
    if len(played) <= 2:
        print("%s two notebooks or more are not played: the pass is not played" % utc(), file=sys.stderr)
        return 5
    return 0


def cmd_student(args):
    """One arm, one pass: F1, F2, then F5 with its hints. One record per answer."""
    data = load_questions(args.questions)
    member = STUDENTS[args.arm]
    texts = {key: notebook_text(name)[1] for key, name, _blob in NOTEBOOKS
             if data["notebooks"].get(key, {}).get("played")}
    if not texts:
        print("%s no notebook is playable in %s" % (utc(), os.path.basename(args.questions)), file=sys.stderr)
        return 5
    if not wait_ready(member):
        print("%s the member or the host is not ready after 15 min: stopped" % utc(), file=sys.stderr)
        return 3
    deadline, written, stopped = time.time() + STUDENT_TIMEBOX_S, 0, False
    with open(args.out, "w", encoding="utf-8", newline="\n") as out:
        for key, form, index, spec in question_index(data):
            if key not in texts:
                continue
            if time.time() > deadline:
                stopped = True
                break
            for record in play_question(chat, member, form, data["notebooks"][key][form][index],
                                        texts[key], args.arm, args.pass_no, spec, key):
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                written += 1
            out.flush()
    print("%s arm %s pass %d: %d answer(s) written to %s%s"
          % (utc(), args.arm, args.pass_no, written, args.out, " - stopped by the time-box" if stopped else ""))
    return 0


def cmd_control(args):
    """The control (F7): the teacher as student, one call per notebook with its 13 questions.

    A question left without an answer is asked again, one question per call (the registered
    fallback, applied only to what is missing; declared in addendum A1). What the first call gave
    is kept apart: Reading 1 (ii) reads the control « at first answer »."""
    if read_go(args.go) is None:
        return 3
    data = load_questions(args.questions)
    spent = int((data.get("calls") or {}).get("tokens") or 0)
    calls = {"n": 0, "tokens": 0}
    per_notebook, failures = {}, 0

    def ask(message):
        nonlocal failures
        calls["n"] += 1
        if calls["n"] > CONTROL_CALLS_MAX or spent + calls["tokens"] >= BIG_TOKENS_MAX:
            raise SystemExit("%s the big budget is reached: stop (%d call(s), %d big tokens)"
                             % (utc(), calls["n"] - 1, calls["tokens"]))
        result = chat(TEACHER, [{"role": "user", "content": message}], TEACHER["max_tokens"], temperature=None)
        calls["tokens"] += usage_tokens(result.get("usage") or {})
        failures = failures + 1 if result.get("status") != 200 else 0
        return result

    def take(result, specs):
        obj = extract_json(result.get("content"))
        answers = obj.get("answers") if isinstance(obj, dict) else None
        found = {}
        if isinstance(answers, dict):
            for spec in specs:
                value = answers.get(spec["id"])
                if isinstance(value, str):
                    found[spec["id"]] = value
        return found

    written, stopped = 0, False
    with open(args.out, "w", encoding="utf-8", newline="\n") as out:
        for key, name, _blob in NOTEBOOKS:
            if not data["notebooks"].get(key, {}).get("played"):
                continue
            text = notebook_text(name)[1]
            rows = question_index(data, only=key)
            specs = [spec for _, _, _, spec in rows]
            answers, first = {}, set()
            result = ask(control_message(specs, text))
            found = take(result, specs)
            answers.update(found)
            first.update(found)
            replayed = 0
            for spec in specs:                       # one question per call, the same context
                if spec["id"] in answers:
                    continue
                if failures >= 2:
                    stopped = True
                    break
                replayed += 1
                answers.update(take(ask(control_message([spec], text)), [spec]))
            for _, form, index, spec in rows:
                raw = answers.get(spec["id"])
                verdict = grade_answer(form, data["notebooks"][key][form][index], extract_answer(raw))
                out.write(json.dumps({"id": spec["id"], "notebook": key, "form": form, "arm": "control",
                                      "pass": 0, "hint": 0, "first": spec["id"] in first,
                                      "gradable": verdict["gradable"], "right": verdict["right"],
                                      "abstention": verdict["abstention"], "letter": verdict["letter"],
                                      "status": 200 if raw is not None else 0}, ensure_ascii=False) + "\n")
                written += 1
            out.flush()
            per_notebook[key] = {"calls": 1 + replayed, "tokens_at_end": calls["tokens"]}
            print("%s control %s: %d of %d answers at the first call, %d asked again"
                  % (utc(), name, len(found), len(specs), replayed))
            if stopped:
                break
    running = 0
    for key, value in per_notebook.items():        # the tokens of each notebook's control
        value["tokens"] = value["tokens_at_end"] - running
        running = value["tokens_at_end"]
        del value["tokens_at_end"]
    write_json(args.out + ".tokens.json", {"calls": calls, "per_notebook": per_notebook, "stopped": stopped})
    print("%s control %s: %d call(s), %d big tokens, %d answer(s)"
          % (utc(), "stopped" if stopped else "played", calls["n"], calls["tokens"], written))
    return 6 if stopped else 0


def cmd_journal_check(args):
    """The hub's refusals on the window of the pass: the route is read, not guessed (lesson of H8,
    02/01: a prompt the hub's admission refuses comes back as an ordinary HTTP 200 answer, and the
    model never saw the question). The lines stay in this file, masked: a report carries counts."""
    done = subprocess.run(["docker", "logs", "--timestamps", "--since", args.since, "claudish-proxy"],
                          capture_output=True, text=True, errors="replace")
    lines, times = [], []
    for line in ((done.stdout or "") + (done.stderr or "")).splitlines():
        if "ContextAdmission" in line and "REFUSE" in line:
            lines.append(mask(line)[:300])
            try:
                moment = datetime.strptime(line.split(" ", 1)[0][:19], "%Y-%m-%dT%H:%M:%S")
                times.append(moment.replace(tzinfo=timezone.utc).timestamp())
            except ValueError:
                pass
    write_json(args.out, {"since": args.since, "read_at": utc(), "refusals": len(lines),
                          "refusal_times": times, "docker_exit": done.returncode,
                          "lines": lines[:40]})
    print("%s %d refusal(s) in the hub's journal since %s (docker exit %s)"
          % (utc(), len(lines), args.since, done.returncode))
    return 0


def cmd_grade(args):
    """The reading: the rules of the pre-registration, computed mechanically. No call."""
    data = load_questions(args.questions)
    rows = question_index(data)
    by_id = {spec["id"]: (key, form, spec) for key, form, _index, spec in rows}
    notebooks = {key: value for key, value in data["notebooks"].items() if value.get("played")}

    def read_lines(path):
        with open(path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    records = []
    for path in args.records:
        records.extend(read_lines(path))
    control = read_lines(args.control) if args.control else []
    control_tokens = {}
    if args.control_tokens:
        with open(args.control_tokens, encoding="utf-8") as handle:
            control_tokens = (json.load(handle).get("per_notebook") or {})

    # --- the refusals of the hub's admission: an answer the model never saw is not measured
    refusal_times, journal_refusals = [], None
    if args.journal:
        try:
            with open(args.journal, encoding="utf-8") as handle:
                journal = json.load(handle)
            refusal_times = journal.get("refusal_times") or []
            journal_refusals = journal.get("refusals")
        except (OSError, ValueError):
            refusal_times, journal_refusals = [], None

    def epoch(stamp):
        try:
            return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
        except (TypeError, ValueError):
            return None

    refused = {}
    for record in records:
        if record["arm"] not in HUB_STUDENTS or int(record.get("status") or 0) != 200:
            continue
        if record.get("gradable") or not record.get("at"):
            continue
        start = epoch(record["at"])
        if start is None:
            continue
        window = (start - 1, start + float(record.get("secs") or 0) + 3)
        if any(window[0] <= moment <= window[1] for moment in refusal_times):
            record["status"], record["refused"] = 0, True
            refused.setdefault(record["arm"], []).append(record["id"])

    # --- an arm the hub refuses more than half of its questions with the notebook's text is
    #     « not played »: the route, not the mini, is measured (declared in addendum A1)
    arms_not_played = {}
    for arm in sorted(refused):
        for pass_no in sorted({int(r["pass"]) for r in records if r["arm"] == arm}):
            mine = [r for r in records if r["arm"] == arm and int(r["pass"]) == pass_no]
            with_text = {r["id"] for r in mine if r["form"] != "f1"}
            gone = {r["id"] for r in mine if r.get("refused")}
            if with_text and len(gone) * 2 > len(with_text):
                arms_not_played[arm] = ("pass %d: the hub refused %d of the %d questions that carry "
                                        "the notebook's text" % (pass_no, len(gone), len(with_text)))
    if arms_not_played:
        records = [record for record in records if record["arm"] not in arms_not_played]

    groups = {}
    for record in records:
        groups.setdefault((record["arm"], int(record["pass"]), record["id"]), []).append(record)
    arms = sorted({record["arm"] for record in records})
    passes = sorted({int(record["pass"]) for record in records})
    report = {"generated_at": utc(), "questions": os.path.basename(args.questions),
              "notebooks": sorted(notebooks), "arms": arms, "passes": passes}
    readings = report["readings"] = {}

    # --- Reading 1 (i): gradable answers, over the answers obtained (hint rounds included)
    gradable = {}
    for arm in arms:
        for pass_no in passes:
            mine = [r for r in records if r["arm"] == arm and int(r["pass"]) == pass_no]
            obtained = [r for r in mine if int(r.get("status") or 0) == 200]
            if obtained:
                ok = sum(1 for r in obtained if r.get("gradable"))
                gradable["%s pass %d" % (arm, pass_no)] = {
                    "answers": len(obtained), "gradable": ok,
                    "share": round(100.0 * ok / len(obtained), 1),
                    "not_obtained": len(mine) - len(obtained)}
    holds_i = bool(gradable) and all(value["share"] >= 90.0 for value in gradable.values())
    readings["1i_gradable"] = {"rule": "90 % of the mini answers gradable, on each arm and each pass; "
                                        "counted over the answers obtained, hint rounds included; an answer "
                                        "not obtained is « not measured », never counted as passing",
                               "per_arm_pass": gradable, "holds": holds_i}

    # --- Reading 1 (ii): the control right at FIRST answer on F1 and F2, per notebook
    control_nb = {}
    for key in notebooks:
        mine = [r for r in control if r["notebook"] == key and r["form"] in ("f1", "f2")]
        at_first = [r for r in mine if r.get("first") and int(r.get("status") or 0) == 200]
        right = sum(1 for r in at_first if r.get("right"))
        f2 = [r for r in at_first if r["form"] == "f2"]
        f1 = [r for r in at_first if r["form"] == "f1"]
        control_nb[key] = {
            "questions": len(mine), "answered_at_first": len(at_first), "right_at_first": right,
            "share": round(100.0 * right / len(mine), 1) if mine else 0.0,
            "f1": {"right": sum(1 for r in f1 if r.get("right")), "of": len(f1)},
            "f2": {"right": sum(1 for r in f2 if r.get("right")), "of": len(f2)}}
    at_80 = sum(1 for value in control_nb.values() if value["questions"] and value["share"] >= 80.0)
    holds_ii = bool(control_nb) and at_80 >= max(1, len(notebooks) - 1)
    readings["1ii_control"] = {"rule": "the control right at first answer on at least 80 % of F1 and F2, "
                                        "on at least 3 notebooks of 4; the control's call carries the "
                                        "notebook's text (addendum A1): its F1 share is a floor",
                               "per_notebook": control_nb, "notebooks_at_80": at_80, "holds": holds_ii}

    # --- Reading 1 (iii): the two passes of S1 agree on F1 (the letter) and on F2 (right or wrong)
    agreement, disagreements = {}, []
    s1_passes = [p for p in passes if any(r["arm"] == "s1" and int(r["pass"]) == p for r in records)]
    if len(s1_passes) >= 2:
        first, second = s1_passes[0], s1_passes[1]
        for form in ("f1", "f2"):
            compared = same = 0
            for identifier, (key, row_form, _spec) in sorted(by_id.items()):
                if row_form != form or key not in notebooks:
                    continue
                one, two = groups.get(("s1", first, identifier), []), groups.get(("s1", second, identifier), [])
                if outcome(one) in ("unmeasured", "ungraded") or outcome(two) in ("unmeasured", "ungraded"):
                    continue
                compared += 1
                field = "letter" if form == "f1" else "right"
                if one[-1].get(field) == two[-1].get(field):
                    same += 1
                else:
                    disagreements.append({"id": identifier, "pass_%d" % first: one[-1].get(field),
                                          "pass_%d" % second: two[-1].get(field)})
            agreement[form] = {"compared": compared, "disagree": compared - same,
                               "share": round(100.0 * same / compared, 1) if compared else 0.0}
    holds_iii = set(agreement) == {"f1", "f2"} and all(value["share"] >= 80.0 for value in agreement.values())
    readings["1iii_agreement_s1"] = {"rule": "the two passes of S1 agree on at least 80 % of F1 (the "
                                             "letter) and of F2 (right or wrong)",
                                     "per_form": agreement, "holds": holds_iii}

    # --- what each question gave, per arm and pass: outcome, F5 score, calls, tokens
    outcomes = {}
    for (arm, pass_no, identifier), mine in groups.items():
        outcomes[(arm, pass_no, identifier)] = {
            "outcome": outcome(mine),
            "score": f5_score(mine) if by_id[identifier][1] == "f5" else None,
            "calls": len(mine), "tokens": sum(int(r.get("tokens") or 0) for r in mine)}

    def of(arm, form=None, key=None):
        return [value for (a, _p, identifier), value in outcomes.items()
                if a == arm and (form is None or by_id[identifier][1] == form)
                and (key is None or by_id[identifier][0] == key)]

    per_form, hint_cost, tokens_arm = {}, {}, {}
    for arm in arms:
        per_form[arm], hint_cost[arm] = {}, {}
        for form in ("f1", "f2", "f5"):
            got = of(arm, form)
            if got:
                per_form[arm][form] = {
                    name: sum(1 for value in got if value["outcome"] == name)
                    for name in ("right", "wrong", "ungraded", "unmeasured")}
                per_form[arm][form]["questions"] = len(got)
        scores = [value["score"] for value in of(arm, "f5") if value["outcome"] != "unmeasured"]
        if scores:
            hint_cost[arm]["f5_solved_with"] = {str(score): scores.count(score) for score in range(5)}
            solved = [value for value in of(arm, "f5") if value["outcome"] == "right"]
            hint_cost[arm]["tokens_per_solved_f5"] = (round(sum(v["tokens"] for v in solved) / len(solved), 1)
                                                      if solved else None)
        got = of(arm)
        tokens_arm[arm] = {"questions": len(got), "calls": sum(value["calls"] for value in got),
                           "tokens": sum(value["tokens"] for value in got)}
    report["per_form"] = per_form
    readings["3_hint_cost"] = {"rule": "F5, reported, no bar: questions solved with 0, 1, 2, 3 hints (4 = "
                                       "unsolved) per arm; student tokens per solved question",
                               "per_arm": hint_cost}
    report["tokens_per_arm"] = tokens_arm
    report["pass_to_pass_disagreements_s1"] = disagreements

    # --- also reported: F2 against F1 on the same notebooks, per arm and per notebook
    added = {}
    for arm in arms:
        added[arm] = {}
        for key in notebooks:
            added[arm][key] = {}
            for form in ("f1", "f2"):
                got = of(arm, form, key)
                added[arm][key][form] = {"questions": len(got),
                                         "right": sum(1 for value in got if value["outcome"] == "right")}
    report["f2_beside_f1"] = added

    # --- the failed questions: a mini fails a question when it fails it on both of its passes
    minis = sorted({STUDENTS.get(arm, {}).get("mini", arm) for arm in arms})
    failed_by_mini, not_measured = {}, 0
    two_passes = len(passes) >= 2
    for mini in minis:
        candidates = [PRIMARY_ARM.get(mini)] + arms
        arm = next((a for a in candidates if a in arms and STUDENTS.get(a, {}).get("mini") == mini), None)
        failed = set()
        if arm is not None and two_passes:
            for identifier, (key, _form, _spec) in by_id.items():
                if key not in notebooks:
                    continue
                got = [outcomes.get((arm, pass_no, identifier)) for pass_no in passes[:2]]
                if any(value is None or value["outcome"] in ("unmeasured", "ungraded") for value in got):
                    not_measured += 1
                    continue
                if all(value["outcome"] == "wrong" for value in got):
                    failed.add(identifier)
        failed_by_mini[mini] = sorted(failed)
    every_mini = (set.intersection(*[set(value) for value in failed_by_mini.values()])
                  if len(minis) >= 2 else set(failed_by_mini.get(minis[0], [])) if minis else set())
    failed_rule = "at least two minis fail" if len(minis) >= 2 else "one mini fails"
    control_right = {record["id"] for record in control if record.get("right")}
    retained = sorted(every_mini & control_right)
    defects = sorted(every_mini - control_right)

    # --- Reading 2 (iv): the retained signals, and those new against the teacher's own list
    signals = {}
    for identifier in retained:
        key, form, spec = by_id[identifier]
        words = content_words(spec.get("question", ""))
        if form != "f1":
            words |= content_words(spec.get("cell", ""))
        listed = set()
        for label in notebooks[key].get("labels") or []:
            listed |= content_words(label)
        signals.setdefault(key, []).append({"id": identifier, "form": form, "new": not (words & listed)})
    new_count = {key: sum(1 for item in signals.get(key, []) if item["new"]) for key in notebooks}
    kept_count = {key: len(signals.get(key, [])) for key in notebooks}
    by_form = {form: sum(1 for items in signals.values() for item in items if item["form"] == form)
               for form in ("f1", "f2", "f5")}
    holds_iv = (two_passes and len(notebooks) > 0 and len(retained) >= 1.5 * len(notebooks)
                and all(count >= 1 for count in new_count.values()))
    readings["2iv_signals"] = {"rule": "at least 1.5 retained signals per notebook (6 in all), of which at "
                                       "least 1 per notebook is new (no content word of 5 letters or more "
                                       "of the question's topic in any label of the teacher-alone list)",
                               "failed_rule": failed_rule, "failed_by_mini": failed_by_mini,
                               "questions_not_measured": not_measured, "retained": retained,
                               "retained_per_notebook": kept_count, "new_per_notebook": new_count,
                               "signals": signals, "by_form": by_form,
                               "defects_failed_by_all_control_included": defects, "holds": holds_iv}

    # --- Reading 2 (v): the big tokens spent on a notebook for each of its new signals
    big, cost = {}, {}
    for key in notebooks:
        spent = int(notebooks[key].get("tokens") or 0) + int((control_tokens.get(key) or {}).get("tokens") or 0)
        big[key] = spent
        cost[key] = round(1.0 * spent / new_count[key], 1) if new_count.get(key) else None
    holds_v = bool(cost) and all(value is not None and value <= 30000.0 for value in cost.values())
    readings["2v_cost"] = {"rule": "at most 30 000 big tokens per new signal: the teacher's writing of "
                                   "the notebook's questions plus the control's call on that notebook",
                           "big_tokens_per_notebook": big, "big_tokens_per_new_signal": cost,
                           "holds": holds_v}

    failures = sum(1 for name in ("1i_gradable", "1ii_control", "1iii_agreement_s1")
                   if not readings[name]["holds"])
    if failures == 0 and holds_iv and holds_v:
        verdict = "PROMOTE"
    elif failures >= 2:
        verdict = "REJET"
    else:
        verdict = "INCONCLUSIF"
    report["verdict"] = verdict
    report["reading1_conditions_failed"] = failures
    report["reading2_holds"] = {"iv": holds_iv, "v": holds_v}
    report["big_tokens"] = {"teacher_writes": data.get("calls", {})}
    if control_tokens:
        report["big_tokens"]["control"] = {key: value.get("tokens") for key, value in control_tokens.items()}

    report["route_refusals"] = journal_refusals
    report["route_refusals_matched"] = {arm: len(sorted(set(ids))) for arm, ids in refused.items()}
    report["arms_not_played"] = arms_not_played
    report["route"] = ("the hub's journal was read: %s refusal(s) on the window; %s matched to an answer "
                       "of a student asked through the hub; %s"
                       % (journal_refusals, report["route_refusals_matched"] or "none",
                          arms_not_played or "no arm dropped")
                       if journal_refusals is not None else
                       "the hub's journal was not read: the route of the hub is not established")

    write_json(args.out, report)
    print("%s verdict %s (Reading 1: %d condition(s) failed; Reading 2 holds: %s / %s)"
          % (utc(), verdict, failures, holds_iv, holds_v))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("selfcheck").set_defaults(func=cmd_selfcheck)

    corpus = sub.add_parser("corpus")
    corpus.add_argument("--out", required=True)
    corpus.set_defaults(func=cmd_corpus)

    teacher = sub.add_parser("teacher")
    teacher.add_argument("--go", required=True, help="the recorded go of the engine's owner")
    teacher.add_argument("--out", required=True)
    teacher.set_defaults(func=cmd_teacher)

    student = sub.add_parser("student")
    student.add_argument("--arm", required=True, choices=sorted(STUDENTS))
    student.add_argument("--pass", dest="pass_no", required=True, type=int)
    student.add_argument("--questions", required=True)
    student.add_argument("--out", required=True)
    student.set_defaults(func=cmd_student)

    control = sub.add_parser("control")
    control.add_argument("--go", required=True)
    control.add_argument("--questions", required=True)
    control.add_argument("--out", required=True)
    control.set_defaults(func=cmd_control)

    journal = sub.add_parser("journal-check")
    journal.add_argument("--since", required=True)
    journal.add_argument("--out", required=True)
    journal.set_defaults(func=cmd_journal_check)

    grade = sub.add_parser("grade")
    grade.add_argument("--questions", required=True)
    grade.add_argument("--records", nargs="*", default=[])
    grade.add_argument("--control")
    grade.add_argument("--control-tokens", help="JSON: the big tokens of the control, per notebook")
    grade.add_argument("--journal")
    grade.add_argument("--out", required=True)
    grade.set_defaults(func=cmd_grade)

    args = parser.parse_args()
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
