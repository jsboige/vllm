# -*- coding: utf-8 -*-
"""rerank_lot_c199.py -- the frozen lot of pre-registration n° 10 (mini as a re-ranker of code-search results) :
40 needs written in the voice of a working agent, in English, each with ONE oracle file of this repository.
Written by the lane on 28/12 from the docstrings of the scripts, WITHOUT naming the file, a function or a constant
of the oracle. Synthetic lot : declared as such in the reading.
usage : python -I .tmp/s6/rerank_lot_c199.py            (checks the oracle paths exist, prints sha256 of the JSON)
        python -I .tmp/s6/rerank_lot_c199.py --write    (writes .tmp/s6/rerank-needs-c199.json)"""
import hashlib
import json
import os
import sys

LOT = [
    ("cycle_check", "Production looks odd since the reboot. I want the script that prints every read-only measurement of one surveillance cycle in a single run.", "myia_vllm/scripts/monitoring/cycle_check.py"),
    ("muse_parser_check", "A client reports that the tool calls of the production model arrive damaged. Where do I verify that tool calls and final answers reach the client intact?", "myia_vllm/scripts/testing/muse_parser_check.py"),
    ("upstream_watch", "Every cycle I must tell whether the model artefacts we depend on changed upstream. Which tool compares a closed list of them with a frozen baseline?", "myia_vllm/scripts/testing/qwen4_upstream_watch.py"),
    ("restore_projections", "The 4-bit quant of the finetune stores attention projections with too much rounding error. I need the script that puts the finetune's own unquantized projections back into the weights.", "myia_vllm/scripts/quantization/restore_projections.py"),
    ("fstier_pruner", "The disk tier where old KV cache pages are offloaded keeps growing. Where is the external pruner that bounds it?", "myia_vllm/scripts/monitoring/fstier_pruner.py"),
    ("liveness_guard", "The embeddings service died overnight and nobody restarted it. Where is the guard that brings the chain back, and what are its rails?", "myia_vllm/scripts/monitoring/embedding_liveness_guard.py"),
    ("leaked_key_monitor", "A production API key was disclosed. Where is the monitor that tracks the requests still made with it?", "myia_vllm/scripts/monitoring/leaked_key_monitor.py"),
    ("wedge_telemetry", "The production engine sometimes stalls. Where do we passively sample its metrics to detect a stuck scheduler without touching it?", "myia_vllm/scripts/monitoring/wedge_telemetry.py"),
    ("traffic_identity", "We must know who really sends traffic. Which tool builds a small reviewable identity map from the privileged access logs?", "myia_vllm/scripts/monitoring/traffic_identity.py"),
    ("gateway_probe", "Dashboard posts of the seat are slow. Where is the probe that measures that transport?", "myia_vllm/scripts/monitoring/gateway_probe.py"),
    ("keepalive", "A model service crashed while idle last night. Where is the watchdog that detects an idle crash and restarts it?", "myia_vllm/scripts/keepalive_vllm.py"),
    ("proxy_logger", "I need the sidecar proxy in front of the embedding engine that forwards the allowed paths and logs the requests.", "myia_vllm/scripts/embedding-proxy-logger.py"),
    ("batching_proxy", "The embedding engine gets many single requests. Where is the middleware that groups them into batches before forwarding?", "myia_vllm/scripts/embeddings/embedding-batching-proxy.py"),
    ("fs_snapshot_diff", "Where is the instrument that diffs two read-backs of the file-system KV tier groups?", "myia_vllm/scripts/fs_tier/fs_snapshot_diff.py"),
    ("error_source_capture", "Which middleware records where each chat API request came from, good and bad traffic alike?", "myia_vllm/middleware/error_source_capture.py"),
    ("tool_turn", "A client sends a thinking flag and loses the tool turn's answer. Where is the piece that returns that answer as message content whatever the flag?", "myia_vllm/middleware/mellum_tool_turn.py"),
    ("answer_constraint", "Structured output is ignored on the production model. Where is the reasoning parser plugin that also enforces the answer constraints?", "myia_vllm/middleware/muse_answer_constraint.py"),
    ("prefix_capture", "I want to analyse cache prefixes. Where is the diagnostic middleware that dumps the raw request bodies?", "myia_vllm/middleware/prefix_capture.py"),
    ("logging_middleware", "Where is the middleware that logs the chat completion requests and responses of the engine?", "myia_vllm/middleware/logging_middleware.py"),
    ("capacity_gate", "Before delegating a call to the production engine I must know if it has room. Where is the real-time capacity verdict?", "myia_vllm/scripts/adoption/swift_capacity_gate.py"),
    ("mini_tests_driver", "I need the conveyor in which a small model writes unit tests and execution decides what is kept.", "myia_vllm/scripts/adoption/mini_tests/driver.py"),
    ("mutate", "Which module builds mutants of one top-level function from its syntax tree?", "myia_vllm/scripts/adoption/mini_tests/mutate.py"),
    ("sandbox_runner", "Where are generated tests executed inside a container without network and with a read-only filesystem?", "myia_vllm/scripts/adoption/mini_tests/sandbox_runner.py"),
    ("triage", "Generated tests failed and a stronger model must read them. Which step prepares them for that reader?", "myia_vllm/scripts/adoption/mini_tests/triage.py"),
    ("nb_coder_scheduler", "Where is the capacity-aware batch scheduler that runs the notebook grains above the driver?", "myia_vllm/scripts/adoption/nb_coder/nb_coder_scheduler.py"),
    ("drift", "A port was made from a notebook that may have changed since. Which measure tells whether the source notebook moved on the main branch?", "myia_vllm/scripts/adoption/nb_coder/nb_coder_drift.py"),
    ("detach", "Stopping the scheduler must not kill its grains. Where is the helper that starts a command outside the caller's process tree?", "myia_vllm/scripts/adoption/nb_coder/nb_coder_detach.py"),
    ("issue_from_finding", "Where is the deterministic generator that turns audit findings into issue bodies for the notebook grains?", "myia_vllm/scripts/adoption/nb_coder/issue_from_finding.py"),
    ("subject_diff_bench", "I need the bench that asks whether a pull request subject describes its diff.", "myia_vllm/scripts/testing/subject_diff_bench.py"),
    ("title_area_bench", "Where is the bench that files a merged pull request of the fork under one of eight areas from its title?", "myia_vllm/scripts/testing/title_area_bench.py"),
    ("trio_pilot", "Which module runs the pilot of a three-model critical harness on a frozen corpus with a deterministic scorer?", "myia_vllm/scripts/testing/trio_pilot.py"),
    ("copy_bench", "Where is the bench that asks a model to copy text, together with its baselines without a model?", "myia_vllm/scripts/testing/s1_copy_bench.py"),
    ("prefill_fairness", "Short requests wait too long when a big prompt arrives. Which probe measures that wait while a big uncached prompt is prefilled?", "myia_vllm/scripts/testing/probe_prefill_fairness.py"),
    ("c1_prefill", "I need the read-only script that measures the prefill rate of a service at the API level.", "myia_vllm/scripts/testing/vllm_c1_prefill.py"),
    ("c1_stream", "Which script measures the single-stream decode rate of a service at the API?", "myia_vllm/scripts/testing/vllm_c1_stream.py"),
    ("logit_kl_gate", "For a maintenance-window A/B I must tell whether a candidate engine changed the model's behaviour. Where is the gate that compares logit distributions?", "myia_vllm/scripts/testing/logit_kl_gate.py"),
    ("cap_compare", "Which script pairs two bench runs and computes the confidence interval and the exact paired test?", "myia_vllm/scripts/testing/capability_bench/compare.py"),
    ("cap_run_tools", "I need the tool-calling bench that exercises both the chat-completions and the messages endpoints.", "myia_vllm/scripts/testing/capability_bench/run_tools.py"),
    ("path_reset_probe", "Requests die at a 30 second wall in front of the embeddings relay. Which probe counts them per path?", "myia_vllm/scripts/testing/embedding_path_reset_probe.py"),
    ("quantize_k2", "Where is the script that quantizes the K2-Horizon MoVA model to 4-bit weights?", "myia_vllm/scripts/quantization/quantize_k2_horizon.py"),
]

OUT = "D:/Dev/vllm/.tmp/s6/rerank-needs-c199.json"


def main():
    items, bad = [], []
    for i, (key, need, oracle) in enumerate(LOT, 1):
        if not os.path.isfile("D:/Dev/vllm/" + oracle):
            bad.append(oracle)
        items.append({"id": i, "key": key, "need": need, "oracle": oracle})
    assert len({x["oracle"] for x in items}) == len(items), "one oracle file per need"
    assert len({x["need"] for x in items}) == len(items)
    body = json.dumps({"_doc": "Pre-registration n° 10, seat myia-po-2026:vllm, 28/12/2026 — 40 needs, one oracle file each; "
                                "written by the lane from the docstrings, synthetic, no identifier of the oracle quoted.",
                       "items": items}, ensure_ascii=False, indent=1) + "\n"
    sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
    print("needs=%d missing_oracles=%d sha256=%s bytes=%d" % (len(items), len(bad), sha, len(body.encode("utf-8"))))
    for b in bad:
        print("MISSING", b)
    if "--write" in sys.argv:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        print("written", OUT)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
