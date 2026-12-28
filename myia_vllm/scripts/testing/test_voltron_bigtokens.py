# -*- coding: utf-8 -*-
"""Tests of bench_bigtokens.py: 'the mini reads instead of the big model'.

No network, no engine, no service, no Docker: the lots, the prompts, the gates
and the report are tested on a synthetic boot log; the one real dependency
kept is the drift guard (the bench's extract prompt must stay the service's).

Three rules of the report are pinned here because a 2026-12-28 run showed what
happens without them:
  - a cut big-model answer is invalid (l1) or brings no value (l2), never wrong;
  - '8/8 fields' is not a verdict: the cells filled although the field was
    absent from the chunk are counted (false_non_null);
  - the reader's source check must refuse every such cell.

Execution: python -m pytest myia_vllm/scripts/testing/test_voltron_bigtokens.py -v
"""
import importlib.util
import json
import os
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get("VOLTRON_BENCH_SRC") or os.path.join(HERE, "bench_bigtokens.py")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)   # __name__ != "__main__" -> no main()
    return mod


B = load(SRC, "bench_bigtokens_test")
FIELDS = list(B.FIELDS)

L1 = "(APIServer pid=1) INFO 12-27 13:45:19 [startup.py:38] banner version 0.34.0rc1.dev672+g8ca766326"
L2 = "(EngineCore pid=77) INFO 12-27 13:46:21 [default_loader.py:539] Loading weights took 43.67 seconds"
L3 = "(EngineCore pid=77) INFO 12-27 13:46:22 [model_runner.py:449] Model loading took 3.85 GiB memory and 46.084332 seconds"
L4 = ("(EngineCore pid=77) INFO 12-27 13:46:24 [kv_cache_utils.py:1134] GPU KV cache size: 111,542 tokens, "
      "Maximum concurrency for 32,768 tokens per request: 3.40x")
L5 = "(EngineCore pid=77) INFO 12-27 13:46:27 [model_runner.py:1227] Graph capturing finished in 2 secs, took 0.39 GiB"
L6 = ("(EngineCore pid=77) INFO 12-27 13:46:29 [core.py:436] init engine (profile, create kv cache, warmup model) "
      "took 7.59 s (compilation: 0.46 s)")
NOISE1 = "INFO 12-27 13:46:30 [default_loader.py:539] non_canonical weights took 12.3 seconds"
NOISE2 = "INFO 12-27 13:47:02 [client.py:88] POST /v1/task from 172.17.0.1:56444 -> 200, 0.4% of the KV cache"
LOG = "\n".join([L1, L2, L3, L4, L5, L6, NOISE1, NOISE2]) + "\n"

PAYLOAD = {
    "type": "classify",
    "data": "PR #78508 : [Perf][KV Offload] Skip idle write-candidate tracking\n"
            "W4A16 on a Windows host with pinned memory",
    "classes": ["unrelated", "quantization", "wsl2", "kv-cache"],
    "class_definitions": {"kv-cache": "ONLY if the ticket is about the KV cache",
                          "unrelated": "DEFAULT"},
}


# --- prompts and text --------------------------------------------------------
def test_extract_prompt_is_the_service_one():
    """Drift guard: the big arm must receive what the service sends."""
    server = load(os.environ.get("VOLTRON_SERVER_SRC") or os.path.join(HERE, "voltron_harness_server.py"),
                  "vh_server_for_bench")
    task = {"type": "extract", "data": "took 46.08 seconds", "fields": FIELDS,
            "instruction": B.l2_instruction()}
    prompt = server.build_contract(task)[1]
    assert prompt == B.extract_prompt("took 46.08 seconds", B.l2_instruction())


def test_l1_prompt_puts_the_definitions_after_the_taxonomy_and_keeps_the_text():
    prompt = B.l1_prompt(PAYLOAD)
    assert prompt.startswith("Texte :\n" + PAYLOAD["data"] + "\n\nClasse ce texte dans EXACTEMENT une de ces "
                      "classes : ['unrelated', 'quantization', 'wsl2', 'kv-cache'].\n- kv-cache : ONLY if the "
                      "ticket is about the KV cache\n- unrelated : DEFAULT\nRenvoie UNIQUEMENT un JSON")
    assert "recopiée mot pour mot (au moins 8 caractères)" in prompt


# --- gates and values -----------------------------------------------------------
def test_classify_gate_applies_the_service_rules():
    data = PAYLOAD["data"]
    good = B.classify_gate('{"classe": "kv-cache", "ligne_cle": "Skip idle write-candidate tracking"}', PAYLOAD)
    assert good == {"classe": "kv-cache", "ligne_cle": "Skip idle write-candidate tracking", "gate_ok": True}
    assert B.classify_gate('{"classe": "other", "ligne_cle": "Skip idle write-candidate tracking"}',
                           PAYLOAD)["gate_ok"] is False          # outside the taxonomy
    assert B.classify_gate('{"classe": "kv-cache", "ligne_cle": "a line that is not in the text"}',
                           PAYLOAD)["gate_ok"] is False          # not verbatim
    assert B.classify_gate('{"classe": "kv-cache", "ligne_cle": "W4A16"}',
                           PAYLOAD)["gate_ok"] is False          # under 8 chars
    assert B.classify_gate("no json here", PAYLOAD)["gate_ok"] is False


def test_l2_values_reads_both_record_shapes_and_ignores_a_cut_answer():
    answer = json.dumps({f: None for f in FIELDS} | {"version": "1.2"})
    harness = {"ok": True, "stage": "a", "answer": answer}
    assert B.l2_values(harness)["version"] == "1.2" and B.l2_values(harness)["kv_cache_tokens"] is None
    assert B.l2_values({"ok": False, "stage": "b", "answer": "{}"}) == {f: None for f in FIELDS}
    big = {"finish_reason": "stop", "content": "Here it is:\n```json\n" + answer + "\n```"}
    assert B.l2_values(big)["version"] == "1.2"
    cut = dict(big, finish_reason="length")
    assert B.l2_values(cut) == {f: None for f in FIELDS}


def test_same_value_compares_the_version_as_text_and_the_rest_as_numbers():
    assert B.same_value("version", "v0.34.0rc1", "0.34.0rc1")
    assert not B.same_value("version", "0.34.0rc1.dev2", "0.34.0rc1")
    assert B.same_value("kv_cache_tokens", "111,542 tokens", "111,542")
    assert B.same_value("model_load_memory", "3.85 GiB memory", "3.85 GiB")
    assert not B.same_value("weights_load_seconds", "12.3 seconds", "43.67")
    assert not B.same_value("weights_load_seconds", None, "43.67")


# --- the l2 tally ------------------------------------------------------------------
CHUNKS = [("c01", "\n".join([L1, L2, L3])), ("c02", "\n".join([NOISE1, NOISE2])), ("c03", LOG)]
REFERENCE = B.vr.boot_reference(LOG)


def harness_record(unit, values, ok=True):
    return {"unit": unit, "ok": ok, "stage": "a", "latency_s": 0.5,
            "answer": json.dumps({f: None for f in FIELDS} | values)}


def test_l2_cells_counts_the_cells_filled_without_a_source_line():
    records = [
        harness_record("c01", {"version": "0.34.0rc1.dev672+g8ca766326", "weights_load_seconds": "43.67",
                               "model_load_memory": "3.85 GiB", "model_load_seconds": "46.084332",
                               "kv_cache_tokens": "111,542"}),          # kv line NOT in c01
        harness_record("c02", {"version": "172.17.0.1"}),               # no source line in c02
    ]
    tally = B.l2_cells(records, CHUNKS[:2], REFERENCE)
    assert tally == {"chunks_with_record": 2, "cells": 16, "true_non_null": 4, "true_wrong_value": 0,
                     "true_missed": 0, "false_non_null": 2, "false_non_null_after_source_check": 0}


def test_l2_cells_counts_a_wrong_value_and_a_missed_field():
    records = [harness_record("c01", {"weights_load_seconds": "12.3", "model_load_memory": "3.85 GiB"})]
    tally = B.l2_cells(records, CHUNKS[:1], REFERENCE)
    assert (tally["true_wrong_value"], tally["true_missed"], tally["false_non_null"]) == (1, 2, 0)
    assert tally["cells"] == 8


def test_l2_cells_counts_only_the_chunks_that_have_a_record():
    """A --limit run leaves chunks without record: they are not 'missed'."""
    tally = B.l2_cells([harness_record("c01", {})], CHUNKS, REFERENCE)
    assert (tally["chunks_with_record"], tally["cells"], tally["true_missed"]) == (1, 8, 4)


def test_merged_fields_takes_the_first_value_in_chunk_order():
    records = [harness_record("c01", {"version": "0.34.0rc1.dev672+g8ca766326"}),
               harness_record("c02", {"version": "172.17.0.1"}),
               harness_record("c03", {f: None for f in FIELDS} | REFERENCE)]
    assert B.merged_fields(records, CHUNKS, REFERENCE) == {"correct": "8/8", "wrong": []}
    only = B.merged_fields(records[:1], CHUNKS, REFERENCE)
    assert only["correct"] == "1/8" and "kv_cache_tokens" in only["wrong"]


# --- the l1 verdict ----------------------------------------------------------------
def test_l1_verdict_strict_alt_wrong_invalid_and_valid_without_labels():
    label = {"ref": "kv-cache", "alt": "quantization", "borderline": True}
    assert B._l1_verdict("kv-cache", label) == "strict"
    assert B._l1_verdict("quantization", label) == "alt"
    assert B._l1_verdict("wsl2", label) == "wrong"
    assert B._l1_verdict(None, label) == "invalid"
    assert B._l1_verdict("wsl2", None) == "valid"       # no hand labels: validity only
    assert B._l1_verdict(None, None) == "invalid"


# --- prepare and report, on a scratch directory -------------------------------------
def test_prepare_reads_the_boot_lot_from_a_log_file():
    out = tempfile.mkdtemp(prefix="bigtokens_")
    try:
        handle, path = tempfile.mkstemp(suffix=".log")
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("earlier boot\n" + LOG + "INFO Application startup complete\n")
        code = B.main(["prepare", "--out", out, "--log", path])
        assert code == 0
        with open(os.path.join(out, "l2_log.txt"), encoding="utf-8") as fh:
            assert fh.read().startswith(L1)
        with open(os.path.join(out, "l2_reference.json"), encoding="utf-8") as fh:
            assert json.load(fh) == REFERENCE
        with open(os.path.join(out, "prep_summary.txt"), encoding="utf-8") as fh:
            assert "chunks of at most 20000" in fh.read()
    finally:
        for name in ("l2_log.txt", "l2_reference.json", "prep_summary.txt"):
            if os.path.exists(os.path.join(out, name)):
                os.remove(os.path.join(out, name))
        os.remove(path)
        os.rmdir(out)


def test_report_on_an_empty_directory_touches_no_model():
    out = tempfile.mkdtemp(prefix="bigtokens_")
    try:
        assert B.main(["report", "--out", out]) == 0
        with open(os.path.join(out, "report.json"), encoding="utf-8") as fh:
            report = json.load(fh)
        assert report["l1"] == {} and "not prepared" in report["l2"]["note"]
    finally:
        os.remove(os.path.join(out, "report.json"))
        os.rmdir(out)


def _write_lines(out, name, records):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as fh:
        for record in records:
            fh.write(json.dumps(record) + "\n")


def test_report_scores_a_narrow_arm_and_a_chunked_arm(capsys):
    out = tempfile.mkdtemp(prefix="bigtokens_")
    created = []
    try:
        # the six source lines first, then enough noise for several chunks, inside the boot
        pad = "".join("INFO pad line %05d with the number 12.3 in it\n" % i for i in range(3000))
        log_path = _temp_log("earlier boot\n" + LOG + pad + "INFO:     Application startup complete.\n")
        assert B.main(["prepare", "--out", out, "--log", log_path]) == 0
        with open(os.path.join(out, "l2_log.txt"), encoding="utf-8") as fh:
            text = fh.read()
        assert text.startswith(L1)                       # the 'earlier boot' line is not in the lot
        created += ["l2_log.txt", "l2_reference.json", "prep_summary.txt"]
        chunks = B.vr.chunk_lines(text)
        assert len(chunks) >= 3
        # narrow arm: one task on the source lines, the eight fields
        _write_lines(out, "res_l2_harness_narrow.jsonl", [harness_record("narrow", REFERENCE)])
        # chunked arm: c01 carries the eight fields, a later chunk fills an absent one
        _write_lines(out, "res_l2_harness_chunked.jsonl", [
            harness_record("c01", REFERENCE), harness_record("c02", {"version": "12.3"})])
        created += ["res_l2_harness_narrow.jsonl", "res_l2_harness_chunked.jsonl"]
        assert B.main(["report", "--out", out]) == 0
        created.append("report.json")
        capsys.readouterr()
        with open(os.path.join(out, "report.json"), encoding="utf-8") as fh:
            arms = json.load(fh)["l2"]["arms"]
        narrow = arms["l2_harness_narrow"]
        assert narrow["cells"]["true_non_null"] == 8 and narrow["cells"]["false_non_null"] == 0
        assert narrow["merged_fields"] == {"correct": "8/8", "wrong": []}
        chunked = arms["l2_harness_chunked"]
        assert len(chunks) >= 3 and chunked["cells"]["cells"] == 16       # c01 and c02 only
        assert chunked["cells"]["true_non_null"] == 8
        assert chunked["cells"]["false_non_null"] == 1                    # c02 fills 'version'
        assert chunked["cells"]["false_non_null_after_source_check"] == 0  # the check refuses it
        assert chunked["merged_fields"]["correct"] == "8/8"
        assert chunked["stages"] == {"a": 2} and chunked["mini_tokens"] is None
    finally:
        os.remove(log_path)
        for name in created:
            if os.path.exists(os.path.join(out, name)):
                os.remove(os.path.join(out, name))
        os.rmdir(out)


def _temp_log(text):
    handle, path = tempfile.mkstemp(suffix=".log")
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path


def test_big_arm_needs_its_endpoint():
    out = tempfile.mkdtemp(prefix="bigtokens_")
    try:
        assert B.main(["l1", "--arm", "big", "--out", out]) == 2
    finally:
        os.rmdir(out)


# --- elapsed time vs latency sum ------------------------------------------------------
def test_elapsed_is_the_wall_clock_and_sits_beside_the_latency_sum():
    """The sum of per-request latencies is NOT elapsed (requests overlap): a run
    writes its wall clock to elapsed_<arm>.json and report shows it."""
    out = tempfile.mkdtemp(prefix="bigtokens_")
    try:
        B._write_elapsed(out, "l1_harness", 16.25, 4)
        with open(os.path.join(out, "elapsed_l1_harness.json"), encoding="utf-8") as fh:
            payload = json.load(fh)
        assert payload["elapsed_s"] == 16.25 and payload["workers"] == 4 and payload["utc"].endswith("Z")
        args = B.build_parser().parse_args(["report", "--out", out])
        assert B._elapsed(args, "l1_harness") == 16.25
        assert B._elapsed(args, "l1_muse") is None       # runs before the file existed: no crash
        answer = json.dumps({"classe": "wsl2", "ligne_cle": "W4A16 on a Windows host"})
        _write_lines(out, "res_l1_harness.jsonl", [
            {"unit": "1", "ok": True, "stage": "a", "answer": answer, "latency_s": 1.0},
            {"unit": "2", "ok": True, "stage": "a", "answer": answer, "latency_s": 2.0}])
        with open(os.path.join(out, "l1_lot.json"), "w", encoding="utf-8") as fh:
            fh.write("[]\n")                             # report only reads l1 when the lot is prepared
        assert B.main(["report", "--out", out]) == 0
        with open(os.path.join(out, "report.json"), encoding="utf-8") as fh:
            arm = json.load(fh)["l1"]["l1_harness"]
        assert arm["latency_s"]["sum"] == 3.0 and arm["elapsed_s"] == 16.25
    finally:
        for name in ("elapsed_l1_harness.json", "res_l1_harness.jsonl", "l1_lot.json", "report.json"):
            if os.path.exists(os.path.join(out, name)):
                os.remove(os.path.join(out, name))
        os.rmdir(out)
