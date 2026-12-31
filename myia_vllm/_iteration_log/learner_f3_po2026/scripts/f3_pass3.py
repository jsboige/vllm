# -*- coding: utf-8 -*-
"""F3 « prediction of execution », pass 3 — the instrument of pass 2, three gaps closed (#1030).

Notebook: ``MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb`` (jsboige/CoursIA),
git blob ``504337b6514e84fd346f34dd003208991126718c`` — the blob of passes 1 and 2.

The rule is ``../PREREGISTRATION-F3-PASS3.md``, committed and posted before the first call.
This module does not re-implement pass 2: it imports ``f3_pass2.py`` and changes only what the
pass-2 findings asked for (``../RESULTS-F3-PASS2-ARMS-A-B.md``, « What the pass says about the
instrument »):

1. explicit cell markers: each rendered cell is preceded by ``===== CELLULE <n> =====`` and the
   question names that line (``MARK``, ``QUESTION_P3``, ``render_p3``);
2. caps of 8 192 tokens on every arm; the learner arms call a one-slot loopback instance of the
   same GGUF (32 768 tokens, as amendment A1 of pass 2) — the trial service is not touched;
3. the control's prompt cap goes from 8 000 to 12 000 tokens, so cell 30 (9 881 tokens unmarked)
   is asked;
4. the environment-dependent cells are labelled in ``F3-PASS3/labels.json`` before the calls and
   read apart (``readings``).

    python -I f3_pass3.py prompts  --nb <notebook.ipynb> --oracle <oracle.json> --out <prompts.sha256> [--check]
    python -I f3_pass3.py play     --nb <notebook.ipynb> --oracle <oracle.json> --prompts <prompts.sha256> \
                                   --arm <arm name> --out <records.jsonl>
    python -I f3_pass3.py report   <records.jsonl> [<records.jsonl> ...] [--json <summary.json>]
    python -I f3_pass3.py readings --labels <labels.json> --arm <learner arm> --control <control records> \
                                   [--json <out.json>] <learner records.jsonl> [...]
    python -I f3_pass3.py selftest                      # checks, no call

Only ``play`` calls a model.  The oracle and its style are those of pass 2 (``F3-PASS2/oracle.json``,
its ``style`` is the rendering style); only the rendering of the prompt changes here.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import f3_pass2 as p2  # noqa: E402

RULE = 0.90  # « matched »: line ratio at or above this value (pass-3 main reading)
MARK = "===== CELLULE {i} ====="
QUESTION_P3 = (
    "Voici un carnet Jupyter ; chaque cellule y est précédée de la ligne "
    "« ===== CELLULE <numéro> ===== », qui donne son numéro dans le carnet. "
    "On va l'exécuter depuis le début dans un noyau neuf. "
    "Quelle est la sortie console exacte de la cellule {n} ? Réponds uniquement par cette sortie."
)

# The three arms of pass 3.  Same learner, same GGUF, same template defaults as pass 2.
ARMS_P3 = {
    # A: thinking as served, cap 8 192 — the one-slot loopback instance of amendment A1 (32 768)
    "alpie-free-p3": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": p2.route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031"),
        "setting": "F3_ALPIE_1SLOT_URL",
        "max_tokens": 8192,
        "enable_thinking": None,
    },
    # B: thinking cut, cap 8 192
    "alpie-off-p3": {
        "learner": "alpie-seed-9b-q4_k_m",
        "url": p2.route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031"),
        "setting": "F3_ALPIE_1SLOT_URL",
        "max_tokens": 8192,
        "enable_thinking": False,
    },
    # C (F7 control): Muse Glimmer 1.5 30B as served, through the hub alias swift-1.5-27b,
    # cap 8 192, prompt cap 12 000 tokens so that cell 30 is asked
    "control-muse-p3": {
        "learner": "muse-glimmer-15-30b",
        "url": p2.route("F3_HUB_URL"),
        "setting": "F3_HUB_URL",
        "model": "swift-1.5-27b",
        "max_tokens": 8192,
        "enable_thinking": None,
        "key_config": p2.SK_CONFIG,
        "key_entry": "qwen3.6-35b-a3b",
        "max_prompt_tokens": 12000,
        "tokenize_url": p2.route("F3_MUSE_TOKENIZE_URL"),
        "tokenize_setting": "F3_MUSE_TOKENIZE_URL",
        "tokenize_model": "qwen4-35b-a3b",
    },
}
WALL_BUDGET_S_P3 = {"alpie-free-p3": 2400, "alpie-off-p3": 900, "control-muse-p3": 3600}
# bands of the learner reading, on the readable cells (3 cells x 2 passes = 6 records)
BANDS = ((5, "reads"), (2, "reads in part"), (0, "does not read"))
CONTROL_BAR = 5  # matched records, out of the 6 readable records (cells 2, 6, 30 x 2 passes)


def cell_block(cells, i, style):
    return MARK.format(i=i) + "\n" + p2.cell_text(cells[i], style)


def render_p3(cells, n, style):
    """The pass-2 rendering, each cell preceded by its marker line, and the pass-3 question."""
    parts = [cell_block(cells, i, style) for i in range(0, n + 1)]
    return style["join"].join(parts) + style["qjoin"] + QUESTION_P3.format(n=n)


def install():
    """Put the pass-3 arms, wall budgets and marked rendering in the pass-2 module."""
    p2.ARMS.clear()
    p2.ARMS.update(ARMS_P3)
    p2.WALL_BUDGET_S.clear()
    p2.WALL_BUDGET_S.update(WALL_BUDGET_S_P3)
    p2.QUESTION = QUESTION_P3
    p2.render = render_p3


def cmd_prompts(a):
    nb, _info = p2.load_nb(a.nb)
    cells = nb["cells"]
    oracle = json.load(open(a.oracle, encoding="utf-8"))
    kept = [int(x) for x in oracle["kept"]]
    style = dict(oracle.get("style") or p2.DEFAULT_STYLE)
    L = ["# F3 pass 3 prompts (marked rendering) - notebook git blob %s" % p2.NB_BLOB,
         "# style %s" % json.dumps(style, sort_keys=True, ensure_ascii=False),
         "# marker %s" % json.dumps(MARK, ensure_ascii=False),
         "# question %s" % json.dumps(QUESTION_P3, ensure_ascii=False),
         "# cell_index sha256(prompt utf-8) chars"]
    for i in kept:
        p = render_p3(cells, i, style)
        L.append("%d %s %d" % (i, p2.sha256_text(p), len(p)))
    text = "\n".join(L) + "\n"
    if a.check:
        cur = open(a.out, encoding="utf-8").read()
        if cur != text:
            print("CHECK FAILED: %s differs from the marked rendering" % a.out)
            return 1
        print("CHECK OK: %s equals the marked rendering (%d cells)" % (a.out, len(kept)))
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(text, end="")
    return 0


def cmd_play(a):
    install()
    return p2.cmd_play(a)


# ---- readings (after the calls; reads record files only) ---------------------


def matched(rec):
    """The pass-3 main rule on one record: not a failed call, line ratio >= 0.90."""
    if rec is None or rec.get("call_failed"):
        return False
    lr = rec.get("line_match_ratio")
    return isinstance(lr, (int, float)) and lr >= RULE


def load_records(paths):
    out = []
    for path in paths:
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def load_labels(path):
    d = json.load(open(path, encoding="utf-8"))
    env = sorted(int(k) for k, v in d["cells"].items() if v.get("depends_on_environment"))
    readable = sorted(int(k) for k, v in d["cells"].items() if not v.get("depends_on_environment"))
    return readable, env, d


def band(n):
    for floor, name in BANDS:
        if n >= floor:
            return name
    return BANDS[-1][1]


def read_arm(recs, readable, env):
    by = {}
    for r in recs:
        by.setdefault(r["cell_index"], {})[r["pass"]] = r
    rows = []
    for c in sorted(by):
        r1, r2 = by[c].get(1), by[c].get(2)
        rows.append({
            "cell": c,
            "group": "readable" if c in readable else ("environment" if c in env else "unlabelled"),
            "matched": [matched(r1), matched(r2)] if (r1 or r2) else [None, None],
            "ratio": [r.get("line_match_ratio") if r else None for r in (r1, r2)],
            "envelope": [r.get("match_envelope") if r else None for r in (r1, r2)],
            "exact": [r.get("match_exact") if r else None for r in (r1, r2)],
            "status": [r.get("status") if r else None for r in (r1, r2)],
            "finish": [r.get("finish_reason") if r else None for r in (r1, r2)],
            "tokens_out": [r.get("tokens_out") if r else None for r in (r1, r2)],
            "latency_s": [r.get("latency_s") if r else None for r in (r1, r2)],
        })
    rd = [r for r in recs if r["cell_index"] in readable]
    ev = [r for r in recs if r["cell_index"] in env]
    stable = sum(1 for row in rows if row["matched"][0] is not None and row["matched"][1] is not None
                 and row["matched"][0] == row["matched"][1])
    answered = sum(1 for row in rows if row["matched"][0] is not None and row["matched"][1] is not None)
    ok = [r for r in recs if not r.get("call_failed")]
    return {
        "records": len(recs),
        "calls_failed": len(recs) - len(ok),
        "readable_records": len(rd),
        "readable_matched": sum(1 for r in rd if matched(r)),
        "readable_envelope": sum(1 for r in rd if r.get("match_envelope")),
        "readable_exact": sum(1 for r in rd if r.get("match_exact")),
        "environment_records": len(ev),
        "environment_matched": sum(1 for r in ev if matched(r)),
        "tokens_in": sum(r.get("tokens_in") or 0 for r in ok),
        "tokens_out": sum(r.get("tokens_out") or 0 for r in ok),
        "seconds": round(sum(r.get("latency_s") or 0 for r in ok), 3),
        "stable_cells": stable,
        "answered_cells": answered,
        "rows": rows,
    }


def cmd_readings(a):
    readable, env, labels = load_labels(a.labels)
    recs = load_records(a.files)
    arms = sorted({r["arm"] for r in recs})
    ctl = read_arm([r for r in recs if r["arm"] == a.control], readable, env)
    out = {"rule": "line ratio >= %.2f" % RULE, "readable_cells": readable, "environment_cells": env,
           "control_bar": CONTROL_BAR, "arm": a.arm, "control": a.control, "arms": {}}
    for arm in arms:
        sel = [r for r in recs if r["arm"] == arm]
        out["arms"][arm] = read_arm(sel, readable, env)
    if a.arm in out["arms"]:
        lr = out["arms"][a.arm]
        out["learner_band"] = band(lr["readable_matched"])
        out["control_reaches_bar"] = ctl["readable_matched"] >= CONTROL_BAR
        cells = []
        for row in lr["rows"]:
            crow = next((x for x in ctl["rows"] if x["cell"] == row["cell"]), None)
            cm = crow["matched"] if crow else [None, None]
            if row["group"] == "environment":
                verdict = "environment-dependent, read apart"
            elif row["matched"] == [True, True]:
                verdict = "learner matched both passes"
            elif cm == [True, True] and row["matched"] == [False, False]:
                verdict = "question to ask"
            elif cm == [False, False] and row["matched"] == [False, False]:
                verdict = "notebook defect"
            else:
                verdict = "unresolved"
            cells.append({"cell": row["cell"], "group": row["group"], "learner": row["matched"],
                          "control": cm, "verdict": verdict})
        out["cells"] = cells
        out["questions_to_ask"] = sum(1 for c in cells if c["verdict"] == "question to ask")
        out["defects"] = sum(1 for c in cells if c["verdict"] == "notebook defect")
        out["unresolved"] = sum(1 for c in cells if c["verdict"] == "unresolved")
    text = json.dumps({k: v for k, v in out.items() if k != "arms"}, ensure_ascii=False, indent=1)
    print(text)
    for arm in arms:
        r = out["arms"][arm]
        print("%s: readable matched %d/%d (envelope %d, exact %d) ; environment matched %d/%d ; "
              "failed %d ; stable %d/%d ; tokens in %d out %d ; %.1f s" % (
                  arm, r["readable_matched"], r["readable_records"], r["readable_envelope"],
                  r["readable_exact"], r["environment_matched"], r["environment_records"],
                  r["calls_failed"], r["stable_cells"], r["answered_cells"], r["tokens_in"],
                  r["tokens_out"], r["seconds"]))
        for row in r["rows"]:
            print("  cell %2d %-11s matched=%s ratio=%s exact=%s status=%s finish=%s out=%s" % (
                row["cell"], row["group"], row["matched"], row["ratio"], row["exact"],
                row["status"], row["finish"], row["tokens_out"]))
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    return 0


def cmd_report(a):
    return p2.cmd_report(a)


# ---- selftest ---------------------------------------------------------------


def cmd_selftest(_a):
    for name, arm in ARMS_P3.items():
        assert arm["max_tokens"] >= 8192, name
        assert arm.get("url"), "%s has no route: %s" % (name, arm.get("setting"))
    assert ARMS_P3["alpie-free-p3"]["enable_thinking"] is None
    assert ARMS_P3["alpie-off-p3"]["enable_thinking"] is False
    assert ARMS_P3["alpie-free-p3"]["url"] == ARMS_P3["alpie-off-p3"]["url"]
    assert ARMS_P3["alpie-free-p3"]["url"] == p2.route("F3_ALPIE_1SLOT_URL", "http://127.0.0.1:5031")
    assert ARMS_P3["control-muse-p3"]["max_prompt_tokens"] == 12000
    assert ARMS_P3["control-muse-p3"]["model"] == "swift-1.5-27b"
    assert WALL_BUDGET_S_P3["alpie-free-p3"] == 2400
    p = p2.payload_for(ARMS_P3["alpie-free-p3"], "m", "x")
    assert p["max_tokens"] == 8192 and "chat_template_kwargs" not in p
    p = p2.payload_for(ARMS_P3["alpie-off-p3"], "m", "x")
    assert p["max_tokens"] == 8192 and p["chat_template_kwargs"] == {"enable_thinking": False}
    # marked rendering: the marker precedes every cell, the question names it, pass 2 had neither
    cells = [{"cell_type": "code", "source": "print(1)"}, {"cell_type": "markdown", "source": "titre"}]
    st = dict(p2.DEFAULT_STYLE)
    r = render_p3(cells, 1, st)
    assert r.startswith("===== CELLULE 0 =====\n```python\nprint(1)\n```"), r[:80]
    assert "===== CELLULE 1 =====\ntitre" in r
    assert r.endswith(QUESTION_P3.format(n=1))
    assert p2.render(cells, 1, st) != r and len(p2.render(cells, 1, st)) < len(r)
    # the matched rule
    assert matched({"line_match_ratio": 0.9}) and matched({"line_match_ratio": 1.0})
    assert not matched({"line_match_ratio": 0.889}) and not matched({"line_match_ratio": None})
    assert not matched({"call_failed": True, "line_match_ratio": 1.0}) and not matched(None)
    assert band(6) == "reads" and band(5) == "reads" and band(4) == "reads in part"
    assert band(2) == "reads in part" and band(1) == "does not read" and band(0) == "does not read"
    # labels: 4 and 13 depend on the environment, 2, 6 and 30 are readable; kept cells only
    labels = os.path.join(os.path.dirname(HERE), "F3-PASS3", "labels.json")
    readable, env, d = load_labels(labels)
    assert env == [4, 13] and readable == [2, 6, 30], (readable, env)
    assert d["notebook_blob_sha"] == p2.NB_BLOB
    # publication guard: no private-network address in the bench folder
    private = p2.private_addresses(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    assert not private, "REFUSED, publication: private-network address in %s" % (private,)
    print("selftest OK: caps >= 8192, marked rendering, matched rule, bands, labels, publication")
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prompts")
    s.add_argument("--nb", required=True)
    s.add_argument("--oracle", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--check", action="store_true")
    s = sub.add_parser("play")
    s.add_argument("--nb", required=True)
    s.add_argument("--oracle", required=True)
    s.add_argument("--prompts", required=True)
    s.add_argument("--arm", required=True, choices=sorted(ARMS_P3))
    s.add_argument("--cells", default=None, help="comma-separated cell indexes to ask (default: every kept cell)")
    s.add_argument("--out", required=True)
    s = sub.add_parser("report")
    s.add_argument("files", nargs="+")
    s.add_argument("--json")
    s = sub.add_parser("readings")
    s.add_argument("files", nargs="+")
    s.add_argument("--labels", required=True)
    s.add_argument("--arm", required=True)
    s.add_argument("--control", required=True)
    s.add_argument("--json")
    sub.add_parser("selftest")
    a = ap.parse_args()
    return {"prompts": cmd_prompts, "play": cmd_play, "report": cmd_report,
            "readings": cmd_readings, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
