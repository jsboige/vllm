"""Echelles-08 : les onze demonstrations (une route faussee par copie) gardees dans mutations08.json, puis jouees par broken43.py.

usage : python -I -B falsifie08.py derive   (AVANT un rebuild : lit l'amorce courante et ses copies _broken_)
        python -I -B falsifie08.py run      (joue broken43.py sur l'amorce courante ; rapport broken_echelles08.out)
"""
import json
import pathlib
import subprocess
import sys

WORK = pathlib.Path(".")
AMORCE = WORK / "echelles08_amorce.csx"
JSON = WORK / "mutations08.json"


def lignes(t):
    return t.replace("\r\n", "\n").split("\n")


def derive(pref="broken"):
    ref = lignes(AMORCE.read_text(encoding="utf-8"))
    out = []
    for bro in sorted(WORK.glob("echelles08_amorce_%s_*.csx" % pref)):
        name = bro.name[len("echelles08_amorce_%s_" % pref):-4]
        mut = lignes(bro.read_text(encoding="utf-8"))
        if len(mut) != len(ref):
            raise SystemExit("%s : %d lignes contre %d" % (bro.name, len(mut), len(ref)))
        d = [i for i, (a, b) in enumerate(zip(ref, mut)) if a != b]
        if len(d) != 1:
            raise SystemExit("%s : %d lignes differentes" % (bro.name, len(d)))
        old, new = ref[d[0]], mut[d[0]]
        if "||" in old or "||" in new or ref.count(old) != 1:
            # region minimale
            p = 0
            while p < min(len(old), len(new)) and old[p] == new[p]:
                p += 1
            s = 0
            while s < min(len(old), len(new)) - p and old[len(old) - 1 - s] == new[len(new) - 1 - s]:
                s += 1
            old2, new2 = old[p:len(old) - s], new[p:len(new) - s]
            print("   %s : region minimale %r -> %r" % (name, old2, new2))
            old, new = old2, new2
        out.append([name, old, new])
    jsonf = JSON if pref == "broken" else WORK / "vary08.json"
    jsonf.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("derive %s : %d mutations ecrites dans %s" % (pref, len(out), jsonf.name))
    for name, old, new in out:
        print("   %-22s %r -> %r" % (name, old[:90], new[:90]))


def run(pref="broken"):
    jsonf = JSON if pref == "broken" else WORK / "vary08.json"
    muts = json.loads(jsonf.read_text(encoding="utf-8"))
    args = ["%s=%s||%s" % (name, old, new) for name, old, new in muts]
    outil = "broken43.py" if pref == "broken" else "vary43.py"
    p = subprocess.run([sys.executable, "-I", "-B", str(WORK / outil), str(AMORCE)] + args,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    rapport = "broken_echelles08.out" if pref == "broken" else "vary_echelles08.out"
    (WORK / rapport).write_text(p.stdout + (("\nstderr :\n" + p.stderr) if p.stderr.strip() else ""), encoding="utf-8", newline="\n")
    print(p.stdout)
    if p.stderr.strip():
        print("stderr :", p.stderr[:800])


if __name__ == "__main__":
    {"derive": derive, "derive-vary": lambda: derive("vary"), "run": run, "run-vary": lambda: run("vary")}[sys.argv[1]]()
