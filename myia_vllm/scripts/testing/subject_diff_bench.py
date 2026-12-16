#!/usr/bin/env python
"""subject_diff_bench.py - "does the subject describe this diff?": a reader gets the subject of a
lane commit and the diff of that commit, and answers match or mismatch (pre-registration n° 8,
jsboige/vllm#663).

The truth is by construction and never shown to a reader. Half of the units carry the true
subject; the other half carry the subject of another lane commit picked to be close -- the same
scope when that scope carries 4 commits or more, else the same type and the same area -- and to
share no number nor identifier of 6 characters or more with the target diff. A number is a run of
digits; an identifier is an alphanumeric run that is not a lower-case word, so that it carries a
digit, an underscore or a capital.

  build    the lane commits of the clone at the freeze commit -> units.jsonl (id, subject, diff),
           gold.jsonl (target, decoy, label), oos.jsonl (the universe outside the sample, with
           the sha256 of each diff) and corpus.json (counts, parameters, sha256 of the files)
  floors   the three floors that use no model, over the committed corpus
  read     one reader over units.jsonl -> answers.jsonl, one {"id", "verdict"} per unit
  score    the floors and every reader pass; harness, noise and inversion readings; the bars

Floors (no model):
  always_match   every unit reads as a match: half of the sample by construction
  lexical        match when the scope of the subject appears in the diff, or when two of its
                 content words do (4 letters or more, in the description, not a stop word)
  tfidf          cosine between the terms of the subject and those of the diff, at a threshold
                 calibrated on the commits outside the sample (their true subject against a decoy
                 built by the same rule); the diffs come back from the clone and must match the
                 sha256 frozen in oos.jsonl

The gate of an answer is the same for a direct reader and for the facade: the verdict
is one of the two labels, and a "mismatch" carries an evidence line of EVIDENCE_MIN
characters or more, an exact substring of a line of the diff; a "match" asks for none
and is delivered whatever line comes with it. The facade checks its key line against
the whole prompt, so the instrument checks it again against the diff. A diff header
of enough characters is verbatim and passes: the gate anchors an answer in the diff,
it does not judge the line. An answer that fails the gate reads as empty.

Readings (conventions of the n° 3 pre-registration): noise = units two same-order passes of a
producer answer differently (a unit neither pass answers is no change: `score`
counts it apart); inversion = A, the units two same-order passes answer alike, against
B, the units a same-order and a reversed pass answer alike (mean over the crossed pairs) -- B/A
>= 0.80 reads as content, 0.50-0.79 as inconclusive, < 0.50 as following the display order. The
answer file does not say whether a pass repeated or reversed the order: `b vs b2` reads as noise
when b2 repeats the order of b, as an order effect when it reverses it.

usage (python -I, from the repository root):
  subject_diff_bench.py build --repo . --freeze SHA [--since SHA]
                            --out myia_vllm/scripts/testing/subject_diff
      --since SHA: the freeze of a former lot, an ancestor of --freeze;
                   its commits stay out of this lot
  subject_diff_bench.py floors [--dir DIR] [--repo . --freeze SHA]
  subject_diff_bench.py read --units DIR/units.jsonl --out DIR/a.jsonl [--producer mellum|voltron]
      [--max-stage a|b]
  subject_diff_bench.py score --dir DIR --repo . --freeze SHA --answers a=FILE [--answers a2=...]
      [--answers ar=...] [--answers b=...] [--answers b2=...] [--answers v=...]
"""
import argparse
import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def _sibling(name):
    spec = importlib.util.spec_from_file_location(name[:-3], Path(__file__).with_name(name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


title = _sibling("title_area_bench.py")  # parse_title, area_of, git, jsonl, reader, router

SEED = "po2026-message-diff-20261209"
SAMPLE, MUTATED = 96, 48
MAX_FILES, MAX_LINES, MAX_CHARS = 3, 120, 6000
SCOPE_MIN = 4
CONTEXT = 0  # the text cap counts context lines: with 3 of them, 63 more commits overflow it
LABELS = ("match", "mismatch")
EVIDENCE_MIN = 8  # the facade's own gate on a key line: 8 characters or more, verbatim
TOKEN = re.compile(r"[A-Za-z0-9_]+")
STOP = frozenset(
    "about after again before being between both during each from have into less more only other "
    "same some such than that them then these they this those through under until what when where "
    "which while with without your".split())

INSTRUCTION = """You check that a commit subject describes the diff shown.
Answer with one JSON object and nothing else:
{"verdict": "match"} or {"verdict": "mismatch", "evidence_line": "<one added or removed line, copied exactly>"}
evidence_line is required for "mismatch" and optional for "match".

%s
%s
"""
DEFINITIONS = {"match": "the subject describes the diff shown",
               "mismatch": "the subject describes another change"}


def available(repo, freeze, since=None):
    """The revision range of a lot: the freeze commit, without the commits a former lot
    brought (--since, the freeze of that lot: an ancestor of this one) and the
    grafted roots (a root of a shallow clone has no readable diff)."""
    shallow = Path(title.git(repo, "rev-parse", "--git-path", "shallow").stdout.strip())
    if not shallow.is_absolute():
        shallow = Path(repo) / shallow
    roots = shallow.read_text(encoding="utf-8").split() if shallow.exists() else []
    if since and title.git(repo, "merge-base", "--is-ancestor", since,
                           freeze).returncode:
        raise SystemExit("--since must name an ancestor of --freeze: %s would leave "
                         "the commits of the former lot in this one" % since)
    bounds = roots + ([since] if since else [])
    return [freeze] + (["--not"] + bounds if bounds else [])


def lane_commits(repo, freeze, since=None):
    """{sha: {subject, lane, files}} of the non-merge commits that carry a Lane trailer."""
    commits, sha = {}, None
    fmt = "@@%H%x09%(trailers:key=Lane,valueonly,separator=%x3B)%x09%s"
    for line in title.git(repo, "-c", "core.quotepath=false", "log", "--no-merges",
                          "--format=" + fmt, "--name-only", "--no-renames",
                          *available(repo, freeze, since)).stdout.splitlines():
        if line.startswith("@@"):
            sha, lane, subject = line[2:].split("\t", 2)
            if lane.strip():
                commits[sha] = dict(subject=subject, lane=lane.strip(), files=[])
        elif line.strip() and sha in commits:
            commits[sha]["files"].append(line)
    return commits


def sized(repo, freeze, since=None):
    """{sha: [(added, deleted, renamed)]} of every non-merge commit; a binary count is None."""
    counts = {}
    numstat = title.git(repo, "log", "--no-merges", "--numstat", "--find-renames",
                        "--format=@@%H", *available(repo, freeze, since))
    for line in numstat.stdout.splitlines():
        if line.startswith("@@"):
            sha = line[2:]
            counts[sha] = []
        elif line.strip():
            added, deleted, path = line.split("\t", 2)
            counts[sha].append((None if added == "-" else int(added),
                                None if deleted == "-" else int(deleted), "=>" in path))
    return counts


def patch_of(repo, sha):
    """The diff a reader sees: the whole patch of the commit, its changed lines and no context
    line (CONTEXT), a rename shown as the removal and the addition it is in the tree."""
    return title.git(repo, "-c", "core.quotepath=false", "show", "--format=", "--no-color",
                     "--no-ext-diff", "--no-textconv", "--no-renames",
                     "--unified=%d" % CONTEXT, sha).stdout


def strong_tokens(text):
    """The numbers and identifiers of 6 characters or more of a text."""
    return {t.lower() for t in TOKEN.findall(text)
            if len(t) >= 6 and (not t.isalpha() or not t.islower())}


def commit_area(commit):
    """The area of n° 7 a commit falls under: the most frequent one among its files."""
    return title.best_area(Counter(title.area_of(f) for f in commit["files"]))


def decoy_for(sha, parsed, commits, patch, scopes, seed):
    """(sha, class) of the commit whose subject stands in for the target's, or None. Close: the
    same scope when it carries SCOPE_MIN commits or more, else the same type and the same area.
    It never shares a number nor an identifier of 6+ characters with the target diff -- the scope
    excepted, since it is what makes it close -- and is never the target's own subject."""
    subject = commits[sha]["subject"]
    kind, scope, _ = parsed[sha]
    forbidden = strong_tokens(patch)
    if scope is not None and scopes[scope] >= SCOPE_MIN:
        forbidden -= {scope.lower()}
        def close(other):
            return parsed[other][1] == scope
        klass = "scope"
    else:
        def close(other):
            return (parsed[other][0] == kind and commit_area(commits[other]) == commit_area(commits[sha]))
        klass = "type-area"
    candidates = [other for other in commits if close(other)
                  and commits[other]["subject"].strip().lower() != subject.strip().lower()
                  and not strong_tokens(commits[other]["subject"]) & forbidden]
    if not candidates:
        return None
    return min(candidates, key=lambda o: hashlib.sha256(
        ("%s|decoy|%s|%s" % (seed, sha, o)).encode("utf-8")).hexdigest()), klass


def rank_of(seed, sha):
    return hashlib.sha256(("%s|%s" % (seed, sha)).encode("utf-8")).hexdigest()


def cmd_build(a):
    """The frozen corpus: the universe of small lane commits, the decoy of each -- the subject
    of another commit of that universe, where the scope is counted too -- and the sample."""
    lane = lane_commits(a.repo, a.freeze, a.since)
    if not lane:
        raise SystemExit("no lane commit between %s and %s"
                         % (a.since or "the root", a.freeze))
    parsed = {sha: title.parse_title(c["subject"]) for sha, c in lane.items()}
    commits = {sha: c for sha, c in lane.items() if parsed[sha][0]}
    counts = sized(a.repo, a.freeze, a.since)
    excluded, patches, universe = Counter(), {}, []
    for sha in sorted(commits):
        entries = counts.get(sha, [])
        if not entries:
            excluded["no_files"] += 1
        elif any(x is None or y is None for x, y, _ in entries):
            excluded["binary"] += 1
        elif all(renamed for _, _, renamed in entries):
            excluded["rename_only"] += 1
        elif len(entries) > a.max_files:
            excluded["files"] += 1
        elif sum(x + y for x, y, _ in entries) > a.max_lines:
            excluded["lines"] += 1
        else:
            patches[sha] = patch_of(a.repo, sha)
            if len(patches[sha]) > a.max_chars:
                excluded["chars"] += 1
            else:
                universe.append(sha)
    conventional = len(commits)
    commits = {sha: commits[sha] for sha in universe}
    parsed = {sha: parsed[sha] for sha in universe}
    scopes = Counter(p[1] for p in parsed.values())
    selected, outside, classes = [], [], Counter()
    for sha in sorted(universe, key=lambda s: rank_of(a.seed, s)):
        decoy = decoy_for(sha, parsed, commits, patches[sha], scopes, a.seed)
        if decoy is None:
            excluded["no_decoy"] += 1
        else:
            classes[decoy[1]] += 1
            row = dict(sha=sha, decoy=decoy[0], decoy_class=decoy[1],
                       mutated=len(selected) < a.mutated)
            (selected if len(selected) < a.sample else outside).append(row)

    def unit(row):
        subject = commits[row["decoy"] if row["mutated"] else row["sha"]]["subject"]
        return dict(id="c-" + row["sha"][:10], subject=subject, diff=patches[row["sha"]])

    selected.sort(key=lambda r: r["sha"])
    outside.sort(key=lambda r: r["sha"])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitattributes").write_text(
        "# frozen corpus: its sha256 is published on vllm#663, so a checkout keeps the stored bytes\n"
        "* eol=lf\n", encoding="utf-8", newline="\n")
    title.write_jsonl(out / "units.jsonl", [unit(r) for r in selected])
    title.write_jsonl(out / "gold.jsonl", [
        dict(id="c-" + r["sha"][:10], target=r["sha"], label="mismatch" if r["mutated"] else "match",
             decoy=r["decoy"], decoy_class=r["decoy_class"], lane=commits[r["sha"]]["lane"],
             files=sorted(commits[r["sha"]]["files"])) for r in selected])
    title.write_jsonl(out / "oos.jsonl", [
        dict(id="c-" + r["sha"][:10], sha=r["sha"], decoy=r["decoy"],
             diff_sha256=hashlib.sha256(patches[r["sha"]].encode("utf-8")).hexdigest())
        for r in outside])
    summary = dict(
        freeze=a.freeze, since=a.since, seed=a.seed, sample=a.sample, mutated=a.mutated,
        max_files=a.max_files, max_lines=a.max_lines, max_chars=a.max_chars, context=CONTEXT,
        scope_min=SCOPE_MIN, lane_commits=len(lane), conventional=conventional,
        eligible=len(universe), excluded=dict(excluded), sample_size=len(selected),
        out_of_sample=len(outside), mutated_units=sum(r["mutated"] for r in selected),
        decoy_classes=dict(classes),
        noise_max=7 if a.sample == SAMPLE else round(0.07 * a.sample), sha256={}, bytes={})
    for name in ("units.jsonl", "gold.jsonl", "oos.jsonl"):
        data = (out / name).read_bytes()
        summary["sha256"][name] = hashlib.sha256(data).hexdigest()
        summary["bytes"][name] = len(data)
    (out / "corpus.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "sha256"}, ensure_ascii=False))
    print("sha256 " + " ".join("%s=%s" % (k, v[:16]) for k, v in summary["sha256"].items()))
    return 0


def calibration_pairs(repo, freeze, path):
    """(true, decoy, diff) of every commit outside the sample that has a decoy; each diff comes
    back from the clone and must match the sha256 frozen in oos.jsonl."""
    if not (repo and freeze):
        return []
    commits = lane_commits(repo, freeze)
    pairs = []
    for row in title.read_jsonl(path):
        if row.get("decoy"):
            diff = patch_of(repo, row["sha"])
            if hashlib.sha256(diff.encode("utf-8")).hexdigest() != row["diff_sha256"]:
                raise SystemExit("the diff of %s no longer matches its frozen sha256: the clone is "
                                 "not at the freeze commit" % row["id"])
            pairs.append(dict(true=commits[row["sha"]]["subject"],
                              decoy=commits[row["decoy"]]["subject"], diff=diff))
    return pairs


def content_words(description):
    return {w.lower() for w in re.findall(r"[A-Za-z]{4,}", description) if w.lower() not in STOP}


def predict_lexical(subject, diff):
    """The hand-written floor: match when the scope of the subject appears in the diff, or when
    two of its content words do."""
    _, scope, description = title.parse_title(subject)
    shown = diff.lower()
    if scope is not None and scope in shown:
        return "match"
    return "match" if sum(word in shown for word in content_words(description)) >= 2 \
        else "mismatch"


def terms(text):
    return [t.lower() for t in TOKEN.findall(text) if len(t) >= 2]


def weighted(text, idf):
    return {t: count * idf[t] for t, count in Counter(t for t in terms(text) if t in idf).items()}


def cosine(a, b):
    norm = math.sqrt(sum(w * w for w in a.values())) * math.sqrt(sum(w * w for w in b.values()))
    return sum(w * b[t] for t, w in a.items() if t in b) / norm if norm else 0.0


def calibrate(pairs):
    """(idf, threshold): the weights over the calibration set, and the cosine threshold that
    separates best its true subjects from its decoys; ties go to the middle of the best cuts."""
    docs = [set(terms(text)) for p in pairs for text in (p["diff"], p["true"], p["decoy"])]
    idf = {t: math.log((1 + len(docs)) / (1 + df)) + 1
           for t, df in Counter(t for doc in docs for t in doc).items()}
    vectors = [(cosine(weighted(p[k], idf), weighted(p["diff"], idf)), k == "true")
               for p in pairs for k in ("true", "decoy")]
    scores = sorted({score for score, _ in vectors})
    cuts = [(x + y) / 2 for x, y in zip(scores, scores[1:])]
    if not cuts:
        return idf, None
    rights = [sum((score >= cut) == ok for score, ok in vectors) for cut in cuts]
    best = [cut for cut, right in zip(cuts, rights) if right == max(rights)]
    return idf, best[len(best) // 2]


def floors_of(units, labels, pairs):
    """The three floors that use no model, and the threshold of the third (None uncalibrated)."""
    lexical = sum(predict_lexical(r["subject"], r["diff"]) == labels[r["id"]] for r in units)
    tfidf = threshold = None
    if pairs:
        idf, threshold = calibrate(pairs)
        # a calibration set that separates nothing leaves the floor uncalibrated
        if threshold is not None:
            tfidf = sum((cosine(weighted(r["subject"], idf), weighted(r["diff"], idf))
                         >= threshold) == (labels[r["id"]] == "match") for r in units)
    return dict(always_match=sum(labels[r["id"]] == "match" for r in units), lexical=lexical,
                tfidf=tfidf), threshold


def build_prompt(subject, diff, reverse=False):
    """Order 1: the subject then the diff; order 2, the inversion control: the diff then the
    subject."""
    blocks = ("Subject: " + subject, "Diff:\n" + diff.rstrip("\n"))
    return INSTRUCTION % (blocks[1], blocks[0]) if reverse else INSTRUCTION % blocks


def in_diff(line, diff):
    """Whether a line of EVIDENCE_MIN characters or more stands verbatim in a line of the
    diff."""
    return (isinstance(line, str) and len(line.strip()) >= EVIDENCE_MIN
            and any(line in row for row in diff.splitlines()))


def through_gate(verdict, line, diff):
    """The gate of an answer, the same for a direct reader and for the facade: the
    verdict is one of the two labels, and a "mismatch" carries an evidence line that
    stands in the diff. A "match" asks for none and is delivered whatever line comes
    with it: the facade's classify always wants a key line, and for a match the engine
    gives the subject line."""
    if not isinstance(verdict, str) or verdict.strip().lower() not in LABELS:
        return None
    verdict = verdict.strip().lower()
    return verdict if verdict == "match" or in_diff(line, diff) else None


def parse_verdict(content, diff):
    """The first JSON object of an answer that carries a verdict, through the gate;
    `evidence` says that a line of the diff came with it."""
    empty = dict(verdict=None, evidence=False)
    if not content:
        return empty
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", content):
        try:
            obj, _ = decoder.raw_decode(content, match.start())
        except json.JSONDecodeError:
            continue
        verdict = obj.get("verdict") if isinstance(obj, dict) else None
        if isinstance(verdict, str) and verdict.strip().lower() in LABELS:
            kept = through_gate(verdict, obj.get("evidence_line"), diff)
            return dict(verdict=kept,
                        evidence=bool(kept) and in_diff(obj.get("evidence_line"), diff))
    return empty


def _verdict(pass_answers, unit_id):
    return (pass_answers or {}).get(unit_id, {}).get("verdict")


def accuracy(units, labels, answers):
    verdicts = Counter(
        "empty" if _verdict(answers, r["id"]) is None
        else "exact" if _verdict(answers, r["id"]) == labels[r["id"]] else "wrong" for r in units)
    return verdicts["exact"], verdicts


def harness_stats(units, labels, a_pass, b_pass, v_pass=None):
    """The two-producer harness of n° 7: an agreement is delivered without a call, a disagreement
    goes to the verifier; without one, producer a's answer stands (the B3 reading)."""
    agree = [r["id"] for r in units if _verdict(a_pass, r["id"]) is not None
             and _verdict(a_pass, r["id"]) == _verdict(b_pass, r["id"])]
    disagree = [r["id"] for r in units if r["id"] not in set(agree)]
    base = sum(_verdict(a_pass, i) == labels[i] for i in agree)
    return dict(
        agree=len(agree), disagree=disagree, calls=len(disagree),
        without_verifier=base + sum(_verdict(a_pass, i) == labels[i] for i in disagree),
        with_verifier=base + sum(_verdict(v_pass, i) == labels[i] for i in disagree)
        if v_pass is not None else None)


def changed(units, first, second):
    """Units two passes answer differently: an answer against none counts, a unit
    neither pass answers does not -- that unknown is counted by `unanswered`, it is
    not noise."""
    return sum(_verdict(first, r["id"]) != _verdict(second, r["id"]) for r in units)


def unanswered(units, *passes):
    """Units none of these passes answers: the unknowns a stable pair of passes can
    hide."""
    return sum(all(_verdict(p, r["id"]) is None for p in passes) for r in units)


def inversion(units, a, a2, *reversed_passes):
    """The n° 3 convention on the label: A = units two same-order passes answer alike, B = units
    a same-order and a reversed pass answer alike (mean over the crossed pairs)."""
    same = sum(_verdict(a, r["id"]) is not None
               and _verdict(a, r["id"]) == _verdict(a2, r["id"]) for r in units)
    crossed = [sum(_verdict(p, r["id"]) is not None
                   and _verdict(p, r["id"]) == _verdict(q, r["id"]) for r in units)
               for p in (a, a2) for q in reversed_passes]
    ratio = sum(crossed) / len(crossed) / same if crossed and same else None
    band = ("undefined" if ratio is None else "contenu" if ratio >= 0.80
            else "inconclusif" if ratio >= 0.50 else "position")
    return same, crossed, ratio, band


def read_mellum(a, rows):
    if a.route:
        base_url, key = title.reader.route(a.route, a.model)
    else:
        base_url, key = a.base_url, title.reader.read_key(a.env_file, a.env_key)
    title.fresh_out(a.out)
    answered = no_answer = 0
    with Path(a.out).open("w", encoding="utf-8", newline="\n") as sink:
        for index, row in enumerate(rows, 1):
            if a.gate:
                reading = title.reader.gate(a.gate_url, a.gate_tries, a.gate_wait, a.gate)
                if reading.get("verdict") not in title.reader.OPEN_VERDICTS:
                    print("STOP: gate %s after %d readings; %d units left"
                          % (reading.get("verdict"), a.gate_tries, len(rows) - index + 1),
                          flush=True)
                    return 2
                if not title.reader.probe(base_url, key, a.model):
                    print("STOP: probe of 8 tokens unanswered within %d s after %d units; "
                          "%d units left" % (title.reader.PROBE_SECONDS, index - 1,
                                             len(rows) - index + 1), flush=True)
                    return 2
            try:
                content, finish, usage = title.reader.call(
                    base_url, key, a.model, build_prompt(row["subject"], row["diff"], a.reverse),
                    0.0, a.timeout, a.thinking, a.max_tokens)
                answer = dict(id=row["id"], **parse_verdict(content, row["diff"]))
                if answer["verdict"] is None:
                    print("%3d/%d %-12s gated-out finish=%s tokens=%s"
                          % (index, len(rows), row["id"], finish, usage.get("completion_tokens")),
                          flush=True)
            except title.reader.CALL_ERRORS as exc:
                answer = dict(id=row["id"], verdict=None, evidence=False)
                print("%3d/%d %-12s FAILED %s" % (index, len(rows), row["id"],
                                                  type(exc).__name__), flush=True)
            sink.write(json.dumps(answer, ensure_ascii=False) + "\n")
            sink.flush()
            answered += answer["verdict"] is not None
            no_answer += answer["verdict"] is None
    print("producer=mellum answered=%d no_answer=%d units=%d reverse=%s"
          % (answered, no_answer, len(rows), a.reverse))
    return 0 if no_answer == 0 else 1


def facade_answer(result, diff):
    """A facade result through the same gate: its class and the key line its own gate
    checked against the whole prompt, read from the JSON -- the class is not the first
    class name the answer text carries."""
    answer = result.get("answer")
    try:
        obj = json.loads(answer) if isinstance(answer, str) else answer
    except ValueError:
        obj = None
    if not isinstance(obj, dict):
        return dict(verdict=None, evidence=False)
    verdict = through_gate(obj.get("classe"), obj.get("ligne_cle"), diff)
    return dict(verdict=verdict,
                evidence=bool(verdict) and in_diff(obj.get("ligne_cle"), diff))


def read_voltron(a, rows):
    key = title.router.key_of(a.env_file)
    title.fresh_out(a.out)
    answered = no_answer = 0
    batches = [rows[i:i + title.router.BATCH_MAX]
               for i in range(0, len(rows), title.router.BATCH_MAX)]
    with Path(a.out).open("w", encoding="utf-8", newline="\n") as sink:
        for index, batch in enumerate(batches, 1):
            body = dict(type="classify", classes=list(LABELS), class_definitions=DEFINITIONS,
                        items=[build_prompt(r["subject"], r["diff"], a.reverse) for r in batch])
            if a.max_stage:
                body["max_stage"] = a.max_stage
            status, reply = title.router.post(body, key, a.timeout)
            print("batch %d/%d HTTP %s dt=%s" % (index, len(batches), status,
                                                 reply.get("dt_s") if isinstance(reply, dict)
                                                 else "?"), flush=True)
            results = reply.get("results") if isinstance(reply, dict) else None
            if status != 200 or not isinstance(results, list) \
                    or len(results) != len(batch):
                print("UNEXPECTED: %s" % str(reply)[:500], flush=True)
                return 2
            for row, result in zip(batch, results):
                answer = dict(id=row["id"], **facade_answer(result, row["diff"]),
                              stage=result.get("stage"))
                sink.write(json.dumps(answer, ensure_ascii=False) + "\n")
                sink.flush()
                answered += answer["verdict"] is not None
                no_answer += answer["verdict"] is None
    print("producer=voltron answered=%d no_answer=%d units=%d reverse=%s batches=%d "
          "max_stage=%s" % (answered, no_answer, len(rows), a.reverse, len(batches),
                            a.max_stage))
    return 0 if no_answer == 0 else 1


def calibration_path(a):
    """The oos.jsonl fixing the TF-IDF floor: a former lot's when --calibration gives
    one (its weights and threshold apply as is, a term it never saw weighing nothing),
    this lot's own otherwise."""
    return Path(a.calibration or a.dir) / "oos.jsonl"


def own_floor(a, units, labels):
    """This lot's own TF-IDF floor, descriptive: (right, threshold), only when a former
    lot's calibration fixes the one that counts."""
    if not a.calibration:
        return None
    floors, threshold = floors_of(
        units, labels, calibration_pairs(a.repo, a.freeze, Path(a.dir) / "oos.jsonl"))
    return None if floors["tfidf"] is None else (floors["tfidf"], threshold)


def print_floors(floors, threshold, n, own=None, former=False):
    for name, ok in floors.items():
        print("floor %-12s %s" % (name, "not calibrated (give --repo and --freeze)"
                                  if ok is None else "%3d/%d = %.1f %%" % (ok, n, 100.0 * ok / max(1, n))))
    if threshold is not None:
        suffix = " (a former lot's, applied as is)" if former else ""
        print("tfidf threshold: %.4f%s" % (threshold, suffix))
    if former:
        print("floor tfidf of this lot's own calibration, descriptive: %s" % (
            "not calibrated" if own is None
            else "%d/%d, threshold %.4f" % (own[0], n, own[1])))


def cmd_floors(a):
    d = Path(a.dir)
    units = title.read_jsonl(d / "units.jsonl")
    labels = {row["id"]: row["label"] for row in title.read_jsonl(d / "gold.jsonl")}
    pairs = calibration_pairs(a.repo, a.freeze, calibration_path(a))
    floors, threshold = floors_of(units, labels, pairs)
    print_floors(floors, threshold, len(units), own_floor(a, units, labels),
                 bool(a.calibration))
    return 0


def b4_bar(best_floor, n):
    """B4: the harness with verifier reaches the best floor plus 5 % of the lot (5 on
    96, 2 on 40); livrable further needs the verifier on half the lot at most (the
    cost amendment accepted by the engine owner)."""
    return best_floor + round(0.05 * n), n // 2


def cmd_score(a):
    d = Path(a.dir)
    units = title.read_jsonl(d / "units.jsonl")
    labels = {row["id"]: row["label"] for row in title.read_jsonl(d / "gold.jsonl")}
    corpus = json.loads((d / "corpus.json").read_text(encoding="utf-8"))
    n = len(units)
    answers = {}
    for entry in a.answers:
        name, _, path = entry.partition("=")
        answers[name] = {row["id"]: row for row in title.read_jsonl(path)}

    def pct(ok):
        return "%.1f %%" % (100.0 * ok / max(1, n))

    print("units: %d, noise max %d" % (n, corpus["noise_max"]))
    pairs = calibration_pairs(a.repo, a.freeze, calibration_path(a))
    floors, threshold = floors_of(units, labels, pairs)
    print_floors(floors, threshold, n, own_floor(a, units, labels), bool(a.calibration))
    measured = [ok for ok in floors.values() if ok is not None]
    best_floor = max(measured)

    for name in sorted(answers):
        ok, verdicts = accuracy(units, labels, answers[name])
        print("reader %-4s %3d/%d = %s  wrong %d empty %d with-evidence %d" % (
            name, ok, n, pct(ok), verdicts["wrong"], verdicts["empty"],
            sum(1 for ans in answers[name].values() if ans.get("evidence"))))
        stages = Counter(ans["stage"] for ans in answers[name].values() if ans.get("stage"))
        if stages:
            print("  stages of %-4s %s" % (name, dict(stages.most_common())))

    harness = None
    if "a" in answers and "b" in answers:
        harness = harness_stats(units, labels, answers["a"], answers["b"], answers.get("v"))
        print("harness a+b: agree %d, disagree %d (verifier calls)" % (harness["agree"], harness["calls"]))
        print("harness without verifier: %d/%d = %s" % (harness["without_verifier"], n,
                                                        pct(harness["without_verifier"])))
        if harness["with_verifier"] is not None:
            print("harness with verifier: %d/%d = %s" % (harness["with_verifier"], n,
                                                         pct(harness["with_verifier"])))

    noise = noise_b = ratio = None
    if "a" in answers and "a2" in answers:
        noise = changed(units, answers["a"], answers["a2"])
        state = "stable" if noise <= corpus["noise_max"] else "UNSTABLE"
        print("noise a vs a2: %d/%d changed (max %d) -> %s, %d unanswered in both" % (
            noise, n, corpus["noise_max"], state,
            unanswered(units, answers["a"], answers["a2"])))
    if "a" in answers and "a2" in answers and "ar" in answers:
        same, crossed, ratio, band = inversion(units, answers["a"], answers["a2"], answers["ar"])
        print("inversion: A(agree, same order)=%d B(agree, crossed)=%.1f over %d pairs -> "
              "B/A=%s %s" % (same, sum(crossed) / max(1, len(crossed)), len(crossed),
                             "undefined" if ratio is None else "%.3f" % ratio, band))
    if "b" in answers and "b2" in answers:
        noise_b = changed(units, answers["b"], answers["b2"])
        print("b vs b2: %d/%d changed" % (noise_b, n))

    members = {name: accuracy(units, labels, answers[name])[0] for name in ("a", "b") if name in answers}
    best_member = max(members.values()) if members else None
    need = 0.10 * n
    print("bars: best member %s, best floor %d" % (
        "none" if best_member is None else "%d (%s)" % (best_member, pct(best_member)), best_floor))

    # lot 1 is read against reader a's noise, a lot read against a former lot's
    # calibration (B4) against the larger of the two readers'
    tolerance = noise
    if a.calibration and noise_b is not None:
        tolerance = max(noise_b, noise or 0)

    def verdict(holds, value, bar):
        """A reading within the noise of its bar is inconclusive (pre-registration n° 8)."""
        if tolerance is None or abs(value - bar) > tolerance:
            return str(holds)
        return "INCONCLUSIF (%d units from the bar, noise %d)" % (
            abs(value - bar), tolerance)

    if best_member is not None:
        gap = best_member - best_floor
        print("B1 member >= floor+10 points and gap > noise: %s" % verdict(
            gap >= need and (tolerance is None or gap > tolerance), best_member,
            best_floor + need))
        print("swift arm required: %s" % (gap >= need or best_floor < 0.8 * n))
    if harness is not None and harness["with_verifier"] is not None:
        gain = harness["with_verifier"] - best_member
        print("B2 harness >= member with <= %d verifier calls: %s" % (
            n // 2, verdict(harness["with_verifier"] >= best_member
                            and harness["calls"] <= n // 2
                            and (gain >= 0.05 * n or harness["calls"] <= n // 4),
                            harness["with_verifier"], best_member)))
    if harness is not None:
        print("B3 harness without verifier >= best floor: %s" % verdict(
            harness["without_verifier"] >= best_floor, harness["without_verifier"], best_floor))
    if a.calibration:
        if harness is None or harness["with_verifier"] is None:
            print("B4 not read: no verifier pass (--answers v=FILE)")
        else:
            bar, at_most = b4_bar(best_floor, n)
            read = verdict(harness["with_verifier"] >= bar,
                           harness["with_verifier"], bar)
            cost = harness["calls"] <= at_most
            print("B4 harness >= best floor + 5 points (%d on %d): %s"
                  % (bar - best_floor, n, read))
            print("B4 cost: %d Swift calls on %d, %d at most: %s"
                  % (harness["calls"], n, at_most, cost))
            print("livrable: %s" % (read if cost else "False"))
    print("death (a) floors >= 80%% and no member +10 points: %s" % (
        best_floor >= 0.8 * n and (best_member is None or best_member - best_floor < need)))
    if tolerance is not None:
        print("death (b) noise over max: %s" % (tolerance > corpus["noise_max"]))
    if ratio is not None:
        print("death (c) inversion ratio < 0.50: %s" % (ratio < 0.50))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--repo", default=".")
    p.add_argument("--freeze", required=True, help="the commit the corpus is frozen at")
    p.add_argument("--since",
                   help="the freeze of a former lot: its commits stay out of this one")
    p.add_argument("--out", required=True)
    p.add_argument("--sample", type=int, default=SAMPLE)
    p.add_argument("--mutated", type=int, default=MUTATED,
                   help="units of the sample, in hash order, that receive a decoy")
    p.add_argument("--seed", default=SEED)
    p.add_argument("--max-files", type=int, default=MAX_FILES)
    p.add_argument("--max-lines", type=int, default=MAX_LINES)
    p.add_argument("--max-chars", type=int, default=MAX_CHARS)
    p.set_defaults(fn=cmd_build)
    for name, fn in (("floors", cmd_floors), ("score", cmd_score)):
        p = sub.add_parser(name)
        p.add_argument("--dir", default=str(Path(__file__).with_name("subject_diff")))
        p.add_argument("--repo", default=None, help="calibrate the TF-IDF floor: the clone")
        p.add_argument("--freeze", default=None)
        p.add_argument("--calibration", default=None, metavar="DIR",
                       help="the directory of a former lot: its oos.jsonl fixes the "
                            "TF-IDF floor (weights and threshold applied as is); "
                            "this lot's own calibration is printed as descriptive")
        if name == "score":
            p.add_argument("--answers", action="append", default=[], metavar="NAME=FILE",
                           help="reader passes: a, a2 (noise), ar (reversed), b, b2, v (verifier)")
        p.set_defaults(fn=fn)
    p = sub.add_parser("read")
    p.add_argument("--units", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--producer", choices=("mellum", "voltron"), default="mellum")
    p.add_argument("--model", default="po2026-mellum-awq")
    p.add_argument("--base-url", default="http://127.0.0.1:5027/v1")
    p.add_argument("--env-file", default=None)
    p.add_argument("--env-key", default="VLLM_API_KEY")
    p.add_argument("--route", default=None, help="sk-agent config entry, as in copy_bench_reader")
    p.add_argument("--ids", default=None, help="file of unit ids to read (the verifier's units)")
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--max-stage", choices=("a", "b"), default=None,
                   help="voltron: the stage cap sent to the facade; absent = its "
                        "whole chain, coordinator included")
    p.add_argument("--thinking", action="store_true")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--max-tokens", type=int, default=120)
    p.add_argument("--timeout", type=float, default=120.0)
    p.add_argument("--gate", nargs="?", const=str(title.reader.DEFAULT_GATE), default=None)
    p.add_argument("--gate-url", default=None)
    p.add_argument("--gate-tries", type=int, default=1)
    p.add_argument("--gate-wait", type=float, default=60.0)
    p.set_defaults(fn=lambda a: (read_voltron if a.producer == "voltron" else read_mellum)(
        a, title.selected(title.read_jsonl(a.units)[:a.limit or None], a.ids)))
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
