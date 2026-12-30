"""queue36.py : ecrit les cinq lignes de file du lot 36 C# (Serre100 : SERRE-02, 09, 21, 25, 26)
en UNE SEULE ecriture atomique, comme publish35c.py --queue.

Le lot parent (#35740) et les cinq feuilles (#35741..#35745, claims poses) sont deja publies par
pubx36c.py ; ce script n'ecrit que la file du tapis. Il ne modifie aucun autre etat.
"""
import hashlib
import importlib.util as _il
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/vllm/.tmp/lot36c_pub_3000")
CFG = ROOT / "lot36c.json"
STATE = ROOT / "lot36c.state.json"
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/queue.jsonl")
HARNESS = "D:/Production/nbcoder/harness-1a9ef9af/servers/sk-agent/harness/nb_coder"
CLONE = "D:/Production/nbcoder/coursia-tapis"
META = "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Grothendieck/GROTH-05b-GelfandKirillov-CSharp.ipynb"
ORDER = ("s02", "s09", "s21", "s25", "s26")
TIMEOUT = {k: 5400 for k in ORDER}


def feeder():
    sys.path.insert(0, HARNESS)
    m = _il.spec_from_file_location("nb_coder_feeder", HARNESS + "/nb_coder_feeder.py")
    F = _il.module_from_spec(m)
    m.loader.exec_module(F)
    return F


def state_read():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"leaves": {}}


def cfg_leaves():
    return {x["short"]: x["target"] for x in json.loads(CFG.read_text(encoding="utf-8"))["leaves"]}


def key_target(key):
    leaf = next(s for s, t in cfg_leaves().items() if t.split("/")[-1].startswith(key_target_base(key)))
    return cfg_leaves()[leaf]


def key_target_base(key):
    return {"s02": "SERRE-02-", "s09": "SERRE-09-", "s21": "SERRE-21-", "s25": "SERRE-25-", "s26": "SERRE-26-"}[key]


def on_tree(path):
    return subprocess.run(["git", "-C", CLONE, "cat-file", "-e", "origin/main:" + path],
                          capture_output=True).returncode == 0


def queue_lines(keys):
    state = state_read()
    F = feeder()
    out = []
    for key in keys:
        tgt = key_target(key)
        v = state["leaves"][tgt]
        draft = (ROOT / f"draft/{key}.md").read_text(encoding="utf-8")
        src = re.search(r"- Source Python : `([^`]+)`", draft).group(1)
        n_code = int(re.search(r"\((\d+) cellules, (\d+) code\)", draft).group(2))
        assert src == tgt.replace("-CSharp.ipynb", "-Python.ipynb"), (src, tgt)
        assert on_tree(src) and on_tree(META) and not on_tree(tgt), (src, tgt)
        it = {"issue": v["issue"], "notebook": tgt, "source_nb": src, "meta_from": META, "claim": True,
              "max_stage": 5, "hold_pr": True, "repair_rounds": 3, "timeout": TIMEOUT[key], "claim_late": True}
        assert F.line_defect(it) is None, F.line_defect(it)
        line = F.scheduler_line(it)
        assert json.loads(line) == it, (json.loads(line), it)
        out.append((key, it, line, n_code))
    return F, out


def apply_queue(keys):
    F, built = queue_lines(keys)
    for attempt in range(1, 6):
        before = LIVE.read_bytes()
        sha_before = hashlib.sha256(before).hexdigest()
        text = before.decode("utf-8-sig")
        have = {json.loads(l)["issue"] for l in text.splitlines() if l.strip()}
        for key, it, line, _n in built:
            assert it["issue"] not in have, ("deja dans la file", key, it["issue"])
        backup = ROOT / ("queue.jsonl.bak-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
        backup.write_bytes(before)
        assert backup.read_bytes() == before
        copy = ROOT / "queue36c_copy.jsonl"
        copy.write_bytes(before)
        with open(copy, "a", encoding="utf-8", newline="") as h:
            for _k, _it, line, _n in built:
                h.write(line)
        M = F._scheduler_module()
        a = len(M.load_queue(LIVE)[0])
        b = len(M.load_queue(copy)[0])
        assert b == a + len(built), (a, b, len(built))
        print(f"load_queue : {a} -> {b} (+{b - a})")
        new = before
        if new and not new.endswith(b"\n"):
            new += b"\n"
        for _k, _it, line, _n in built:
            new += line.encode("utf-8")
        if LIVE.read_bytes() != before:
            print("le fichier vivant a change entre la lecture et l'ecriture : nouvelle tentative")
            continue
        tmp = LIVE.with_name("queue.jsonl.new-lot36c")
        tmp.write_bytes(new)
        os.replace(tmp, LIVE)
        after = LIVE.read_bytes()
        sha_after = hashlib.sha256(after).hexdigest()
        items = [json.loads(l) for l in LIVE.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
        print(f"sha256 avant {sha_before}")
        print(f"sha256 apres {sha_after}")
        print(f"items avant {a} ; apres {len(items)}")
        assert len(items) == a + len(built) and sha_after == hashlib.sha256(new).hexdigest()
        for key, it, _line, n_code in built:
            got = [x for x in items if x["issue"] == it["issue"]]
            assert len(got) == 1 and got[0]["notebook"] == it["notebook"] and got[0]["claim_late"] is True, (key, got)
            st = state_read()
            st["leaves"][it["notebook"]]["queued"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            STATE.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")
            print("QUEUED", key, "issue", it["issue"], "code cells", n_code, "timeout", it["timeout"])
        return sha_before, sha_after, a, len(items)
    sys.exit("le fichier de file a change cinq fois de suite : abandon")


if __name__ == "__main__":
    st = state_read()
    assert all(key_target(k) in st["leaves"] for k in ORDER), "feuilles incompletes"
    if not all(st["leaves"][key_target(k)].get("queued") for k in ORDER):
        apply_queue(list(ORDER))
    for key in ORDER:
        v = state_read()["leaves"][key_target(key)]
        print("DONE", key, "issue", v["issue"], "claim", v.get("claim"), "queued", v.get("queued"))
