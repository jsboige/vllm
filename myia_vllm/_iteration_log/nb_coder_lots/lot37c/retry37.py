"""retry37.py : remet en file le grain #35745 (SERRE-26, lot n°36), rejete le 30/12 01:15Z.

Meme mecanisme que retry35.py (ecriture atomique validee par `load_queue` du harnais epingle) :
le champ `retry` passe de 1 (absent) a 1 — la convention de re-offre d'un grain `failed`.
La spec de la feuille #35745 a ete corrigee avant (amend_specs37.py) : les deux constats
majeurs du critique (limites de cadre, verifications `Exige`) y sont regles.
"""
import hashlib
import importlib.util as _il
import json
import os
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LIVE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise/queue.jsonl")
HARNESS = "D:/Production/nbcoder/harness-1a9ef9af/servers/sk-agent/harness/nb_coder"
SCRATCH = Path("D:/vllm/.tmp/lot37c_pub_0100")
REOFFER = [35745]


def feeder():
    sys.path.insert(0, HARNESS)
    m = _il.spec_from_file_location("nb_coder_feeder", HARNESS + "/nb_coder_feeder.py")
    F = _il.module_from_spec(m)
    m.loader.exec_module(F)
    return F


F = feeder()
M = F._scheduler_module()

for attempt in range(1, 6):
    before = LIVE.read_bytes()
    sha_before = hashlib.sha256(before).hexdigest()
    text = before.decode("utf-8-sig")
    out, touched = [], []
    for l in text.splitlines():
        if not l.strip():
            continue
        it = json.loads(l)
        if it.get("issue") in REOFFER and "retry" not in it:
            it["retry"] = 1
            touched.append(it["issue"])
            l = json.dumps(it, ensure_ascii=False, separators=(",", ": "))
        out.append(l)
    if not touched:
        print("rien a remettre en file (retry deja present)")
        for l in text.splitlines():
            it = json.loads(l) if l.strip() else {}
            if it.get("issue") in REOFFER:
                print("  ", it["issue"], "retry =", it.get("retry"))
        sys.exit(0)
    new = ("\n".join(out) + "\n").encode("utf-8")
    backup = SCRATCH / ("queue.jsonl.bak-retry-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    backup.write_bytes(before)
    assert backup.read_bytes() == before
    copy = SCRATCH / "queue37_retry_copy.jsonl"
    copy.write_bytes(new)
    a = len(M.load_queue(LIVE)[0])
    b = len(M.load_queue(copy)[0])
    assert b == a, (a, b)
    if LIVE.read_bytes() != before:
        print("le fichier vivant a change : nouvelle tentative")
        continue
    tmp = LIVE.with_name("queue.jsonl.new-retry37")
    tmp.write_bytes(new)
    os.replace(tmp, LIVE)
    items = [json.loads(l) for l in LIVE.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    sha_after = hashlib.sha256(LIVE.read_bytes()).hexdigest()
    print("sha256 avant", sha_before[:16])
    print("sha256 apres", sha_after[:16])
    print("items", a, "->", len(items))
    for it in items:
        if it.get("issue") in REOFFER:
            print("  ", it["issue"], "retry =", it.get("retry"), "| notebook", it["notebook"].split("/")[-1])
    sys.exit(0)
sys.exit("le fichier de file a change cinq fois de suite : abandon")
