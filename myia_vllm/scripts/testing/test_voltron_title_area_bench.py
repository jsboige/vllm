#!/usr/bin/env python3
"""Tests du banc « titre → aire » (title_area_bench.py) : règles d'aire ordonnées, grammaire des
titres, tirage au hash semé, constructeur sur un dépôt git jetable, planchers sans modèle,
harnais, bruit, inversion et lot d'après-gel du n° 7-bis. SANS modèle et SANS réseau.

Exécution : python -m pytest myia_vllm/scripts/testing/test_title_area_bench.py -v
"""
import importlib.util
import json
import os
import subprocess

import pytest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "title_area_bench.py")
spec = importlib.util.spec_from_file_location("title_area_bench", SRC)
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)

PATHS = {
    "CLAUDE.md": "harness-docs", "AGENTS.md": "harness-docs",
    "myia_vllm/docs/seats/po2026-embeddings.md": "harness-docs",
    "myia_vllm/README.md": "harness-docs", "myia_vllm/.claude/skills/s/SKILL.md": "harness-docs",
    "myia_vllm/_iteration_log/v0320_fstier/NOTES.md": "notes-records",
    "myia_vllm/archives/2026/x.md": "notes-records",
    "myia_vllm/configs/docker/profiles/medium-swift15-27b-fstier.yml": "deployment",
    "myia_vllm/.env.example": "deployment", "docker/Dockerfile": "deployment",
    "myia_vllm/scripts/testing/vigie_po2026_probe.py": "bench-harness",
    "myia_vllm/scripts/tests/test_x.py": "bench-harness", "myia_vllm/run_all_tests.ps1": "bench-harness",
    "myia_vllm/scripts/adoption/bench_capacity.py": "adoption",
    "myia_vllm/scripts/quantization/make_w4a16.py": "ops-scripts",
    "myia_vllm/mcp/server.py": "ops-scripts",
    ".github/workflows/pre-commit.yml": "ci-repo", ".gitignore": "ci-repo", "LICENSE": "ci-repo",
    "vllm/v1/engine/core.py": "upstream-other", "docs/usage/security.md": "upstream-other",
    "requirements/common.txt": "upstream-other", "myia_vllm/models/notes.txt": "upstream-other",
}


@pytest.mark.parametrize("path,area", sorted(PATHS.items()))
def test_each_path_falls_under_its_pre_registered_area(path, area):
    assert bench.area_of(path) == area


def test_the_first_matching_rule_wins_and_the_last_area_catches_the_rest():
    assert [area for area, _, _ in bench.RULES] == list(bench.AREAS[:-1])
    assert bench.area_of("myia_vllm/scripts/anything.py") == "ops-scripts"
    assert bench.area_of("anything/else.txt") == "upstream-other"


def test_a_conventional_title_splits_into_type_scope_and_subject():
    assert bench.parse_title("fix(nb_coder): start drivers detached") == \
        ("fix", "nb_coder", "start drivers detached")
    assert bench.parse_title("docs: correct the remedy") == ("docs", None, "correct the remedy")
    assert bench.parse_title("feat(po2026)!: breaking") == ("feat", "po2026", "breaking")
    assert bench.parse_title("Merge pull request #74 from x") == \
        (None, None, "Merge pull request #74 from x")


def test_the_sample_rank_is_seeded_and_spreads_the_numbers():
    assert bench.sample_key("s", 768) == bench.sample_key("s", 768)
    assert bench.sample_key("s", 768) != bench.sample_key("s", 769)
    assert len({bench.sample_key("s", n)[0] for n in range(1, 60)}) == 59


def test_the_prompt_shows_the_closed_list_in_order_or_reversed():
    prompt = bench.build_prompt("docs(x): y")
    positions = [prompt.index("- %s:" % a) for a in bench.AREAS]
    assert positions == sorted(positions)
    assert prompt.count("\n- ") == 8 and '"area"' in prompt
    reversed_prompt = bench.build_prompt("docs(x): y", reverse=True)
    reversed_positions = [reversed_prompt.index("- %s:" % a) for a in bench.AREAS]
    assert reversed_positions == sorted(reversed_positions, reverse=True)


def test_the_answer_is_the_first_json_object_that_carries_an_area():
    assert bench.parse_area('{"area": "Bench-Harness"}', "pr-1") == \
        {"id": "pr-1", "area": "bench-harness"}
    assert bench.parse_area('sure {"area": "ops-scripts"} done', "pr-1")["area"] == "ops-scripts"
    assert bench.parse_area('{"id": "pr-1"}', "pr-1")["area"] is None
    assert bench.parse_area("", "pr-1")["area"] is None
    assert bench.parse_area('{"area": "nowhere"}', "pr-1")["area"] == "nowhere"


OOS = [dict(id="pr-%d" % n, number=n, title=title, area=area, files=[]) for n, title, area in (
    (1, "docs(nb_coder): a", "ops-scripts"), (2, "fix(nb_coder): b", "ops-scripts"),
    (3, "docs(fstier): c", "notes-records"), (4, "fix(fstier): d", "deployment"),
    (5, "chore(misc): e", "ci-repo"))]


def test_the_learned_tables_take_each_scope_then_type_then_the_whole_set():
    scope_table, type_table, fallback = bench.learn_tables(OOS)
    assert scope_table == {"nb_coder": "ops-scripts", "fstier": "notes-records", "misc": "ci-repo"}
    assert type_table == {"docs": "notes-records", "fix": "deployment", "chore": "ci-repo"}
    assert fallback == "ops-scripts"
    tables = (scope_table, type_table, fallback)
    assert bench.predict_learned("docs(nb_coder): unseen", tables) == "ops-scripts"
    assert bench.predict_learned("fix(unknown-scope): x", tables) == "deployment"
    assert bench.predict_learned("no convention here", tables) == "ops-scripts"


def test_classify_names_the_table_that_answered_and_falls_back_last():
    tables = bench.learn_tables(OOS)
    assert bench.classify_title("docs(nb_coder): unseen", tables) == ("ops-scripts", "scope")
    assert bench.classify_title("fix(unknown-scope): x", tables) == ("deployment", "type")
    assert bench.classify_title("no convention here", tables) == ("ops-scripts", "fallback")


def test_classify_serves_the_committed_corpus_with_one_json_per_title(capsys):
    corpus = os.path.join(os.path.dirname(SRC), "title_area")
    units = os.path.join(corpus, "units.jsonl")
    assert bench.main(["classify", "--dir", corpus, "--title", "docs(seat): a",
                       "--units", units]) == 0
    rows = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(rows) == 1 + len(bench.read_jsonl(units))
    first = rows[0]
    assert first["title"] == "docs(seat): a"
    assert first["area"] in bench.AREAS
    assert first["by"] in ("scope", "type", "fallback")
    assert all(row["id"].startswith("pr-") for row in rows[1:])


def test_classify_without_a_title_refuses():
    with pytest.raises(SystemExit):
        bench.main(["classify"])


def test_the_hand_written_lexical_floor_reads_the_scope_then_a_keyword_then_falls_back():
    assert bench.predict_lexical("docs(notes): x", "fallback") == "notes-records"
    assert bench.predict_lexical("fix(unknown): the docker profile", "fallback") == "deployment"
    assert bench.predict_lexical("fix(unknown): nothing here", "fallback") == "fallback"


def test_one_answer_is_judged_exact_wrong_or_empty():
    assert bench.judge("deployment", {"area": "deployment"}) == "exact"
    assert bench.judge("deployment", {"area": "notes-records"}) == "wrong"
    assert bench.judge("deployment", {"area": "nowhere"}) == "wrong"
    assert bench.judge("deployment", {"area": None}) == "empty"
    assert bench.judge("deployment", None) == "empty"


def test_an_agreement_is_delivered_and_a_disagreement_goes_to_the_verifier():
    units = [dict(id="pr-%d" % n) for n in (1, 2, 3, 4)]
    gold = {"pr-1": "deployment", "pr-2": "notes-records", "pr-3": "ci-repo", "pr-4": "adoption"}
    a = {"pr-1": {"area": "deployment"}, "pr-2": {"area": "notes-records"},
         "pr-3": {"area": "deployment"}, "pr-4": {"area": "adoption"}}
    b = {"pr-1": {"area": "deployment"}, "pr-2": {"area": "notes-records"},
         "pr-3": {"area": "ci-repo"}, "pr-4": {"area": None}}
    stats = bench.harness_stats(units, gold, a, b)
    assert (stats["agree"], stats["disagree"], stats["calls"]) == (2, ["pr-3", "pr-4"], 2)
    assert stats["without_verifier"] == 2 + 0 + 1
    stats = bench.harness_stats(units, gold, a, b, {"pr-3": {"area": "ci-repo"}})
    assert (stats["with_verifier"], stats["verifier_missing"]) == (3, 1)


def test_noise_counts_the_units_two_passes_answer_differently():
    units = [dict(id="pr-1"), dict(id="pr-2"), dict(id="pr-3")]
    first = {"pr-1": {"area": "deployment"}, "pr-2": {"area": "ci-repo"},
             "pr-3": {"area": "adoption"}}
    second = {"pr-1": {"area": "deployment"}, "pr-2": {"area": "notes-records"}}
    assert bench.changed(units, first, second) == 2


def test_a_unit_neither_pass_answers_is_counted_apart_from_the_noise():
    units = [dict(id="pr-%d" % n) for n in (1, 2, 3)]
    first = {"pr-1": {"area": "deployment"}, "pr-2": {"area": None}, "pr-3": {"area": "adoption"}}
    second = dict(first)
    assert (bench.changed(units, first, second), bench.unanswered(units, first, second)) == (0, 1)
    second["pr-1"] = {"area": None}
    assert (bench.changed(units, first, second), bench.unanswered(units, first, second)) == (1, 1)


def test_inversion_compares_the_same_order_agreement_with_the_cross_order_one():
    units = [dict(id="pr-%d" % n) for n in range(1, 5)]
    a = {"pr-1": {"area": "deployment"}, "pr-2": {"area": "deployment"},
         "pr-3": {"area": "ci-repo"}, "pr-4": {"area": "ci-repo"}}
    other = {i: {"area": "adoption"} for i in a}
    assert bench.inversion(units, a, dict(a), dict(a)) == (4, [4, 4], 1.0, "contenu")
    assert bench.inversion(units, a, dict(a), other) == (4, [0, 0], 0.0, "position")
    partly = dict(a)
    partly["pr-1"] = {"area": "adoption"}
    assert bench.inversion(units, a, dict(a), partly) == (4, [3, 3], 0.75, "inconclusif")
    same, crossed, ratio, band = bench.inversion(units, a, other, {
        i: {"area": "ops-scripts"} for i in a})
    assert (same, crossed, band) == (0, [0, 0], "undefined")


def test_the_facade_answer_is_read_against_the_classes_it_was_asked_for():
    assert bench.router.answer_class({"answer": "harness-docs"}, bench.AREAS) == "harness-docs"
    assert bench.router.answer_class({"classe": "BENCH-HARNESS"}, bench.AREAS) == "bench-harness"
    assert bench.router.answer_class({"answer": '{"label": "ops-scripts"}'}, bench.AREAS) == \
        "ops-scripts"
    assert bench.router.answer_class({"answer": "code"}, bench.AREAS) is None
    assert bench.router.answer_class({"answer": "code"}) == "code"
    keyed = '{"classe": "%s", "ligne_cle": "%s"}'
    assert bench.router.answer_class({"answer": keyed % ("adoption", "deployment window")},
                                     bench.AREAS) == "adoption"


def git(repo, *args, date=None):
    """One git call; `date` stamps the commit it creates (committer and author)."""
    env = dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date) if date else None
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True,
                          env=env)


CORPUS_FREEZE = "2026-12-09T04:20:00Z"      # the two first merges, 7 days and 17 h before
LOT_FREEZE = "2026-12-16T21:29:00Z"         # the two last ones


@pytest.fixture
def repo(tmp_path):
    """One merge per branch: one eligible, one multi-area, one after the freeze, one adoption."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.email", "bench@test"), ("user.name", "bench"),
                       ("commit.gpgsign", "false"), ("core.hooksPath", str(tmp_path))):
        git(repo, "config", key, value)
    (repo / "CLAUDE.md").write_text("x", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "root")
    shas = []
    for index, (branch, files) in enumerate((
            ("b1", {"myia_vllm/scripts/testing/foo.py": "x"}),
            ("b2", {"myia_vllm/_iteration_log/NOTES.md": "x", "docker/Dockerfile": "y"}),
            ("b3", {"myia_vllm/_iteration_log/TWO.md": "x"}),
            ("b4", {"myia_vllm/scripts/adoption/driver.py": "x"}))):
        date = CORPUS_FREEZE if index < 2 else LOT_FREEZE
        git(repo, "checkout", "-qb", branch)
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", branch, date=date)
        git(repo, "checkout", "-q", "main")
        git(repo, "merge", "--no-ff", "-qm", "merge " + branch, branch, date=date)
        shas.append(git(repo, "rev-parse", "HEAD").stdout.strip())
    pulls = tmp_path / "pulls.json"
    pulls.write_text(json.dumps([
        dict(number=1, title="feat(bench): add foo", merged_at="2026-12-01T00:00:00Z",
             merge_commit_sha=shas[0]),
        dict(number=2, title="docs(notes): mixed", merged_at="2026-12-01T00:00:00Z",
             merge_commit_sha=shas[1]),
        dict(number=3, title="docs(notes): two", merged_at="2026-12-02T00:00:00Z",
             merge_commit_sha=shas[2]),
        dict(number=4, title="feat(adoption): driver", merged_at="2026-12-02T00:00:00Z",
             merge_commit_sha=shas[3]),
        dict(number=5, title="fix(x): squash", merged_at="2026-12-02T00:00:00Z",
             merge_commit_sha=git(repo, "rev-parse", "b1").stdout.strip()),
        dict(number=6, title="fix(y): old", merged_at="2026-12-02T00:00:00Z",
             merge_commit_sha="0" * 40),
        dict(number=7, title="fix(z): closed unmerged", merged_at=None, merge_commit_sha=None)]),
        encoding="utf-8")
    return repo, pulls, shas


def test_the_constructor_keeps_the_single_area_prs_of_the_frozen_history(repo, tmp_path):
    repo, pulls, shas = repo
    out = tmp_path / "corpus"
    assert bench.main(["build", "--pulls", str(pulls), "--repo", str(repo),
                       "--freeze", shas[1], "--out", str(out)]) == 0
    corpus = json.loads((out / "corpus.json").read_text(encoding="utf-8"))
    assert (corpus["merged_prs"], corpus["eligible"], corpus["sample"],
            corpus["out_of_sample"]) == (6, 1, 1, 0)
    assert corpus["excluded"] == {"absent_from_clone": 1, "multi_area": 1,
                                  "not_a_merge": 1, "off_freeze": 2}
    assert corpus["noise_max"] == 0
    assert bench.read_jsonl(out / "gold.jsonl") == [dict(id="pr-1", number=1,
                                                         area="bench-harness",
                                                         files=["myia_vllm/scripts/testing/foo.py"])]
    assert bench.read_jsonl(out / "units.jsonl") == [dict(id="pr-1", title="feat(bench): add foo")]
    assert all(len(corpus["sha256"][name]) == 64 for name in corpus["sha256"])


def test_the_sample_is_ranked_by_a_seeded_hash_and_the_rest_is_left_out(repo, tmp_path):
    repo, pulls, _ = repo
    out = tmp_path / "corpus"
    assert bench.main(["build", "--pulls", str(pulls), "--repo", str(repo), "--freeze", "HEAD",
                       "--sample", "2", "--out", str(out)]) == 0
    ranked = sorted((1, 3, 4), key=lambda n: bench.sample_key(bench.DEFAULT_SEED, n))
    assert [r["number"] for r in bench.read_jsonl(out / "gold.jsonl")] == sorted(ranked[:2])
    assert [r["number"] for r in bench.read_jsonl(out / "oos.jsonl")] == ranked[2:]


def test_score_prints_the_floors_the_readers_and_the_readings(repo, tmp_path, capsys):
    repo, pulls, _ = repo
    out = tmp_path / "corpus"
    bench.main(["build", "--pulls", str(pulls), "--repo", str(repo), "--freeze", "HEAD",
                "--sample", "2", "--out", str(out)])
    units = bench.read_jsonl(out / "units.jsonl")
    gold = {row["id"]: row["area"] for row in bench.read_jsonl(out / "gold.jsonl")}
    first = units[0]["id"]
    args = []
    for name, same in (("a", True), ("a2", True), ("ar", True), ("b", False), ("b2", False)):
        path = tmp_path / (name + ".jsonl")
        bench.write_jsonl(path, [dict(id=u["id"], area=gold[first] if same else gold[u["id"]],
                                      stage="a" if not same else None)
                                 for u in units])
        args += ["--answers", "%s=%s" % (name, path)]
    verifier = tmp_path / "v.jsonl"
    bench.write_jsonl(verifier, [dict(id=first, area=gold[first])])
    args += ["--answers", "v=%s" % verifier]
    bench.main(["score", "--dir", str(out)] + args)
    printed = capsys.readouterr().out
    assert "noise a vs a2: 0/2 changed (max 0) -> stable, 0 unanswered in both" in printed
    assert "harness a+b: agree 1, disagree 1 (verifier calls)" in printed
    assert "harness without verifier: 1/2" in printed
    assert "harness with verifier: 1/2" in printed
    assert "inversion: A(agree, same order)=2 B(agree, crossed)=2.0 over 2 pairs -> B/A=1.000 contenu" in printed
    assert "reader a" in printed and "floor learned" in printed
    assert "stages of b" in printed and "'a': 2" in printed


def test_a_facade_answer_keeps_the_stage_that_answered(tmp_path, monkeypatch, capsys):
    path = tmp_path / "units.jsonl"
    bench.write_jsonl(path, [dict(id="pr-1", title="docs(seat): a"),
                             dict(id="pr-2", title="fix(x): b")])
    posts = []

    def post(body, key, timeout):
        posts.append(body)
        return 200, {"dt_s": 1.0, "n": len(body["items"]), "failed": [],
                     "results": [dict(item=i, ok=True, stage="a" if i == 0 else "b",
                                      answer='{"classe": "harness-docs", "ligne_cle": "docs(seat): a"}')
                                 for i in range(len(body["items"]))]}
    monkeypatch.setattr(bench.router, "post", post)
    monkeypatch.setattr(bench.router, "key_of", lambda path: "unused")
    out = tmp_path / "b.jsonl"
    bench.main(["read", "--producer", "voltron", "--units", str(path), "--out", str(out),
                "--env-file", "unused.env"])
    rows = bench.read_jsonl(out)
    assert posts and posts[0]["classes"] == list(bench.AREAS)
    assert [row["stage"] for row in rows] == ["a", "b"]
    assert [row["area"] for row in rows] == ["harness-docs", "harness-docs"]
    assert "answered=2 no_answer=0" in capsys.readouterr().out


def test_a_facade_reply_with_fewer_results_than_items_is_refused(tmp_path, monkeypatch, capsys):
    path = tmp_path / "units.jsonl"
    bench.write_jsonl(path, [dict(id="pr-1", title="docs(seat): a"),
                             dict(id="pr-2", title="fix(x): b")])
    short = {"dt_s": 1.0, "n": 2, "failed": [],
             "results": [dict(item=0, ok=True, stage="a", answer="harness-docs")]}
    monkeypatch.setattr(bench.router, "post", lambda body, key, timeout: (200, short))
    monkeypatch.setattr(bench.router, "key_of", lambda path: "unused")
    out = tmp_path / "b.jsonl"
    assert bench.main(["read", "--producer", "voltron", "--units", str(path), "--out", str(out),
                       "--env-file", "unused.env"]) == 2
    assert "UNEXPECTED" in capsys.readouterr().out


def test_the_read_subcommand_refuses_a_non_empty_file_and_can_read_a_subset(repo, tmp_path):
    repo, pulls, _ = repo
    out = tmp_path / "corpus"
    bench.main(["build", "--pulls", str(pulls), "--repo", str(repo), "--freeze", "HEAD",
                "--sample", "2", "--out", str(out)])
    units = bench.read_jsonl(out / "units.jsonl")
    assert [row["id"] for row in bench.selected(units, None)] == [u["id"] for u in units]
    ids = tmp_path / "ids.txt"
    ids.write_text(units[0]["id"] + "\n", encoding="utf-8")
    assert [row["id"] for row in bench.selected(units, ids)] == [units[0]["id"]]
    answers = tmp_path / "answers.jsonl"
    answers.write_text('{"id": "x", "area": "y"}\n', encoding="utf-8")
    with pytest.raises(SystemExit):
        bench.fresh_out(answers)
    bench.fresh_out(tmp_path / "fresh.jsonl")


@pytest.fixture
def corpus(tmp_path):
    """A committed corpus: its oos.jsonl carries the frozen tables, learned on OOS."""
    path = tmp_path / "corpus-src"
    path.mkdir()
    bench.write_jsonl(path / "oos.jsonl", OOS)
    return path


def test_the_after_freeze_lot_reads_the_frozen_tables_on_the_prs_merged_after_the_freeze(
        repo, corpus, tmp_path, capsys):
    repo, pulls, shas = repo
    out = tmp_path / "bis"
    # pr-3 and pr-4 are the two eligible PRs merged after the corpus freeze; the frozen tables
    # file pr-3 through the type table and pr-4 through the fallback: one of two, bar missed
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[1],
                       "--freeze", shas[3], "--size", "2", "--dir", str(corpus),
                       "--out", str(out)]) == 1
    summary = json.loads((out / "bis.json").read_text(encoding="utf-8"))
    assert (summary["eligible_after_freeze"], summary["lot"], summary["later"]) == (2, 2, 0)
    # a PR merged before the corpus freeze is left out before its shape is looked at (pr-5)
    assert summary["excluded"] == {"before_freeze": 3, "absent_from_clone": 1}
    assert (summary["merged_after_freeze"], summary["days_after_freeze"]) == (3, 7.71)
    assert summary["learned"] == dict(exact=1, pct=50.0, answered={"type": 1, "fallback": 1},
                                      exact_by={"type": 1})
    # the hand-written lexical rule files both (the adoption scope, the notes scope); the lot's
    # majority is a tie, read as the earlier area of the closed list
    assert (summary["lexical"]["exact"], summary["majority"]) == (2, dict(area="notes-records",
                                                                         exact=1, pct=50.0))
    assert summary["verdict"] == "bar-missed"
    assert [row["id"] for row in bench.read_jsonl(out / "gold.jsonl")] == ["pr-3", "pr-4"]
    assert [row["title"] for row in bench.read_jsonl(out / "units.jsonl")] == \
        ["docs(notes): two", "feat(adoption): driver"]
    assert [(row["area"], row["by"]) for row in bench.read_jsonl(out / "answers.jsonl")] == \
        [("notes-records", "type"), ("ops-scripts", "fallback")]
    assert all(len(summary["sha256"][name]) == 64 for name in summary["sha256"])
    assert len(summary["tables_sha256"]) == 64
    printed = capsys.readouterr().out
    assert ("after-freeze lot: 2 of 2 eligible PRs merged after %s (0 later" % shas[1][:10]) \
        in printed
    assert "1/2 = 50.0 %  answered {'type': 1, 'fallback': 1}" in printed
    assert "bar >= 80 %: MISSED" in printed


def test_the_lot_takes_the_prs_in_merge_order_and_stops_at_its_size(repo, corpus, tmp_path):
    repo, pulls, shas = repo
    out = tmp_path / "bis"
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[1],
                       "--freeze", "HEAD", "--size", "1", "--dir", str(corpus),
                       "--out", str(out)]) == 0
    summary = json.loads((out / "bis.json").read_text(encoding="utf-8"))
    assert (summary["lot"], summary["later"], summary["learned"]["pct"]) == (1, 1, 100.0)
    assert summary["verdict"] == "bar-met"


def test_a_lot_shorter_than_its_size_decides_nothing(repo, corpus, tmp_path, capsys):
    repo, pulls, shas = repo
    out = tmp_path / "bis"
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[1],
                       "--freeze", shas[3], "--size", "3", "--dir", str(corpus),
                       "--out", str(out)]) == 3
    summary = json.loads((out / "bis.json").read_text(encoding="utf-8"))
    assert (summary["lot"], summary["verdict"]) == (2, "undecidable")
    assert "UNDECIDABLE, fewer than 3 eligible PRs" in capsys.readouterr().out


def test_a_pr_merged_after_the_lot_freeze_is_left_out(repo, corpus, tmp_path):
    repo, pulls, shas = repo
    out = tmp_path / "bis"
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[0],
                       "--freeze", shas[2], "--size", "2", "--dir", str(corpus),
                       "--out", str(out)]) == 3
    summary = json.loads((out / "bis.json").read_text(encoding="utf-8"))
    assert (summary["eligible_after_freeze"], summary["lot"]) == (1, 1)
    assert summary["excluded"] == {"before_freeze": 2, "multi_area": 1, "off_freeze": 1,
                                   "absent_from_clone": 1}
    assert [row["id"] for row in bench.read_jsonl(out / "gold.jsonl")] == ["pr-3"]


def test_the_lot_waits_for_seven_days_after_the_corpus_freeze(repo, corpus, tmp_path, capsys):
    repo, pulls, shas = repo
    out = tmp_path / "bis"
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[2],
                       "--freeze", shas[3], "--size", "1", "--dir", str(corpus),
                       "--out", str(out)]) == 3
    assert "UNDECIDABLE: the lot's freeze comes 0.0 days after the corpus freeze" in \
        capsys.readouterr().out
    assert not (out / "bis.json").exists()


def test_an_unknown_freeze_commit_decides_nothing(repo, corpus, tmp_path, capsys):
    repo, pulls, shas = repo
    assert bench.main(["bis", "--pulls", str(pulls), "--repo", str(repo), "--since", shas[1],
                       "--freeze", "0" * 40, "--out", str(tmp_path / "bis")]) == 3
    assert "is not a commit of the clone" in capsys.readouterr().out


def test_the_committed_after_freeze_lot_reproduces_its_published_reading():
    """n° 7-bis (vllm#663): the committed tables read the committed lot to 32/40 -- the reading
    anyone recounts from the committed bytes, without REST, model or network."""
    root = os.path.join(os.path.dirname(SRC), "title_area")
    lot = os.path.join(root, "bis")
    tables = bench.learn_tables(bench.read_jsonl(os.path.join(root, "oos.jsonl")))
    gold = bench.read_jsonl(os.path.join(lot, "gold.jsonl"))
    recomputed = []
    for row in bench.read_jsonl(os.path.join(lot, "units.jsonl")):
        area, by = bench.classify_title(row["title"], tables)
        recomputed.append(dict(id=row["id"], area=area, by=by))
    assert recomputed == bench.read_jsonl(os.path.join(lot, "answers.jsonl"))
    assert len(recomputed) == len(gold) == bench.BIS_SIZE
    assert all(row["id"] == "pr-%d" % row["number"] for row in gold)
    areas = {row["id"]: row["area"] for row in gold}
    assert sum(answer["area"] == areas[answer["id"]] for answer in recomputed) == 32
    assert sum(answer["area"] == areas[answer["id"]] for answer in recomputed) >= \
        bench.BIS_BAR * bench.BIS_SIZE
