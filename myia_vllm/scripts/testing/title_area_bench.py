#!/usr/bin/env python
"""title_area_bench.py - "title -> area": file a merged PR of the fork under one of eight areas
from its title alone, against floors that use no model (pre-registration n° 7, jsboige/vllm#663).

The gold is mechanical and never shown to a reader: the files the PR's merge commit touched,
each path filed under an area by RULES below -- the first rule that matches a path wins, and
the last area is the catch-all, as pre-registered. A PR whose files all fall in one area is
eligible; the sample is the eligible PRs ranked by a seeded hash of their number, so the draw
does not depend on who reads. The floors learn on the eligible PRs outside the sample.

  build   pulls saved from REST + the clone at the freeze commit -> units.jsonl (id, title),
          gold.jsonl (id, area, files), oos.jsonl (eligible PRs outside the sample) and
          corpus.json (counts, parameters, sha256 of the three files)
  scopes  the scope and type vocabulary of the eligible titles with its counts -- titles only,
          no area: the hand-written half of the lexical floor is written from this and nothing
          else, before any score
  read    one reader over units.jsonl -> answers.jsonl, one {"id": ..., "area": ...} per unit
          (--producer mellum goes through copy_bench_reader's call/route/gate plumbing;
          --producer voltron batches the titles through the :5029 facade's classify contract)
  score   the floors and every reader pass; harness, noise and inversion readings; the bars
  classify  titles -> {"title", "area", "by"} with the learned rule of the committed corpus
          (scope table, then type table, then the outside-set majority): the rule serving
          outside this script, no model and no network
  bis     the pre-registered n° 7-bis: the tables of the committed corpus, frozen there, read
          again on the first 40 eligible PRs merged after that corpus was frozen (same
          eligibility, ordered by merge time) -> units.jsonl, gold.jsonl, answers.jsonl and
          bis.json; bar >= 80 %; exit 0 met, 1 missed, 3 undecidable; no model and no network

Floors (no model):
  majority   the most frequent area of the sample
  lexical    LEXICAL below: scope -> area, then a keyword, then the outside-set majority
  learned    scope -> its most frequent area among the outside PRs, then type -> area, then
             the outside-set majority

Readings (conventions of the n° 3 pre-registration): noise = units two same-order passes of a
producer answer differently (a unit neither pass answers is no change: `score` counts it apart);
inversion = A, the units two same-order passes answer alike, against
B, the units a same-order and a reversed pass answer alike (mean over the crossed pairs) --
B/A >= 0.80 reads as content, 0.50-0.79 as inconclusive, < 0.50 as following the display order.

usage (python -I, from the repository root):
  title_area_bench.py build --pulls .tmp/deep1209/pulls-p*.json --repo . --freeze SHA --out DIR
  title_area_bench.py scopes --dir DIR
  title_area_bench.py read --units DIR/units.jsonl --out DIR/a.jsonl [--producer mellum|voltron]
  title_area_bench.py score --dir DIR --answers a=FILE [--answers a2=...] [--answers ar=...]
      [--answers b=...] [--answers b2=...] [--answers v=...] [--disagreements FILE]
  title_area_bench.py classify --title "docs(seat): ..." [--title ...] [--titles FILE]
      [--units FILE] [--dir DIR]
  title_area_bench.py bis --pulls .tmp/n7bis/pulls-p*.json --repo . --since SHA --freeze SHA
      [--size 40] [--dir DIR] [--out DIR]
"""
import argparse
import glob
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path


def _sibling(name):
    spec = importlib.util.spec_from_file_location(name[:-3], Path(__file__).with_name(name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = _sibling("copy_bench_reader.py")     # call, route, read_key, gate
router = _sibling("voltron_router_run.py")    # key_of, post, answer_class, BATCH_MAX

AREAS = ("harness-docs", "notes-records", "deployment", "bench-harness", "adoption",
         "ops-scripts", "ci-repo", "upstream-other")
DEFINITIONS = {
    "harness-docs": "the seat instructions, READMEs, and the docs and skills kept under myia_vllm",
    "notes-records": "the dated iteration logs and archived material kept under myia_vllm",
    "deployment": "the docker compose profiles, env templates, KV tier, middleware and entrypoints",
    "bench-harness": "the benchmark and test scripts kept under myia_vllm",
    "adoption": "the drivers kept under myia_vllm/scripts/adoption",
    "ops-scripts": "the other myia_vllm scripts and its MCP servers",
    "ci-repo": "the repository configuration, CI workflows, licence and packaging files",
    "upstream-other": "the vLLM source tree and everything else",
}
# (area, exact root paths, path prefixes) -- the first line that matches a path files it; the
# pre-registered vLLM tree, root requirements and every uncovered path fall into the catch-all.
RULES = (
    ("harness-docs",
     ("CLAUDE.md", "AGENTS.md", "README.md", "FLEET-WORKSPACE.md", "models-snapshot.md",
      "refactoring_plan.md", "myia_vllm/CLAUDE.md"),
     ("myia_vllm/README", "myia_vllm/docs/", "myia_vllm/.claude/", ".claude/", ".agents/")),
    ("notes-records", (), ("myia_vllm/_iteration_log/", "myia_vllm/archives/")),
    ("deployment", (),
     ("myia_vllm/configs/", "myia_vllm/.env", "docker/", "myia_vllm/kv_tier/",
      "myia_vllm/middleware/", "myia_vllm/entrypoints/")),
    ("bench-harness", ("myia_vllm/run_all_tests.ps1",),
     ("myia_vllm/scripts/testing/", "myia_vllm/qwen3_benchmark/", "myia_vllm/scripts/tests/",
      "myia_vllm/tests/")),
    ("adoption", (), ("myia_vllm/scripts/adoption/",)),
    ("ops-scripts", (), ("myia_vllm/scripts/", "myia_vllm/mcp/")),
    ("ci-repo",
     (".pre-commit-config.yaml", "DCO", "SECURITY.md", "MANIFEST.in", "mkdocs.yaml",
      "rust-toolchain.toml"),
     (".github/", ".buildkite/", ".git", "LICENSE")),
)
DEFAULT_SEED = "po2026-titre-aire-20261209"
DEFAULT_SAMPLE = 120
BIS_SIZE = 40          # the after-freeze lot: the first eligible PRs merged after the freeze
BIS_BAR = 0.80         # ... read by the frozen tables, which must keep this share of them
FREEZE_DAYS = 7        # ... at least this many days after the corpus was frozen
TITLE = re.compile(r"^\s*([A-Za-z]+)\s*(?:\(([^)]*)\))?\s*!?\s*:\s*(.*)$")
# The hand-written half of the lexical floor: scope -> area, then keywords over the lower-cased
# title, then the outside-set majority. Written from `scopes` and the repository layout alone,
# before any score: a scope the table does not carry falls through to the keywords.
LEXICAL_SCOPES = {
    "claude-md": "harness-docs", "agents": "harness-docs", "fleet": "harness-docs",
    "seats": "harness-docs", "seat": "harness-docs", "seat-po2025": "harness-docs",
    "skill": "harness-docs", "vscode": "harness-docs", "fossils": "harness-docs",
    "notes": "notes-records", "iteration": "notes-records", "iteration-log": "notes-records",
    "incident": "notes-records", "cycle": "notes-records", "census": "notes-records",
    "epic": "notes-records", "s1": "notes-records", "spec": "notes-records",
    "profile": "deployment", "profiles": "deployment", "kv_tier": "deployment",
    "kv-offload": "deployment", "overlay": "deployment", "watchdog": "deployment",
    "monitoring": "deployment", "telemetry": "deployment", "fs-tier": "deployment",
    "vigie": "bench-harness", "bench": "bench-harness", "harness": "bench-harness",
    "adoption": "adoption",
    "gitignore": "ci-repo",
}
LEXICAL_KEYWORDS = (
    (re.compile(r"docker|compose|gpu-util|liveness"), "deployment"),
    (re.compile(r"vigie|benchmark"), "bench-harness"),
    (re.compile(r"iteration log|claude\.md|readme|fleet|seat"), "harness-docs"),
    (re.compile(r"workflow|pre-commit"), "ci-repo"),
)

INSTRUCTION = """You file a merged pull request of a repository under exactly one area, from its title alone.
Answer with one JSON object and nothing else: {"area": "<area name>"}.

Areas:
%s

Title: %s
"""


def area_of(path):
    for area, exact, prefixes in RULES:
        if path in exact or path.startswith(prefixes):
            return area
    return AREAS[-1]


def parse_title(title):
    """(type, scope, subject) of a conventional title; the missing parts are None."""
    match = TITLE.match(title or "")
    if not match:
        return None, None, (title or "").strip()
    kind, scope, subject = match.groups()
    return kind.lower(), (scope or "").strip().lower() or None, subject.strip()


def sample_key(seed, number):
    return (hashlib.sha256(("%s|%d" % (seed, number)).encode("utf-8")).hexdigest(), number)


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines()
            if line.strip()]


def write_jsonl(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def files_of(repo, sha):
    """The files a merge commit touched, or None when it is not a two-parent merge."""
    parents = git(repo, "rev-list", "--parents", "-n", "1", sha).stdout.split()
    if len(parents) < 3:
        return None
    diff = git(repo, "-c", "core.quotepath=false", "diff", "--name-only", sha + "^1", sha)
    return [line for line in diff.stdout.splitlines() if line.strip()]


def load_pulls(patterns):
    """The PR records of every REST page given, one entry per number, first page wins."""
    prs, files = {}, []
    for pattern in patterns:
        for path in sorted(glob.glob(pattern) or [pattern]):
            files.append(path)
            for pr in json.loads(Path(path).read_text(encoding="utf-8-sig")):
                if isinstance(pr, dict) and pr.get("number") is not None:
                    prs.setdefault(pr["number"], pr)
    return prs, files


def single_area_prs(prs, repo, place):
    """The eligible PRs among `prs`: merged, a two-parent merge the clone carries, with files
    that all fall in one area. `place(sha)` says where a merge commit sits: "keep", the reason
    to leave it out, or None when the clone does not carry it."""
    rows, excluded = [], Counter()
    for number in sorted(prs):
        pr = prs[number]
        if not pr.get("merged_at"):
            continue
        sha = pr.get("merge_commit_sha") or ""
        where = place(sha) if sha else None
        if where is None:
            excluded["absent_from_clone"] += 1
            continue
        if where != "keep":
            excluded[where] += 1
            continue
        files = files_of(repo, sha)
        if files is None:
            excluded["not_a_merge"] += 1
            continue
        if not files:
            excluded["no_files"] += 1
            continue
        areas = {area_of(f) for f in files}
        if len(areas) > 1:
            excluded["multi_area"] += 1
            continue
        rows.append(dict(id="pr-%d" % number, number=number, title=pr.get("title") or "",
                         area=areas.pop(), files=sorted(files)))
    return rows, excluded


def cmd_build(a):
    prs, pull_files = load_pulls(a.pulls)

    def place(sha):
        if git(a.repo, "rev-list", "--parents", "-n", "1", sha).returncode:
            return None
        if git(a.repo, "merge-base", "--is-ancestor", sha, a.freeze).returncode:
            return "off_freeze"
        return "keep"

    rows, excluded = single_area_prs(prs, a.repo, place)
    rows.sort(key=lambda r: sample_key(a.seed, r["number"]))
    sample, oos = rows[:a.sample], rows[a.sample:]
    sample.sort(key=lambda r: r["number"])
    oos.sort(key=lambda r: r["number"])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "units.jsonl", [dict(id=r["id"], title=r["title"]) for r in sample])
    write_jsonl(out / "gold.jsonl", [dict(id=r["id"], number=r["number"], area=r["area"],
                                          files=r["files"]) for r in sample])
    write_jsonl(out / "oos.jsonl", oos)
    summary = dict(
        freeze=a.freeze, seed=a.seed, sample_size=a.sample, pulls=pull_files,
        merged_prs=len(rows) + sum(excluded.values()), eligible=len(rows),
        excluded=dict(excluded), sample=len(sample), out_of_sample=len(oos),
        noise_max=8 if len(sample) == DEFAULT_SAMPLE else round(0.07 * len(sample)),
        random_floor_pct=round(100.0 / len(AREAS), 1),
        upstream_other_touching_myia_vllm=sum(
            1 for r in rows if r["area"] == AREAS[-1]
            and any(f.startswith("myia_vllm/") for f in r["files"])),
        sha256={}, bytes={})
    for name in ("units.jsonl", "gold.jsonl", "oos.jsonl"):
        data = (out / name).read_bytes()
        summary["sha256"][name] = hashlib.sha256(data).hexdigest()
        summary["bytes"][name] = len(data)
    (out / "corpus.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in summary.items() if k != "sha256"}, ensure_ascii=False))
    print("sha256 " + " ".join("%s=%s" % (k, v[:16]) for k, v in summary["sha256"].items()))
    return 0


def cmd_scopes(a):
    units = read_jsonl(Path(a.dir) / "units.jsonl")
    oos = read_jsonl(Path(a.dir) / "oos.jsonl")
    scopes, types = Counter(), Counter()
    for row in list(units) + list(oos):
        kind, scope, _ = parse_title(row["title"])
        scopes[scope or "(none)"] += 1
        types[kind or "(none)"] += 1
    for name, counter in (("scopes", scopes), ("types", types)):
        print("%s (%d distinct):" % (name, len(counter)))
        for value, count in counter.most_common():
            print("  %-28s %d" % (value, count))
    return 0


def build_prompt(title, reverse=False):
    names = list(AREAS)[::-1] if reverse else list(AREAS)
    return INSTRUCTION % ("\n".join("- %s: %s" % (name, DEFINITIONS[name]) for name in names),
                          title)


def parse_area(content, unit_id):
    """The first JSON object in an answer that carries an area, folded to lower case."""
    if not content:
        return {"id": unit_id, "area": None}
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", content):
        try:
            obj, _ = decoder.raw_decode(content, match.start())
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("area"), str) and obj["area"].strip():
            return {"id": unit_id, "area": obj["area"].strip().lower()}
    return {"id": unit_id, "area": None}


def selected(rows, ids):
    if not ids:
        return rows
    wanted = {line.strip() for line in Path(ids).read_text(encoding="utf-8").splitlines()
              if line.strip()}
    return [row for row in rows if row["id"] in wanted]


def fresh_out(path):
    if Path(path).exists() and Path(path).stat().st_size:
        raise SystemExit("%s is not empty: one pass = one file, write the pass to a fresh name"
                         % path)


def read_mellum(a, rows):
    if a.route:
        base_url, key = reader.route(a.route, a.model)
    else:
        base_url, key = a.base_url, reader.read_key(a.env_file, a.env_key)
    fresh_out(a.out)
    answered = no_answer = 0
    with Path(a.out).open("w", encoding="utf-8", newline="\n") as sink:
        for index, row in enumerate(rows, 1):
            if a.gate:
                reading = reader.gate(a.gate_url, a.gate_tries, a.gate_wait, a.gate)
                if reading.get("verdict") not in reader.OPEN_VERDICTS:
                    print("STOP: gate %s after %d readings; %d units left"
                          % (reading.get("verdict"), a.gate_tries, len(rows) - index + 1),
                          flush=True)
                    return 2
            try:
                content, finish, usage = reader.call(base_url, key, a.model,
                                                     build_prompt(row["title"], a.reverse),
                                                     0.0, a.timeout, False, a.max_tokens)
                answer = parse_area(content, row["id"])
                if answer["area"] is None:
                    print("%3d/%d %-14s no-json finish=%s tokens=%s"
                          % (index, len(rows), row["id"], finish,
                             usage.get("completion_tokens")), flush=True)
            except reader.CALL_ERRORS as exc:
                answer = {"id": row["id"], "area": None}
                print("%3d/%d %-14s FAILED %s" % (index, len(rows), row["id"],
                                                  type(exc).__name__), flush=True)
            sink.write(json.dumps(answer, ensure_ascii=False) + "\n")
            sink.flush()
            answered += answer["area"] is not None
            no_answer += answer["area"] is None
    print("producer=mellum answered=%d no_answer=%d units=%d reverse=%s"
          % (answered, no_answer, len(rows), a.reverse))
    return 0 if no_answer == 0 else 1


def read_voltron(a, rows):
    key = router.key_of(a.env_file)
    classes = list(AREAS)[::-1] if a.reverse else list(AREAS)
    fresh_out(a.out)
    answered = no_answer = 0
    batches = [rows[i:i + router.BATCH_MAX] for i in range(0, len(rows), router.BATCH_MAX)]
    with Path(a.out).open("w", encoding="utf-8", newline="\n") as sink:
        for index, batch in enumerate(batches, 1):
            body = dict(type="classify", classes=classes, class_definitions=DEFINITIONS,
                        items=[row["title"] for row in batch])
            status, reply = router.post(body, key, a.timeout)
            print("batch %d/%d HTTP %s dt=%s" % (index, len(batches), status,
                                                 reply.get("dt_s") if isinstance(reply, dict)
                                                 else "?"), flush=True)
            results = reply.get("results") if isinstance(reply, dict) else None
            if status != 200 or not isinstance(results, list) or len(results) != len(batch):
                print("UNEXPECTED: %s" % str(reply)[:500], flush=True)
                return 2
            for row, result in zip(batch, results):
                area = router.answer_class(result, classes)
                # the facade answers at stage a (its local worker) or b (the duo): keep which
                sink.write(json.dumps(dict(id=row["id"], area=area,
                                           stage=result.get("stage")), ensure_ascii=False)
                           + "\n")
                sink.flush()
                answered += area is not None
                no_answer += area is None
    print("producer=voltron answered=%d no_answer=%d units=%d reverse=%s batches=%d"
          % (answered, no_answer, len(rows), a.reverse, len(batches)))
    return 0 if no_answer == 0 else 1


def best_area(counter):
    """The most frequent area; ties go to the earlier area of the closed list."""
    return max(counter, key=lambda area: (counter[area], -AREAS.index(area))) if counter else None


def learn_tables(rows):
    """(scope -> area, type -> area, fallback), learned on the rows outside the sample."""
    scopes, types, all_areas = {}, {}, Counter()
    for row in rows:
        kind, scope, _ = parse_title(row["title"])
        all_areas[row["area"]] += 1
        for key, table in ((scope, scopes), (kind, types)):
            if key is not None:
                table.setdefault(key, Counter())[row["area"]] += 1
    return ({key: best_area(counter) for key, counter in scopes.items()},
            {key: best_area(counter) for key, counter in types.items()},
            best_area(all_areas))


def classify_title(title, tables):
    """The learned rule's answer and which table gave it: scope, then type, then fallback."""
    scope_table, type_table, fallback = tables
    kind, scope, _ = parse_title(title)
    if scope is not None and scope_table.get(scope):
        return scope_table[scope], "scope"
    if kind is not None and type_table.get(kind):
        return type_table[kind], "type"
    return fallback, "fallback"


def predict_learned(title, tables):
    return classify_title(title, tables)[0]


def predict_lexical(title, fallback):
    kind, scope, _ = parse_title(title)
    if scope is not None and scope in LEXICAL_SCOPES:
        return LEXICAL_SCOPES[scope]
    lowered = (title or "").lower()
    for pattern, area in LEXICAL_KEYWORDS:
        if pattern.search(lowered):
            return area
    return fallback


def judge(gold, answer):
    """One answer against one unit: exact, wrong, or empty (no answer, no line, no area)."""
    area = answer.get("area") if answer else None
    if area is None:
        return "empty"
    return "exact" if area == gold else "wrong"


def accuracy(units, gold, answers):
    verdicts = Counter(judge(gold[r["id"]], answers.get(r["id"])) for r in units)
    return verdicts["exact"], verdicts


def _area(pass_answers, unit_id):
    return (pass_answers or {}).get(unit_id, {}).get("area")


def harness_stats(units, gold, a_pass, b_pass, v_pass=None):
    """The two-producer harness: an agreement is delivered without a call, a disagreement goes
    to the verifier; without one, producer a's answer stands (the B3 reading)."""
    agree = [r["id"] for r in units
             if _area(a_pass, r["id"]) is not None
             and _area(a_pass, r["id"]) == _area(b_pass, r["id"])]
    agreed = set(agree)
    disagree = [r["id"] for r in units if r["id"] not in agreed]
    base = sum(_area(a_pass, i) == gold[i] for i in agree)
    return dict(
        agree=len(agree), disagree=disagree, calls=len(disagree),
        without_verifier=base + sum(_area(a_pass, i) == gold[i] for i in disagree),
        with_verifier=(base + sum(_area(v_pass, i) == gold[i] for i in disagree)
                       if v_pass is not None else None),
        verifier_missing=(sum(_area(v_pass, i) is None for i in disagree)
                          if v_pass is not None else None))


def changed(units, first, second):
    """Units two passes answer differently: an answer against none counts, a unit neither
    pass answers does not -- that unknown is counted by `unanswered`, it is not noise."""
    return sum(_area(first, r["id"]) != _area(second, r["id"]) for r in units)


def unanswered(units, *passes):
    """Units none of these passes answers: the unknowns a stable pair of passes can hide."""
    return sum(all(_area(p, r["id"]) is None for p in passes) for r in units)


def inversion(units, a, a2, *reversed_passes):
    """The n° 3 convention: A = units two same-order passes answer alike, B = units a same-order
    and a reversed pass answer alike (mean over the crossed pairs). B/A >= 0.80 reads as content,
    0.50-0.79 as inconclusive, < 0.50 as following the display order; None when A is 0."""
    same = sum(_area(a, r["id"]) is not None
               and _area(a, r["id"]) == _area(a2, r["id"]) for r in units)
    crossed = [sum(_area(p, r["id"]) is not None
                   and _area(p, r["id"]) == _area(q, r["id"]) for r in units)
               for p in (a, a2) for q in reversed_passes]
    ratio = sum(crossed) / len(crossed) / same if crossed and same else None
    band = ("undefined" if ratio is None else "contenu" if ratio >= 0.80
            else "inconclusif" if ratio >= 0.50 else "position")
    return same, crossed, ratio, band


def cmd_score(a):
    d = Path(a.dir)
    units = read_jsonl(d / "units.jsonl")
    gold = {row["id"]: row["area"] for row in read_jsonl(d / "gold.jsonl")}
    corpus = json.loads((d / "corpus.json").read_text(encoding="utf-8"))
    tables = learn_tables(read_jsonl(d / "oos.jsonl"))
    n = len(units)
    answers = {}
    for entry in a.answers:
        name, _, path = entry.partition("=")
        answers[name] = {row["id"]: row for row in read_jsonl(path)}

    def pct(ok):
        return "%.1f %%" % (100.0 * ok / max(1, n))

    print("units: %d, noise max %d, random %.1f %%" % (n, corpus["noise_max"], 100.0 / len(AREAS)))
    floors = {}
    majority = best_area(Counter(gold[r["id"]] for r in units))
    floors["majority"] = sum(majority == gold[r["id"]] for r in units)
    floors["lexical"] = sum(predict_lexical(r["title"], tables[2]) == gold[r["id"]]
                            for r in units)
    floors["learned"] = sum(predict_learned(r["title"], tables) == gold[r["id"]] for r in units)
    for name, ok in floors.items():
        print("floor %-9s %3d/%d = %s" % (name, ok, n, pct(ok)))
    best_floor = max(floors.values())
    print("best floor: %d (%s)" % (best_floor, pct(best_floor)))

    for name in sorted(answers):
        ok, verdicts = accuracy(units, gold, answers[name])
        unknown = sum(1 for ans in answers[name].values()
                      if ans.get("area") is not None and ans["area"] not in AREAS)
        print("reader %-4s %3d/%d = %s  wrong %d empty %d unknown-area %d" % (
            name, ok, n, pct(ok), verdicts["wrong"], verdicts["empty"], unknown))
        stages = Counter(ans["stage"] for ans in answers[name].values() if ans.get("stage"))
        if stages:
            print("  stages of %-4s %s" % (name, dict(stages.most_common())))

    harness = None
    if "a" in answers and "b" in answers:
        harness = harness_stats(units, gold, answers["a"], answers["b"], answers.get("v"))
        print("harness a+b: agree %d, disagree %d (verifier calls)" % (
            harness["agree"], harness["calls"]))
        if a.disagreements:
            Path(a.disagreements).write_text(
                "\n".join(harness["disagree"]) + ("\n" if harness["disagree"] else ""),
                encoding="utf-8", newline="\n")
        print("harness without verifier: %d/%d = %s" % (
            harness["without_verifier"], n, pct(harness["without_verifier"])))
        if harness["with_verifier"] is not None:
            print("harness with verifier: %d/%d = %s  (verifier unanswered on %d disagreements)"
                  % (harness["with_verifier"], n, pct(harness["with_verifier"]),
                     harness["verifier_missing"]))

    noise = ratio = None
    if "a" in answers and "a2" in answers:
        noise = changed(units, answers["a"], answers["a2"])
        print("noise a vs a2: %d/%d changed (max %d) -> %s, %d unanswered in both" % (
            noise, n, corpus["noise_max"],
            "stable" if noise <= corpus["noise_max"] else "UNSTABLE",
            unanswered(units, answers["a"], answers["a2"])))
    if "a" in answers and "a2" in answers and "ar" in answers:
        same, crossed, ratio, band = inversion(units, answers["a"], answers["a2"], answers["ar"])
        print("inversion: A(agree, same order)=%d B(agree, crossed)=%.1f over %d pairs -> "
              "B/A=%s %s" % (same, sum(crossed) / max(1, len(crossed)), len(crossed),
                             "undefined" if ratio is None else "%.3f" % ratio, band))
    if "b" in answers and "b2" in answers:
        print("noise b vs b2: %d/%d changed" % (changed(units, answers["b"], answers["b2"]), n))

    members = {name: accuracy(units, gold, answers[name])[0]
               for name in ("a", "b") if name in answers}
    best_member = max(members.values()) if members else None
    print("bars: best member %s, best floor %d" % (
        "none" if best_member is None else "%d (%s)" % (best_member, pct(best_member)),
        best_floor))
    if best_member is not None:
        gap = best_member - best_floor
        b1 = (best_member >= best_floor + 10
              and (noise is None or 100.0 * gap / n > 100.0 * noise / n))
        print("B1 member >= floor+10 and gap > noise: %s%s" % (
            b1, " (noise unmeasured)" if noise is None else ""))
        print("swift arm required: %s" % (best_member >= best_floor + 10 or best_floor < 0.8 * n))
    if harness is not None and harness["with_verifier"] is not None:
        print("B2 harness >= member with <= 60 verifier calls: %s" % (
            harness["with_verifier"] >= best_member and harness["calls"] <= 60))
    if harness is not None:
        print("B3 harness without verifier >= best floor: %s" % (
            harness["without_verifier"] >= best_floor))
    print("death (a) floors >= 80%% and no member +10: %s" % (
        best_floor >= 0.8 * n and (best_member is None or best_member < best_floor + 10)))
    if noise is not None:
        print("death (b) noise over max: %s" % (noise > corpus["noise_max"]))
    if ratio is not None:
        print("death (c) inversion ratio < 0.50: %s" % (ratio < 0.50))
    return 0


def cmd_classify(a):
    tables = learn_tables(read_jsonl(Path(a.dir) / "oos.jsonl"))
    rows = [dict(title=title) for title in (a.title or ())]
    if a.titles:
        rows += [dict(title=line.strip()) for line in
                 Path(a.titles).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if a.units:
        rows += read_jsonl(a.units)
    if not rows:
        raise SystemExit("classify needs --title, --titles FILE or --units FILE")
    for row in rows:
        area, by = classify_title(row.get("title") or "", tables)
        answer = dict(id=row["id"]) if row.get("id") is not None else {}
        answer.update(title=row.get("title") or "", area=area, by=by)
        print(json.dumps(answer, ensure_ascii=False))
    return 0


def cmd_bis(a):
    """The pre-registered n° 7-bis: the tables learned on the committed corpus and frozen there,
    read again on the first PRs merged after that corpus was frozen -- the same eligibility and
    the same rule, no model and no network. Exit 0 when the bar is met, 1 when it is missed,
    3 when the lot cannot decide."""
    stamps = [git(a.repo, "show", "-s", "--format=%ct", sha) for sha in (a.since, a.freeze)]
    if any(r.returncode or not r.stdout.strip() for r in stamps):
        print("UNDECIDABLE: --since or --freeze is not a commit of the clone")
        return 3
    days = (int(stamps[1].stdout.strip()) - int(stamps[0].stdout.strip())) / 86400.0
    if days < FREEZE_DAYS:
        print("UNDECIDABLE: the lot's freeze comes %.1f days after the corpus freeze; the reading "
              "waits for %d days, as pre-registered" % (days, FREEZE_DAYS))
        return 3
    prs, pull_files = load_pulls(a.pulls)
    corpus = Path(a.dir)
    tables = learn_tables(read_jsonl(corpus / "oos.jsonl"))

    def place(sha):
        if git(a.repo, "rev-list", "--parents", "-n", "1", sha).returncode:
            return None
        if git(a.repo, "merge-base", "--is-ancestor", sha, a.since).returncode == 0:
            return "before_freeze"
        if git(a.repo, "merge-base", "--is-ancestor", sha, a.freeze).returncode:
            return "off_freeze"
        return "keep"

    rows, excluded = single_area_prs(prs, a.repo, place)
    rows.sort(key=lambda r: (prs[r["number"]].get("merged_at") or "", r["number"]))
    lot, later = rows[:a.size], rows[a.size:]
    answers = []
    for row in lot:
        area, by = classify_title(row["title"], tables)
        answers.append(dict(id=row["id"], area=area, by=by, exact=area == row["area"]))
    n = len(lot)
    exact = sum(answer["exact"] for answer in answers)
    answered_by = Counter(answer["by"] for answer in answers)
    exact_by = Counter(answer["by"] for answer in answers if answer["exact"])
    lexical = sum(predict_lexical(row["title"], tables[2]) == row["area"] for row in lot)
    majority = best_area(Counter(row["area"] for row in lot))
    majority_ok = sum(majority == row["area"] for row in lot)
    verdict = ("undecidable" if n < a.size
               else "bar-met" if exact >= BIS_BAR * n else "bar-missed")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "units.jsonl", [dict(id=r["id"], title=r["title"]) for r in lot])
    write_jsonl(out / "gold.jsonl", [dict(id=r["id"], number=r["number"], area=r["area"],
                                          files=r["files"]) for r in lot])
    write_jsonl(out / "answers.jsonl", [dict(id=q["id"], area=q["area"], by=q["by"])
                                        for q in answers])
    summary = dict(
        since=a.since, freeze=a.freeze, days_after_freeze=round(days, 2), size=a.size,
        order="merged_at, then number", bar=BIS_BAR,
        corpus=str(corpus).replace("\\", "/"), pulls=pull_files,
        merged_after_freeze=len(rows) + sum(count for reason, count in excluded.items()
                                            if reason != "before_freeze"),
        eligible_after_freeze=len(rows), excluded=dict(excluded), lot=n, later=len(later),
        learned=dict(exact=exact, pct=round(100.0 * exact / max(1, n), 1),
                     answered=dict(answered_by), exact_by=dict(exact_by)),
        lexical=dict(exact=lexical, pct=round(100.0 * lexical / max(1, n), 1)),
        majority=dict(area=majority, exact=majority_ok,
                      pct=round(100.0 * majority_ok / max(1, n), 1)),
        tables_sha256=hashlib.sha256((corpus / "oos.jsonl").read_bytes()).hexdigest(),
        verdict=verdict, sha256={}, bytes={})
    for name in ("units.jsonl", "gold.jsonl", "answers.jsonl"):
        data = (out / name).read_bytes()
        summary["sha256"][name] = hashlib.sha256(data).hexdigest()
        summary["bytes"][name] = len(data)
    (out / "bis.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n",
                                  encoding="utf-8", newline="\n")
    print("after-freeze lot: %d of %d eligible PRs merged after %s (%d later ones left out); "
          "excluded %s" % (n, len(rows), a.since[:10], len(later), dict(excluded)))
    print("frozen tables     %3d/%d = %4.1f %%  answered %s, exact %s" % (
        exact, n, summary["learned"]["pct"], dict(answered_by), dict(exact_by)))
    print("lexical floor     %3d/%d = %4.1f %%" % (lexical, n, summary["lexical"]["pct"]))
    print("majority of lot   %3d/%d = %4.1f %%  (%s)" % (
        majority_ok, n, summary["majority"]["pct"], majority))
    print("bar >= %.0f %%: %s" % (
        100 * BIS_BAR, {"bar-met": "MET", "bar-missed": "MISSED",
                        "undecidable": "UNDECIDABLE, fewer than %d eligible PRs" % a.size}
        [verdict]))
    print("sha256 " + " ".join("%s=%s" % (k, v[:16]) for k, v in summary["sha256"].items()))
    return {"bar-met": 0, "bar-missed": 1, "undecidable": 3}[verdict]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("build")
    p.add_argument("--pulls", nargs="+", required=True, metavar="FILE",
                   help="REST pages of pulls?state=closed, saved as JSON")
    p.add_argument("--repo", default=".")
    p.add_argument("--freeze", required=True, help="the commit the corpus is frozen at")
    p.add_argument("--sample", type=int, default=DEFAULT_SAMPLE)
    p.add_argument("--seed", default=DEFAULT_SEED)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("scopes")
    p.add_argument("--dir", required=True)
    p.set_defaults(fn=cmd_scopes)
    p = sub.add_parser("read")
    p.add_argument("--units", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--producer", choices=("mellum", "voltron"), default="mellum")
    p.add_argument("--model", default="po2026-mellum-awq")
    p.add_argument("--base-url", default="http://127.0.0.1:5027/v1")
    p.add_argument("--env-file", default=None,
                   help="mellum: the env file carrying the key; voltron: the facade key file")
    p.add_argument("--env-key", default="VLLM_API_KEY")
    p.add_argument("--route", default=None, help="sk-agent config entry, as in copy_bench_reader")
    p.add_argument("--ids", default=None, help="file of unit ids to read (the verifier's units)")
    p.add_argument("--reverse", action="store_true")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--max-tokens", type=int, default=40)
    p.add_argument("--timeout", type=float, default=120.0)
    p.add_argument("--gate", nargs="?", const=str(reader.DEFAULT_GATE), default=None)
    p.add_argument("--gate-url", default=None)
    p.add_argument("--gate-tries", type=int, default=1)
    p.add_argument("--gate-wait", type=float, default=60.0)
    p.set_defaults(fn=lambda a: (read_voltron if a.producer == "voltron" else read_mellum)(
        a, selected(read_jsonl(a.units)[:a.limit or None], a.ids)))
    p = sub.add_parser("score")
    p.add_argument("--dir", required=True)
    p.add_argument("--answers", action="append", default=[], metavar="NAME=FILE",
                   help="reader passes: a, a2 (noise), ar (reversed), b, b2, v (verifier)")
    p.add_argument("--disagreements", default=None,
                   help="write the ids where a and b disagree: the verifier's --ids file")
    p.set_defaults(fn=cmd_score)
    p = sub.add_parser("classify")
    p.add_argument("--dir", default=str(Path(__file__).with_name("title_area")),
                   help="the committed corpus (its oos.jsonl holds the learned tables)")
    p.add_argument("--title", action="append", metavar="TEXT")
    p.add_argument("--titles", metavar="FILE", help="one title per line")
    p.add_argument("--units", metavar="FILE", help="jsonl rows carrying at least a title")
    p.set_defaults(fn=cmd_classify)
    p = sub.add_parser("bis")
    p.add_argument("--pulls", nargs="+", required=True, metavar="FILE",
                   help="REST pages of pulls?state=closed, saved as JSON")
    p.add_argument("--repo", default=".")
    p.add_argument("--since", required=True,
                   help="the commit the committed corpus was frozen at: the PRs merged there or "
                        "before are left out")
    p.add_argument("--freeze", required=True,
                   help="the commit the after-freeze lot is frozen at (at least 7 days later)")
    p.add_argument("--size", type=int, default=BIS_SIZE)
    p.add_argument("--dir", default=str(Path(__file__).with_name("title_area")),
                   help="the committed corpus (its oos.jsonl holds the frozen tables)")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_bis)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

