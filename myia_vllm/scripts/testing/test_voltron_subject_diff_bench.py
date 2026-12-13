#!/usr/bin/env python3
"""Tests du banc « sujet ↔ diff » (subject_diff_bench.py) : nombre et identifiant
forts, leurre proche, tirage au hash semé, constructeur sur un dépôt git jetable
(bornes d'un lot : un lot ancien en reste exclu, lot 1 publié reproduit), exclusions,
planchers sans modèle, gate commune au lecteur direct et à la façade,
plafond d'étage, invite, harnais, bruit et inversion. SANS modèle et SANS réseau.

Exécution : pytest myia_vllm/scripts/testing/test_voltron_subject_diff_bench.py
"""
import hashlib
import importlib.util
import json
import os
import subprocess
from collections import Counter

import pytest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "subject_diff_bench.py")
spec = importlib.util.spec_from_file_location("subject_diff_bench", SRC)
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)
read_jsonl = bench.title.read_jsonl

NB = "myia_vllm/scripts/nb_coder/"
TESTING = "myia_vllm/scripts/testing/"
LANE = "myia-po-2026:Embeddings"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True)


def commit(repo, subject, files, lane=LANE):
    for path, text in files.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    git(repo, "add", "-A")
    if lane:
        git(repo, "commit", "-qm", subject, "-m", "Lane: %s" % lane)
    else:
        git(repo, "commit", "-qm", subject)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


USABLE = {  # key: (subject, file) -- four commits of one scope, then two scopes of two and one
    "runner": ("docs(nb_coder): add the runner", NB + "runner.md"),
    "gate": ("docs(nb_coder): add the gate", NB + "gate.md"),
    "budget": ("docs(nb_coder): add the budget", NB + "budget.md"),
    "repair": ("docs(nb_coder): add the repair", NB + "repair.md"),
    "vigie": ("fix(vigie): retry the cold search 20261209", TESTING + "vigie_x.py"),
    "score": ("fix(bench): score the 20261209 corpus", TESTING + "bench_y.py"),
    "floor": ("fix(bench): calibrate the floor", TESTING + "bench_z.py"),
}
OUTSIDE = {  # in the universe but without a decoy, or outside the size limits
    "notes": ("docs(notes): log entry", {"myia_vllm/_iteration_log/n.md": "x\n"}),
    "wide": ("feat(wide): touch four files", {"w%d.txt" % i: "x\n" for i in range(4)}),
    "long": ("feat(long): add many lines",
             {"big.txt": "".join("line %03d\n" % i for i in range(130))}),
    "binary": ("feat(binary): add a blob", {"blob.bin": b"\x00\x01\x02\xff"}),
    "huge": ("feat(huge): a long text",
             {"huge.txt": "".join("%012d %s\n" % (i * 111111111111, "x" * 40) for i in range(10))}),
}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Seven usable lane commits, one without a decoy, five outside the universe or its limits.
    Dated: the sha of a commit ranks it in the sample, so the clock would draw another corpus
    at every run -- and on some draws no floor is wrong on 5 units, which turns B1 to False."""
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, "2026-12-09T12:00:00+00:00")
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.email", "bench@test"), ("user.name", "bench"),
                       ("commit.gpgsign", "false"), ("core.hooksPath", str(tmp_path)),
                       ("core.autocrlf", "false")):
        git(repo, "config", key, value)
    shas = {"root": commit(repo, "root", {"CLAUDE.md": "x\n"}, lane=None)}
    for key, (subject, path) in USABLE.items():
        shas[key] = commit(repo, subject, {path: "STAMP = 20261209\n" if key == "vigie"
                                           else "# %s\n" % key})
    for key, (subject, files) in OUTSIDE.items():
        shas[key] = commit(repo, subject, files)
    commit(repo, "feat(move): add a file to move", {"old/place.txt": "same content\n"})
    (repo / "new").mkdir()
    git(repo, "mv", "old/place.txt", "new/place.txt")
    git(repo, "commit", "-qm", "refactor(move): rename the file", "-m", "Lane: %s" % LANE)
    shas["moved"] = git(repo, "rev-parse", "HEAD").stdout.strip()
    commit(repo, "chore: no lane here", {"nolane.txt": "x\n"}, lane=None)
    commit(repo, "update stuff", {"free.txt": "x\n"})
    return repo, shas


def build(repo, shas, out, *more):
    return bench.main(["build", "--repo", str(repo), "--freeze", shas["moved"], "--out", str(out),
                       "--max-chars", "450", *more])


def floor_line(name, right, n):
    return "floor %-12s %3d/%d = %.1f %%" % (name, right, n, 100.0 * right / max(1, n))


def test_a_number_or_an_identifier_of_six_characters_or_more_is_strong():
    assert bench.strong_tokens("MSYS_NO_PATHCONV v0_340 20261209 Qdrant a_b_c_d medium watchdog") == \
        {"msys_no_pathconv", "v0_340", "20261209", "qdrant", "a_b_c_d"}
    assert bench.strong_tokens("fix(x): a short note") == set()


def test_the_decoy_is_close_and_shares_no_number_nor_identifier_with_the_diff():
    runner, gate = NB + "runner.md", NB + "gate.md"
    commits = {
        "t": dict(subject="docs(nb_coder): add the runner", files=[runner]),
        "shares": dict(subject="docs(nb_coder): log RUNNER_ID", files=[NB + "log.md"]),
        "same": dict(subject="docs(nb_coder): add the runner", files=[gate]),
        "far": dict(subject="docs(nb_coder): add the gate", files=[gate]),
    }
    parsed = {sha: bench.title.parse_title(c["subject"]) for sha, c in commits.items()}
    patch = "+++ b/%s\n+CALL = RUNNER_ID\n" % runner
    # the scope names the directory: it is what makes the decoy close, so it is not an exclusion
    assert bench.decoy_for("t", parsed, commits, patch, Counter({"nb_coder": 4}), "s") == \
        ("far", "scope")
    # fewer than 4 commits of that scope: close is the same type and the same area, nothing exempt
    for sha, subject in (("t", "docs(vigie): add the runner"), ("far", "docs(vigie): add the gate")):
        commits[sha]["subject"] = subject
        parsed[sha] = bench.title.parse_title(subject)
    assert bench.decoy_for("t", parsed, commits, patch, Counter(), "s") == ("far", "type-area")
    commits["far"]["subject"] = "docs(vigie): wire nb_coder"
    parsed["far"] = bench.title.parse_title(commits["far"]["subject"])
    assert bench.decoy_for("t", parsed, commits, patch + "import nb_coder\n", Counter(), "s") is None


def test_build_freezes_the_small_lane_commits_half_of_them_with_a_decoy(repo, tmp_path):
    repo, shas = repo
    out, again = tmp_path / "corpus", tmp_path / "again"
    assert build(repo, shas, out, "--sample", "10", "--mutated", "3") == 0
    corpus = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    assert (corpus["lane_commits"], corpus["conventional"], corpus["eligible"],
            corpus["sample_size"], corpus["out_of_sample"], corpus["mutated_units"],
            corpus["context"]) == (14, 14, 9, 7, 0, 3, 0)
    assert corpus["excluded"] == {"files": 1, "lines": 1, "binary": 1, "rename_only": 1,
                                  "chars": 1, "no_decoy": 2}
    subjects = {shas[key]: subject for key, (subject, _) in USABLE.items()}
    gold = read_jsonl(out / "gold.jsonl")
    by_target = {row["target"]: row for row in gold}
    by_id = {row["id"]: row for row in gold}
    usable = list(subjects)
    ranked = sorted(usable, key=lambda s: bench.rank_of(bench.SEED, s))
    assert [row["target"] for row in gold] == sorted(usable)
    assert {row["target"] for row in gold if row["label"] == "mismatch"} == set(ranked[:3])
    assert (by_target[shas["vigie"]]["decoy"], by_target[shas["vigie"]]["decoy_class"]) == \
        (shas["floor"], "type-area")
    four = {shas[k] for k in ("runner", "gate", "budget", "repair")}
    assert all(by_target[sha]["decoy_class"] == "scope" and by_target[sha]["decoy"] in four - {sha}
               for sha in four)
    units = read_jsonl(out / "units.jsonl")
    assert [u["id"] for u in units] == [row["id"] for row in gold]
    for unit in units:
        row = by_id[unit["id"]]
        assert unit["subject"] == subjects[row["decoy"] if row["label"] == "mismatch"
                                            else row["target"]]
        added = bench.strong_tokens(subjects[row["decoy"]]) - \
            bench.strong_tokens(subjects[row["target"]])
        assert not added & bench.strong_tokens(unit["diff"])
        assert unit["id"] == "c-" + row["target"][:10]
    assert (out / ".gitattributes").read_text(encoding="utf-8").endswith("* eol=lf\n")
    assert all(len(value) == 64 for value in corpus["sha256"].values())
    assert build(repo, shas, again, "--sample", "10", "--mutated", "3") == 0
    assert all((out / name).read_bytes() == (again / name).read_bytes()
               for name in ("units.jsonl", "gold.jsonl", "oos.jsonl", "corpus.json"))


def test_the_units_outside_the_sample_keep_the_fingerprint_of_their_diff(repo, tmp_path):
    repo, shas = repo
    out = tmp_path / "corpus"
    assert build(repo, shas, out, "--sample", "5", "--mutated", "2") == 0
    usable = [shas[k] for k in USABLE]
    ranked = sorted(usable, key=lambda s: bench.rank_of(bench.SEED, s))
    outside = read_jsonl(out / "oos.jsonl")
    assert [row["sha"] for row in outside] == sorted(ranked[5:])
    assert all(row["diff_sha256"] == hashlib.sha256(
        bench.patch_of(repo, row["sha"]).encode("utf-8")).hexdigest() for row in outside)


def test_a_lower_bound_keeps_a_former_lot_out_of_the_next_one(repo, tmp_path, capsys):
    repo, shas = repo
    # the fixture's last lane commit stands after the bound and has no decoy
    tail = git(repo, "rev-parse", "HEAD").stdout.strip()
    new = {key: commit(repo, "fix(bench): add the %s" % key,
                       {TESTING + "bench/%s.py" % key: "x\n"})
           for key in ("report", "table", "chart")}
    freeze = new["chart"]
    former = {shas[k] for k in USABLE} | {shas["moved"]}
    # no bound: the former lot is the universe again
    assert former | {tail} | set(new.values()) <= set(bench.lane_commits(repo, freeze))
    later = bench.lane_commits(repo, freeze, shas["moved"])
    assert set(later) == {tail} | set(new.values()) and \
        not former & set(bench.sized(repo, freeze, shas["moved"]))
    out = tmp_path / "lot2"
    assert bench.main(["build", "--repo", str(repo), "--freeze", freeze,
                       "--since", shas["moved"], "--out", str(out),
                       "--sample", "1", "--mutated", "1"]) == 0
    corpus = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    assert (corpus["since"], corpus["lane_commits"], corpus["eligible"],
            corpus["sample_size"], corpus["out_of_sample"]) == \
        (shas["moved"], 4, 3, 1, 2)
    rows = read_jsonl(out / "gold.jsonl") + read_jsonl(out / "oos.jsonl")
    targets = {row.get("target", row.get("sha")) for row in rows}
    assert targets | {row["decoy"] for row in rows} == set(new.values())
    # the floors ask the clone for subjects by sha: they need no bound
    assert bench.main(["floors", "--dir", str(out), "--repo", str(repo),
                       "--freeze", freeze]) == 0
    assert "not calibrated" not in capsys.readouterr().out

    # a bound that is no ancestor excludes nothing, and an empty range: both are refused
    git(repo, "checkout", "-q", "-b", "side", shas["moved"])
    side = commit(repo, "docs(side): off the main line", {"side.txt": "x\n"})
    git(repo, "checkout", "-q", "main")
    for bound, message in ((side, "ancestor"), (freeze, "no lane commit")):
        with pytest.raises(SystemExit, match=message):
            bench.main(["build", "--repo", str(repo), "--freeze", freeze,
                        "--since", bound, "--out", str(tmp_path / "refused")])
    assert not (tmp_path / "refused").exists()


LOT1 = "0b62bfa62abbad6aa1d85a910687d80d4f052790"
ROOT = os.path.normpath(os.path.join(os.path.dirname(SRC), "..", "..", ".."))


@pytest.mark.skipif(git(ROOT, "cat-file", "-e", LOT1).returncode,
                    reason="a shallow clone: lot 1 is not in its history")
def test_the_builder_still_reproduces_lot_1(tmp_path):
    """Lot 1 is published with the sha256 of its corpus: the instrument cannot drift
    from it without a test failing. About 40 s on a Windows seat: one git show per
    commit."""
    out = tmp_path / "lot1"
    assert bench.main(["build", "--repo", ROOT, "--freeze", LOT1,
                       "--out", str(out)]) == 0
    frozen = os.path.join(os.path.dirname(SRC), "subject_diff", "corpus.json")
    with open(frozen, encoding="utf-8") as source:
        published = json.load(source)["sha256"]
    rebuilt = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    assert rebuilt["sha256"] == published


@pytest.mark.skipif(git(ROOT, "cat-file", "-e", LOT1).returncode,
                    reason="a shallow clone: lot 1 is not in its history")
def test_lot_1_s_published_tfidf_floor_and_threshold_are_reproduced(capsys):
    """B4 applies lot 1's calibration to lot 2 as is: its two numbers are pinned here.
    About 10 s on a Windows seat: one git show per out-of-sample commit."""
    corpus = os.path.join(os.path.dirname(SRC), "subject_diff")
    args = ["floors", "--dir", corpus, "--repo", ROOT, "--freeze", LOT1]
    assert bench.main(args) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[2] for line in lines[:3]] == ["48/96", "57/96", "70/96"]
    assert lines[3] == "tfidf threshold: 0.0789"


def test_the_scope_word_or_two_content_words_of_the_subject_read_as_a_match():
    diff = "--- a/x/vigie.py\n-def retry_search(): cold start\n"
    assert bench.predict_lexical("fix(vigie): anything at all", diff) == "match"
    assert bench.predict_lexical("fix(abcd): retry the cold search", diff) == "match"
    assert bench.predict_lexical("fix(abcd): retry once with the same file", diff) == "mismatch"
    assert bench.predict_lexical("fix(abcd): retry", diff) == "mismatch"


def test_the_tfidf_threshold_separates_the_true_subjects_from_the_decoys_it_is_calibrated_on():
    pairs = [dict(true="fix(vigie): retry the cold search",
                  decoy="docs(seats): record the GPU rule",
                  diff="-wait = 1\n+wait = 60\n+# retry the search after a cold start"),
             dict(true="docs(seats): record the GPU rule",
                  decoy="fix(vigie): retry the cold search",
                  diff="+the GPU rule of the seat")]
    idf, threshold = bench.calibrate(pairs)
    assert 0.0 < threshold < bench.cosine(bench.weighted(pairs[0]["true"], idf),
                                          bench.weighted(pairs[0]["diff"], idf))
    units = [dict(id="u%d" % i, subject=p[k], diff=p["diff"])
             for i, (p, k) in enumerate([(p, "true") for p in pairs] + [(p, "decoy") for p in pairs])]
    labels = dict(u0="match", u1="match", u2="mismatch", u3="mismatch")
    assert bench.floors_of(units, labels, pairs) == (dict(always_match=2, lexical=3, tfidf=4),
                                                    threshold)
    assert bench.floors_of(units, labels, []) == (dict(always_match=2, lexical=3, tfidf=None), None)
    flat = [dict(true="fix(x): a b", decoy="fix(x): a b", diff="+a b")]
    assert bench.floors_of(units, labels, flat) == \
        (dict(always_match=2, lexical=3, tfidf=None), None)


def test_the_prompt_shows_the_subject_and_the_whole_diff_in_one_order_or_the_other():
    subject, diff = "fix(vigie): retry", "diff --git a/x b/x\n-x\n+y\n"
    prompt = bench.build_prompt(subject, diff)
    assert prompt.index("Subject: " + subject) < prompt.index("Diff:\n" + diff)
    assert prompt.rstrip().endswith(diff.rstrip()) and '"match"' in prompt
    assert '"mismatch"' in prompt and len(bench.INSTRUCTION.split()) <= 60
    reversed_prompt = bench.build_prompt(subject, diff, reverse=True)
    assert reversed_prompt.index("Diff:\n" + diff) < reversed_prompt.index("Subject: " + subject)


def test_the_gate_takes_a_closed_verdict_a_mismatch_evidence_and_an_exact_diff_line():
    diff = "@@ -1 +1 @@\n-wait = 1\n+wait = 60\n+STAMP = 20261209\n"
    empty = dict(verdict=None, evidence=False)
    assert bench.parse_verdict('{"verdict": "mismatch", "evidence_line": "+wait = 60"}', diff) == \
        dict(verdict="mismatch", evidence=True)
    assert bench.parse_verdict('{"verdict": "match"}', diff) == dict(verdict="match", evidence=False)
    assert bench.parse_verdict('{"verdict": "Mismatch", "evidence_line": "20261209"}', diff) == \
        dict(verdict="mismatch", evidence=True)
    assert bench.parse_verdict('{"verdict": "maybe"} then {"verdict": "match"}', diff) == \
        dict(verdict="match", evidence=False)
    for void in ('{"verdict": "mismatch"}',
                 '{"verdict": "mismatch", "evidence_line": "wait = 600"}',
                 '{"verdict": "mismatch", "evidence_line": "@@"}',
                 '{"verdict": "mismatch", "evidence_line": "Subject: fix(vigie): retry"}'):
        assert bench.parse_verdict(void, diff) == empty
    # a match asks for no line: the line it comes with is neither checked nor evidence
    assert bench.parse_verdict('{"verdict": "match", "evidence_line": "wait = 600"}', diff) == \
        dict(verdict="match", evidence=False)
    assert bench.parse_verdict('{"verdict": "match", "evidence_line": "+wait = 60"}', diff) == \
        dict(verdict="match", evidence=True)
    assert bench.parse_verdict("", diff) == empty


def test_one_answer_is_judged_exact_wrong_or_empty():
    units = [dict(id="c1"), dict(id="c2"), dict(id="c3")]
    labels = dict(c1="match", c2="mismatch", c3="match")
    answers = dict(c1=dict(id="c1", verdict="match"), c2=dict(id="c2", verdict="match"),
                   c3=dict(id="c3", verdict=None))
    assert bench.accuracy(units, labels, answers) == (1, Counter(exact=1, wrong=1, empty=1))


def test_harness_noise_and_inversion_read_the_label():
    units = [dict(id="c%d" % i) for i in range(4)]
    labels = dict(c0="match", c1="match", c2="mismatch", c3="mismatch")

    def answers(**verdicts):
        return {key: dict(id=key, verdict=value) for key, value in verdicts.items()}

    a = answers(c0="match", c1="mismatch", c2="mismatch", c3="match")
    b = answers(c0="match", c1="match", c2="mismatch", c3="mismatch")
    assert bench.harness_stats(units, labels, a, b, answers(c1="match")) == dict(
        agree=2, disagree=["c1", "c3"], calls=2, without_verifier=2, with_verifier=3)
    assert bench.harness_stats(units, labels, a, b) == dict(
        agree=2, disagree=["c1", "c3"], calls=2, without_verifier=2, with_verifier=None)
    a2 = answers(c0="match", c1="mismatch", c2="mismatch", c3=None)
    assert bench.changed(units, a, a2) == 1 and bench.unanswered(units, a, a2) == 0
    silent = answers(c0="match", c1="mismatch", c3="mismatch")
    assert bench.changed(units, silent, dict(silent)) == 0
    assert bench.unanswered(units, silent) == 1
    assert bench.unanswered(units, silent, a2) == 0
    assert bench.inversion(units, a, a, a) == (4, [4, 4], 1.0, "contenu")
    assert bench.inversion(units, a, a, answers(c0="match")) == (4, [1, 1], 0.25, "position")
    assert bench.inversion(units, a, a2, a) == (3, [4, 3], 3.5 / 3, "contenu")


def test_floors_are_calibrated_outside_the_sample_and_a_moved_clone_is_refused(
        repo, tmp_path, capsys):
    repo, shas = repo
    out = tmp_path / "corpus"
    assert build(repo, shas, out, "--sample", "5", "--mutated", "2") == 0
    assert bench.main(["floors", "--dir", str(out)]) == 0
    assert "floor tfidf        not calibrated" in capsys.readouterr().out
    assert bench.main(["floors", "--dir", str(out), "--repo", str(repo),
                       "--freeze", shas["moved"]]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "floor always_match   3/5 = 60.0 %"
    assert lines[2].startswith("floor tfidf") and lines[3].startswith("tfidf threshold: ")
    rows = read_jsonl(out / "oos.jsonl")
    rows[0]["diff_sha256"] = "0" * 64
    bench.title.write_jsonl(out / "oos.jsonl", rows)
    with pytest.raises(SystemExit):
        bench.main(["floors", "--dir", str(out), "--repo", str(repo), "--freeze", shas["moved"]])


def test_a_former_lot_fixes_the_tfidf_floor_and_this_lot_s_own_reading_is_descriptive(
        repo, tmp_path, capsys):
    repo, shas = repo
    first, second = tmp_path / "lot1", tmp_path / "lot2"
    assert build(repo, shas, first, "--sample", "5", "--mutated", "2") == 0
    new = {key: commit(repo, "fix(bench): add the %s" % key,
                       {TESTING + "bench/%s.py" % key: "x\n"})
           for key in ("report", "table", "chart")}
    freeze = new["chart"]
    assert bench.main(["build", "--repo", str(repo), "--freeze", freeze,
                       "--since", shas["moved"], "--out", str(second),
                       "--sample", "1", "--mutated", "1"]) == 0
    units = read_jsonl(second / "units.jsonl")
    labels = {row["id"]: row["label"] for row in read_jsonl(second / "gold.jsonl")}

    def floor_under(path):
        idf, threshold = bench.calibrate(bench.calibration_pairs(repo, freeze, path))
        assert threshold is not None
        right = sum((bench.cosine(bench.weighted(u["subject"], idf),
                                  bench.weighted(u["diff"], idf)) >= threshold)
                    == (labels[u["id"]] == "match") for u in units)
        return right, threshold

    former, local = floor_under(first / "oos.jsonl"), floor_under(second / "oos.jsonl")
    args = ["floors", "--repo", str(repo), "--freeze", freeze, "--dir", str(second)]
    assert bench.main(args) == 0
    alone = capsys.readouterr().out.splitlines()
    assert "tfidf threshold: %.4f" % local[1] in alone
    assert not any(line.startswith("floor tfidf of this lot") for line in alone)
    assert bench.main([*args, "--calibration", str(first)]) == 0
    pinned = capsys.readouterr().out.splitlines()
    assert "tfidf threshold: %.4f (a former lot's, applied as is)" % former[1] in pinned
    assert floor_line("tfidf", former[0], len(units)) in pinned
    assert ("floor tfidf of this lot's own calibration, descriptive: %d/%d, "
            "threshold %.4f" % (local[0], len(units), local[1])) in pinned


def test_the_threshold_still_says_whose_it_is_when_this_lot_s_calibrates_nothing(
        repo, tmp_path, capsys):
    repo, shas = repo
    first, whole = tmp_path / "lot1", tmp_path / "lot2"
    assert build(repo, shas, first, "--sample", "5", "--mutated", "2") == 0
    new = {key: commit(repo, "fix(bench): add the %s" % key,
                       {TESTING + "bench/%s.py" % key: "x\n"})
           for key in ("report", "table", "chart")}
    # the whole universe in the sample: no pair is left to calibrate this lot on
    assert bench.main(["build", "--repo", str(repo), "--freeze", new["chart"],
                       "--since", shas["moved"], "--out", str(whole),
                       "--sample", "3", "--mutated", "1"]) == 0
    assert read_jsonl(whole / "oos.jsonl") == []
    args = ["floors", "--dir", str(whole), "--repo", str(repo),
            "--freeze", new["chart"]]
    assert bench.main(args) == 0
    assert "floor tfidf        not calibrated" in capsys.readouterr().out
    assert bench.main([*args, "--calibration", str(first)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[2].startswith("floor tfidf") and "not calibrated" not in lines[2]
    assert lines[3].endswith("(a former lot's, applied as is)")
    assert lines[4] == ("floor tfidf of this lot's own calibration, descriptive: "
                        "not calibrated")


def test_a_lot_read_against_a_former_lot_gets_b4_s_bar_and_cost(repo, tmp_path, capsys):
    repo, shas = repo
    first, second = tmp_path / "lot1", tmp_path / "lot2"
    assert build(repo, shas, first, "--sample", "5", "--mutated", "2") == 0
    new = {key: commit(repo, "fix(bench): add the %s" % key,
                       {TESTING + "bench/%s.py" % key: "x\n"})
           for key in ("report", "table", "chart")}
    assert bench.main(["build", "--repo", str(repo), "--freeze", new["chart"],
                       "--since", shas["moved"], "--out", str(second),
                       "--sample", "3", "--mutated", "1"]) == 0
    gold = {row["id"]: row["label"] for row in read_jsonl(second / "gold.jsonl")}
    one, two, three = [u["id"] for u in read_jsonl(second / "units.jsonl")]
    other = {"match": "mismatch", "mismatch": "match"}
    exact = {i: gold[i] for i in gold}

    def score(passes, *more):
        args = ["score", "--dir", str(second), "--repo", str(repo),
                "--freeze", new["chart"]]
        for name, verdicts in passes.items():
            path = tmp_path / (name + ".jsonl")
            bench.title.write_jsonl(
                path, [dict(id=i, verdict=v) for i, v in verdicts.items()])
            args += ["--answers", "%s=%s" % (name, path)]
        assert bench.main([*args, *more]) == 0
        return capsys.readouterr().out.splitlines()

    def b4(lines):
        return [line for line in lines if line.startswith(("B4", "livrable"))]

    noisy = dict(  # a is exact twice; b is wrong on two units, and once on the first
        a=exact, a2=exact,
        b={one: gold[one], two: other[gold[two]], three: other[gold[three]]},
        b2={one: other[gold[one]], two: other[gold[two]], three: other[gold[three]]},
        v={two: gold[two]})  # nothing delivered on the third unit: it counts wrong
    alone = score(noisy)
    assert "B3 harness without verifier >= best floor: True" in alone
    assert not b4(alone)
    # against the larger of the two readers' noise (b's, 1); lot 1's rule reads a's
    pinned = score(noisy, "--calibration", str(first))
    assert ("B3 harness without verifier >= best floor: "
            "INCONCLUSIF (1 units from the bar, noise 1)") in pinned
    assert "death (b) noise over max: True" in pinned
    assert b4(pinned) == ["B4 harness >= best floor + 5 points (0 on 3): "
                          "INCONCLUSIF (0 units from the bar, noise 1)",
                          "B4 cost: 2 Swift calls on 3, 1 at most: False",
                          "livrable: False"]
    wrong = {one: gold[one], two: gold[two], three: other[gold[three]]}
    clean = score(dict(a=exact, a2=exact, b=wrong, b2=wrong, v={three: gold[three]}),
                  "--calibration", str(first))
    assert b4(clean) == ["B4 harness >= best floor + 5 points (0 on 3): True",
                         "B4 cost: 1 Swift calls on 3, 1 at most: True",
                         "livrable: True"]
    assert "B4 not read: no verifier pass (--answers v=FILE)" in b4(
        score(dict(a=exact, b=wrong), "--calibration", str(first)))
    assert bench.b4_bar(35, 40) == (37, 20)  # 2 units on 40, 20 calls at most
    assert bench.b4_bar(70, 96) == (75, 48)


def test_read_asks_mellum_once_per_unit_in_the_order_given_and_writes_gated_answers(
        repo, tmp_path, monkeypatch):
    repo, shas = repo
    corpus, out = tmp_path / "corpus", tmp_path / "a.jsonl"
    assert build(repo, shas, corpus, "--sample", "10", "--mutated", "3") == 0
    prompts = []

    def fake_call(base_url, key, model, prompt, temperature, timeout, thinking=False,
                  max_tokens=600):
        prompts.append(prompt)
        return '{"verdict": "match"}', "stop", {}

    monkeypatch.setattr(bench.title.reader, "call", fake_call)
    monkeypatch.setattr(bench.title.reader, "read_key", lambda path=None, name="VLLM_API_KEY": "k")
    units = read_jsonl(corpus / "units.jsonl")
    assert bench.main(["read", "--units", str(corpus / "units.jsonl"), "--out", str(out),
                       "--reverse", "--limit", "2"]) == 0
    assert prompts == [bench.build_prompt(u["subject"], u["diff"], reverse=True) for u in units[:2]]
    assert read_jsonl(out) == [dict(id=u["id"], verdict="match", evidence=False)
                                     for u in units[:2]]
    with pytest.raises(SystemExit):
        bench.main(["read", "--units", str(corpus / "units.jsonl"), "--out", str(out)])


def test_read_stops_at_the_first_closed_gate_reading(repo, tmp_path, monkeypatch, capsys):
    repo, shas = repo
    corpus, out = tmp_path / "corpus", tmp_path / "a.jsonl"
    assert build(repo, shas, corpus, "--sample", "10", "--mutated", "3") == 0

    def boom(*args, **kwargs):
        raise AssertionError("the engine was asked behind a closed gate")

    monkeypatch.setattr(bench.title.reader, "call", boom)
    monkeypatch.setattr(bench.title.reader, "read_key", lambda path=None, name="VLLM_API_KEY": "k")
    monkeypatch.setattr(bench.title.reader, "gate", lambda *a, **k: {"verdict": "unknown"})
    assert bench.main(["read", "--units", str(corpus / "units.jsonl"), "--out", str(out),
                       "--gate"]) == 2
    assert read_jsonl(out) == [] and "STOP: gate unknown" in capsys.readouterr().out


def test_read_stops_where_it_stands_when_the_engine_stops_answering_the_probe(
        repo, tmp_path, monkeypatch, capsys):
    repo, shas = repo
    corpus, out = tmp_path / "corpus", tmp_path / "a.jsonl"
    assert build(repo, shas, corpus, "--sample", "10", "--mutated", "3") == 0
    prompts = []

    def fake_call(base_url, key, model, prompt, temperature, timeout, thinking=False,
                  max_tokens=600):
        prompts.append(prompt)
        return '{"verdict": "match"}', "stop", {}

    monkeypatch.setattr(bench.title.reader, "call", fake_call)
    monkeypatch.setattr(bench.title.reader, "read_key", lambda path=None, name="VLLM_API_KEY": "k")
    monkeypatch.setattr(bench.title.reader, "gate", lambda *a, **k: {"verdict": "green"})
    monkeypatch.setattr(bench.title.reader, "probe", lambda *a, **k: len(prompts) < 2)
    assert bench.main(["read", "--units", str(corpus / "units.jsonl"), "--out", str(out),
                       "--limit", "3", "--gate"]) == 2
    assert len(prompts) == 2 and len(read_jsonl(out)) == 2
    assert "STOP: probe" in capsys.readouterr().out


def test_read_asks_voltron_in_batches_under_the_stage_cap_and_gates_its_line(
        repo, tmp_path, monkeypatch):
    repo, shas = repo
    corpus, out = tmp_path / "corpus", tmp_path / "b.jsonl"
    assert build(repo, shas, corpus, "--sample", "10", "--mutated", "3") == 0
    bodies, units = [], read_jsonl(corpus / "units.jsonl")

    def fake_post(body, key, timeout):
        bodies.append(body)
        results = []
        for index, text in enumerate(body["items"]):
            unit = next(u for u in units
                        if bench.build_prompt(u["subject"], u["diff"]) == text)
            # key lines that stand in no diff: the gate voids the mismatch, not the match
            line = "this line is nowhere in the diff" if index in (2, 3) else \
                next(row for row in unit["diff"].splitlines() if len(row) >= 8)
            classe = "match" if index % 2 else "mismatch"
            results.append({"answer": bench.json.dumps(dict(classe=classe, ligne_cle=line)),
                            "stage": "a"})
        return 200, {"results": results, "dt_s": 0.1}

    monkeypatch.setattr(bench.title.router, "post", fake_post)
    monkeypatch.setattr(bench.title.router, "key_of", lambda path=None: "k")
    args = ["read", "--units", str(corpus / "units.jsonl"), "--producer", "voltron"]
    assert bench.main([*args, "--out", str(out), "--max-stage", "a"]) == 1
    assert len(bodies) == 1 and bodies[0]["classes"] == ["match", "mismatch"]
    assert bodies[0]["max_stage"] == "a"
    assert bodies[0]["items"] == [bench.build_prompt(u["subject"], u["diff"]) for u in units]
    rows = read_jsonl(out)
    assert [(row["verdict"], row["evidence"]) for row in rows] == [
        ("mismatch", True), ("match", True), (None, False), ("match", False),
        ("mismatch", True), ("match", True), ("mismatch", True)]
    assert all(row["stage"] == "a" for row in rows)
    assert bench.main([*args, "--out", str(tmp_path / "b2.jsonl")]) == 1
    assert "max_stage" not in bodies[1]


def test_a_facade_class_is_read_from_the_json_not_from_a_class_name_in_its_key_line():
    diff = "+if not re.match(pattern, line):\n"
    keyed = '{"classe": "mismatch", "ligne_cle": "if not re.match(pattern, line):"}'
    empty = dict(verdict=None, evidence=False)
    assert bench.facade_answer({"answer": keyed}, diff) == \
        dict(verdict="mismatch", evidence=True)
    assert bench.title.router.answer_class({"answer": keyed}, ["match", "mismatch"]) == \
        "mismatch"
    assert bench.facade_answer({"answer": '{"classe": "match"}'}, diff) == \
        dict(verdict="match", evidence=False)
    assert bench.facade_answer({"answer": '{"classe": "mismatch"}'}, diff) == empty
    assert bench.facade_answer({"answer": "mismatch"}, diff) == empty
    subject_line = '{"classe": "%s", "ligne_cle": "Subject: fix(x): unquoted key"}'
    assert bench.facade_answer({"answer": subject_line % "match"}, diff) == \
        dict(verdict="match", evidence=False)
    assert bench.facade_answer({"answer": subject_line % "mismatch"}, diff) == empty


def test_a_facade_reply_with_fewer_results_than_items_is_refused(
        tmp_path, monkeypatch, capsys):
    path, out = tmp_path / "units.jsonl", tmp_path / "b.jsonl"
    bench.title.write_jsonl(path, [
        dict(id="c-1", subject="docs(seat): a", diff="+a long line\n"),
        dict(id="c-2", subject="fix(x): b", diff="+another line\n")])
    first = {"answer": '{"classe": "match", "ligne_cle": "+a long line"}', "stage": "a"}
    short = {"dt_s": 1.0, "n": 2, "failed": [], "results": [first]}
    monkeypatch.setattr(bench.title.router, "post", lambda *args: (200, short))
    monkeypatch.setattr(bench.title.router, "key_of", lambda path=None: "unused")
    assert bench.main(["read", "--units", str(path), "--out", str(out), "--producer",
                       "voltron"]) == 2
    assert "UNEXPECTED" in capsys.readouterr().out


def test_score_prints_the_floors_the_readers_the_readings_and_the_bars(repo, tmp_path, capsys):
    repo, shas = repo
    out = tmp_path / "corpus"
    assert build(repo, shas, out, "--sample", "5", "--mutated", "2") == 0
    units = read_jsonl(out / "units.jsonl")
    gold = {row["id"]: row["label"] for row in read_jsonl(out / "gold.jsonl")}
    args = []
    for name in ("a", "a2", "ar", "b"):
        path = tmp_path / (name + ".jsonl")
        bench.title.write_jsonl(path, [dict(id=u["id"], verdict=gold[u["id"]]) for u in units])
        args += ["--answers", "%s=%s" % (name, path)]
    verifier = tmp_path / "v.jsonl"
    bench.title.write_jsonl(verifier, [dict(id=units[0]["id"], verdict=gold[units[0]["id"]])])
    assert bench.main(["score", "--dir", str(out), "--answers", "v=%s" % verifier, *args]) == 0
    report = capsys.readouterr().out
    assert "floor always_match   3/5 = 60.0 %" in report
    assert "harness a+b: agree 5, disagree 0 (verifier calls)" in report
    noise = "noise a vs a2: 0/5 changed (max 0) -> stable, 0 unanswered in both"
    assert noise in report and "B/A=1.000 contenu" in report
    assert "B1 member >= floor+10 points and gap > noise: True" in report
    assert "B3 harness without verifier >= best floor: True" in report
