"""Renumerote le lot C# n°44 en n°45 (le numero 44 est pris par un lot Rust, #36153) : les specs locales,
les commentaires deja poses sur l'issue #36404, la revendication et le titre de l'issue.

usage : python -I -B renumber_lot45.py [--apply]
"""
import json
import pathlib
import shutil
import subprocess
import sys

BASH = "C:/Program Files/Git/bin/bash.exe"
GH_AS = "d:/roo-extensions/scripts/github/gh-as.sh"
REPO, ISSUE = "jsboige/CoursIA", 36404
WORK = pathlib.Path(".")
ANCIEN, NOUVEAU = "n°44", "n°45"
TITRE = ("Lot « C# · vllm n°45 » — jumeaux C# de trois carnets "
         "(ANALYSE-16, Echelles-08, VERIF-10) ; suite du lot n°43, marqué livré")


def gh(*args):
    p = subprocess.run([BASH, GH_AS, "jsboige", "api", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise SystemExit("gh api %s : rc=%s %s" % (list(args)[:4], p.returncode, p.stderr[-400:]))
    return json.loads(p.stdout) if p.stdout.strip() else {}


# 1. les sources de specs (le numero apparait en ligne 5)
for nom in ("spec16_template.md", "spec08_template.md", "spec_verif10.md"):
    p = WORK / nom
    t = p.read_text(encoding="utf-8")
    old = "(lot C# · vllm %s)" % ANCIEN
    if old in t:
        assert t.count(old) == 1, (nom, t.count(old))
        t = t.replace(old, "(lot C# · vllm %s)" % NOUVEAU)
    else:
        assert t.count("(lot C# · vllm %s)" % NOUVEAU) == 1, nom
    p.write_text(t, encoding="utf-8", newline="\n")
    print("%-24s : lot %s" % (nom, NOUVEAU))

# 2. les outils passes en 45
for src, dst in (("proof44.py", "proof45.py"), ("publish44_20270101.py", "publish45_20270101.py"), ("feed44.py", "feed45.py")):
    t = (WORK / src).read_text(encoding="utf-8")
    t = t.replace("(lot C# · vllm n°44)", "(lot C# · vllm n°45)")
    t = t.replace("proof44_%s.out", "proof45_%s.out").replace("proof44.py", "proof45.py")
    t = t.replace("targets44.json", "targets45.json").replace("claim44.md", "claim45.md").replace("posted44.json", "posted45.json")
    t = t.replace("post44_%s.json", "post45_%s.json").replace("posted44_%s.json", "posted45_%s.json")
    t = t.replace("patch44_body.json", "patch45_body.json").replace("patched44_body.json", "patched45_body.json")
    t = t.replace("patch44_claim.json", "patch45_claim.json").replace("patched44_claim.json", "patched45_claim.json")
    t = t.replace("claim_scan44.out", "claim_scan45.out")
    t = t.replace("lot C# n°44 (approvisionnement", "lot C# n°45 (approvisionnement")
    t = t.replace("Suite du lot n°43 (#36390)", "Suite du lot n°43 (#36390)")
    (WORK / dst).write_text(t, encoding="utf-8", newline="\n")
    print("%-24s -> %s" % (src, dst))
if (WORK / "posted44.json").exists():
    shutil.copyfile(WORK / "posted44.json", WORK / "posted45.json")
    print("posted45.json : etat des commentaires reporte")

# 3. les comments deja poses : on republie le corps local
state = json.loads((WORK / "posted45.json").read_text(encoding="utf-8"))
SPECS = {"analyse16": "spec_analyse16.md", "echelles08": "spec_echelles08.md", "verif10": "spec_verif10.md"}
for tag, cid in sorted(state["specs"].items()):
    body = (WORK / SPECS[tag]).read_text(encoding="utf-8").replace("\r\n", "\n")
    if "--apply" not in sys.argv:
        print("   %-11s id %s : %d car. (a poster)" % (tag, cid, len(body)))
        continue
    jf = WORK / ("post45_%s.json" % tag)
    jf.write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8", newline="\n")
    res = gh("-X", "PATCH", "repos/%s/issues/comments/%s" % (REPO, cid), "--input", jf.as_posix())
    print("   %-11s id %s : %d car. -> %s" % (tag, cid, len(body), res.get("html_url", "")))

# 4. la revendication
claim = (WORK / "claim45.md").read_text(encoding="utf-8") if (WORK / "claim45.md").exists() else ""
if not claim:
    claim = (WORK / "claim44.md").read_text(encoding="utf-8").replace("lot C# n°44", "lot C# n°45")
    (WORK / "claim45.md").write_text(claim, encoding="utf-8", newline="\n")
if state.get("claim"):
    if "--apply" not in sys.argv:
        print("   claim       id %s : %d car. (a poster)" % (state["claim"], len(claim)))
    else:
        jf = WORK / "patch45_claim.json"
        jf.write_text(json.dumps({"body": claim.rstrip("\n")}, ensure_ascii=False), encoding="utf-8", newline="\n")
        res = gh("-X", "PATCH", "repos/%s/issues/comments/%s" % (REPO, state["claim"]), "--input", jf.as_posix())
        print("   claim       id %s : %d car. -> %s" % (state["claim"], len(claim), res.get("html_url", "")))

# 5. le titre de l'issue
if "--apply" not in sys.argv:
    print("   titre       : %s" % TITRE)
else:
    jf = WORK / "patch45_title.json"
    jf.write_text(json.dumps({"title": TITRE}, ensure_ascii=False), encoding="utf-8", newline="\n")
    res = gh("-X", "PATCH", "repos/%s/issues/%d" % (REPO, ISSUE), "--input", jf.as_posix())
    print("   titre       : %s" % res.get("title"))
