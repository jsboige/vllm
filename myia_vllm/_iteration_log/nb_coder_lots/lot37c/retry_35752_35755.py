"""retry_35752_35755.py : remet en file les deux grains rejetees du lot C# n°37, apres la
correction de LEUR cause dans la spec (amend_35752_35755.py, appliquee 30/12 02:52Z) :

  #35752 (SERRE-07) : `reject` du 30/12 02:40:39Z — l'exposant scientifique ecrit sur trois
    chiffres par .NET (`1.7E-009`) au lieu de deux en minuscule (`1.7e-09`) ; la regle est
    ecrite dans la spec (mesure pwsh/.NET + Python du 30/12 02:47Z).
  #35755 (SERRE-30) : `reject` du 30/12 02:33:37Z — des constantes recopiees de la sortie du
    jumeau Python restaient dans le carnet ; la regle est ecrite dans la spec.

Ce n'est donc PAS un renvoi a l'aveugle : la cause est reglee dans la spec avant la remise en
file. Mecanique : ecriture atomique validee par `load_queue` du harnais epingle ; le champ
`retry` de la ligne de file passe a `max(ligne, grain) + 1` (le planificateur ne requeue que si
`item.retry > grain.retry`).
"""
import hashlib
import importlib.util as _il
import json
import os
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path("D:/vllm/.tmp/nbcoder/conveyor-20261203-reprise")
LIVE = BASE / "queue.jsonl"
STATE = BASE / "live" / "state.json"
HARNESS = "D:/Production/nbcoder/harness-1a9ef9af/servers/sk-agent/harness/nb_coder"
SCRATCH = Path("D:/vllm/.tmp/cyc30a")
REOFFER = [35752, 35755]


def feeder():
    sys.path.insert(0, HARNESS)
    m = _il.spec_from_file_location("nb_coder_feeder", HARNESS + "/nb_coder_feeder.py")
    F = _il.module_from_spec(m)
    m.loader.exec_module(F)
    return F


F = feeder()
M = F._scheduler_module()

state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
grains = state.get("grains") or {}
for n in REOFFER:
    g = grains.get(str(n)) or grains.get(n) or {}
    print(f"grain #{n} : retry={g.get('retry', 0)} attempts={g.get('attempts', g.get('attempt', '?'))}"
          f" verdict={g.get('verdict')}")

for attempt in range(1, 6):
    before = LIVE.read_bytes()
    sha_before = hashlib.sha256(before).hexdigest()
    text = before.decode("utf-8-sig")
    out, touched = [], []
    for l in text.splitlines():
        if not l.strip():
            continue
        it = json.loads(l)
        if it.get("issue") in REOFFER:
            g = grains.get(str(it["issue"])) or grains.get(it["issue"]) or {}
            want = max(int(it.get("retry", 0) or 0), int(g.get("retry", 0) or 0)) + 1
            if int(it.get("retry", 0) or 0) < want:
                it["retry"] = want
                l = json.dumps(it, ensure_ascii=False, separators=(",", ": "))
                touched.append((it["issue"], want))
        out.append(l)
    if not touched:
        print("rien a remettre en file (retry deja present ou superieur)")
        for l in text.splitlines():
            it = json.loads(l) if l.strip() else {}
            if it.get("issue") in REOFFER:
                print("  ", it["issue"], "retry =", it.get("retry"))
        sys.exit(0)
    new = ("\n".join(out) + "\n").encode("utf-8")
    backup = SCRATCH / ("queue.jsonl.bak-retry35752-35755-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    backup.write_bytes(before)
    assert backup.read_bytes() == before
    copy = SCRATCH / "queue_retry35752_35755_copy.jsonl"
    copy.write_bytes(new)
    a = len(M.load_queue(LIVE)[0])
    b = len(M.load_queue(copy)[0])
    assert b == a, (a, b)
    if LIVE.read_bytes() != before:
        print("le fichier vivant a change : nouvelle tentative")
        continue
    tmp = LIVE.with_name("queue.jsonl.new-retry35752-35755")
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
    print("remises en file :", touched)
    sys.exit(0)
sys.exit("le fichier de file a change cinq fois de suite : abandon")
