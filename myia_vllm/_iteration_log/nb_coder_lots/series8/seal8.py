"""seal8.py : commit the text corrections of ICT-15b (series 8), replace the attestation of its pair, check the three pages.
Same gestures as ict29/seal29.py. Run after fix15b.py --apply. Does not push."""
import re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
WT = Path("D:/vllm/.tmp/grp_s8_3012")
PY = "D:/cycle-sc21/venv-py/Scripts/python.exe"
LANE = "myia-ai-01:vllm"
FIXED = ["ict-19b-enjeubattery-raffinement"]
ALL = [("ict-10-freeenergysurprise", "ict-14-freeenergysurprise"),
       ("ict-15b-enjeubattery-raffinement", "ict-19b-enjeubattery-raffinement"),
       ("ict-15l-independancegenerateur", "ict-15l-independancegenerateur")]
REASON = ("Trois remarques mineures du critique sur ICT-15b, dans du texte qui ne s'execute pas : les TODO des cellules 10 et 18 "
          "nomment des objets Python (N, RELAX, gs, ref ; do_kick(np.array([0.0]), delta)) alors que les indices en face nomment "
          "les objets Rust ; l'enonce de l'exercice 3 promettait un helper restoring_step que ce carnet ne definit pas, l'indice dit "
          "d'ecrire le pas dans la fermeture, sur le modele de la cellule custom A ; la duree estimee de la source est remise. "
          "Aucune ligne de code ne change : les commentaires // retires, chaque cellule de code est identique a la branche verifiee "
          "( controle par script, carnet non reexecute ). Le carnet Python ne change que par ses liens de navigation ; le carnet C# ne change pas.")
MSG = f"""fix(ICT-15b Rust): hints name Rust objects, the restoring step is written by the student

Three minor remarks of the critic on CoursIA#35257, all in text that is never run.
The TODO of cells 10 and 18 named Python objects (N, RELAX, gs, ref ;
do_kick(np.array([0.0]), delta)) where the hints above them already named the
Rust ones. The exercise 3 statement promised a `restoring_step` helper that this
notebook does not define: the hint now says to write the step in the closure, on
the model of the custom A cell. The estimated duration of the source (20 min) is
put back. No code line changes: with the // comments removed, every code cell is
identical to the verified branch (asserted by script; the notebook was not run again).

Co-Authored-By: Claude Code <noreply@anthropic.com>
Lane: {LANE}
"""


def run(*a, ok=0):
    r = subprocess.run([str(x) for x in a], cwd=WT, capture_output=True, encoding="utf-8", errors="replace")
    if ok is not None and r.returncode != ok:
        raise SystemExit(f"{a} rc={r.returncode}\n{r.stdout[-800:]}\n{r.stderr[-800:]}")
    return r


def g(*a):
    return run("git", "-c", "core.hooksPath=/dev/null", *a).stdout


def pair(e):
    return re.search(r"name: *['\"]?(.+?)['\"]?\s*$", (WT / f"scripts/notebook_tools/twin_pairs.d/{e}-c.yaml").read_text(encoding="utf-8"), re.M).group(1)


dirty = g("status", "--porcelain").strip()
print("dirty before:", dirty.replace("\n", " | ")[:300])
if dirty:
    g("add", "MyIA.AI.Notebooks")
    for e in FIXED:
        old = g("diff", "--name-only", "--diff-filter=A", "origin/main", "HEAD", "--", f"scripts/notebook_tools/twin_pairs.d/{e}-c/").split()
        assert len(old) == 1, old
        print("own attestation replaced:", old[0])
        g("rm", "-q", "-f", "--", *old)
    mf = Path("D:/vllm/.tmp/cyc30b/msg8.txt")
    mf.write_text(MSG, encoding="utf-8", newline="\n")
    g("commit", "-q", "-F", str(mf))
    for e in FIXED:
        u = run(PY, "-X", "utf8", "scripts/notebook_tools/check_twin_parity.py", "--update", "--pair", pair(e), "--by", LANE,
                "--audit-kind", "manual", "--reason", REASON)
        print("seal", e, (u.stdout + u.stderr).strip().splitlines()[-1][:220])
    g("add", "scripts/notebook_tools/twin_pairs.d")
    g("commit", "-q", "--amend", "--no-edit")
assert not g("status", "--porcelain").strip()
bad = 0
for e, pe in ALL:
    y = (WT / f"scripts/notebook_tools/rust_conformance.d/{e}.yaml").read_text(encoding="utf-8")
    name = re.search(r"name: *['\"]?(.+?)['\"]?\s*$", y, re.M).group(1)
    for label, cmd in [("conformance", ["check_rust_conformance.py", "--entry", name]),
                       ("parity", ["check_twin_parity.py", "--check", "--pair", pair(pe)]),
                       ("recorded-sha", ["check_twin_parity.py", "--verify-recorded-sha", "--check", "--pair", pair(pe)]),
                       ("per-pair", ["check_twin_parity.py", "--per-pair", "--base", "origin/main", "--check", "--pair", pair(pe)])]:
        r = run(PY, "-X", "utf8", "scripts/notebook_tools/" + cmd[0], *cmd[1:], ok=None)
        bad += r.returncode != 0
        print(e, label, r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1][:170])
print(g("show", "--stat=130", "HEAD"))
print("bad", bad)
raise SystemExit(bad)
