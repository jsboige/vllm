"""ctrl.py — le contrôle du coordinateur, exécuté : changer une entrée du carnet Python ET du
portage, vérifier que les deux sorties bougent de la même façon (lot Rust n°46).

usage :
  python ctrl.py --src <Source-Python.ipynb> --rustcells <dossier cell_<idx>.rs>
                 --patch "<idx>:<ancien>::<nouveau>" --rustsub "<fichier.rs>:<ancien>::<nouveau>"
                 --out <dossier> [--tag <nom>]

Étapes : (1) la source Python est rejouée avec l'entrée changée (noyau python3) ;
(2) le portage Rust est rejoué avec la même entrée changée (noyau rust, noyau neuf, copie du
dossier avec la substitution) ; (3) cellule par cellule : la sortie bouge-t-elle par rapport à
la sortie commitée, des deux côtés, et les deux sorties changées sont-elles identiques.
"""
import argparse, json, os, re, shutil, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))


def text(outputs):
    out = []
    for o in outputs:
        t = o.get("output_type")
        if t == "stream":
            if o.get("name") != "stderr":
                out.append("".join(o.get("text", "")))
        elif t in ("display_data", "execute_result"):
            d = o.get("data", {})
            if "text/plain" in d:
                s = "".join(d["text/plain"])
                out.append(s if s.endswith("\n") else s + "\n")
        elif t == "error":
            out.append("<ERREUR %s: %s>\n" % (o.get("ename"), o.get("evalue")))
    return "".join(out)


def sub_once(s, old, new, label):
    if s.count(old) != 1:
        raise SystemExit("%s : %d occurrence(s) de %r (attendu 1)" % (label, s.count(old), old[:70]))
    return s.replace(old, new)


ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--rustcells", required=True)
ap.add_argument("--patch", required=True)
ap.add_argument("--rustsub", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--tag", default="")
a = ap.parse_args()
out_abs = os.path.abspath(a.out)
for nom, chemin in (("--rustcells", a.rustcells), ("dossier de la source", os.path.dirname(a.src))):
    racine = os.path.abspath(chemin)
    if out_abs == racine or out_abs.startswith(racine.rstrip(os.sep) + os.sep):
        raise SystemExit("--out %s est DANS %s %s : la copie se recopierait elle-même" % (out_abs, nom, racine))
os.makedirs(a.out, exist_ok=True)
idx_s, rest = a.patch.split(":", 1)
py_old, py_new = rest.split("::", 1)
rs_file, rest = a.rustsub.split(":", 1)
rs_old, rs_new = rest.split("::", 1)

src = json.load(open(a.src, encoding="utf-8"))
committed = {i: text(c.get("outputs", [])) for i, c in enumerate(src["cells"]) if c["cell_type"] == "code"}

r = subprocess.run([sys.executable, os.path.join(HERE, "pyrun.py"), "--src", a.src, "--out", os.path.join(a.out, "py_changed.txt"),
                    "--json", os.path.join(a.out, "py_changed.json"), "--patch", a.patch],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
print("[python] rc=%s | %s" % (r.returncode, (r.stdout.strip().split("\n") or [""])[-1][:200]))
# sorties brutes du rejoué Python : la même fonction `text` que côté Rust, comparaison exacte
py_ch = {int(k): text(v) for k, v in json.load(open(os.path.join(a.out, "py_changed.json"), encoding="utf-8")).items()}

cells = os.path.join(a.out, "cells")
os.makedirs(cells, exist_ok=True)   # seuls les cell_NN.rs sont recopiés : jamais un dossier entier
copied = 0
for n in sorted(os.listdir(a.rustcells)):
    if re.fullmatch(r"cell_\d+\.rs", n):
        shutil.copy2(os.path.join(a.rustcells, n), os.path.join(cells, n))
        copied += 1
if not copied:
    raise SystemExit("aucun cell_NN.rs dans %s" % a.rustcells)
p = os.path.join(cells, rs_file)
s = open(p, encoding="utf-8").read()
open(p, "w", encoding="utf-8", newline="").write(sub_once(s, rs_old, rs_new, rs_file))

r = subprocess.run([sys.executable, os.path.join(HERE, "rsrun.py"), "--src", a.src, "--cells", cells,
                    "--out", os.path.join(a.out, "exec.ipynb"), "--cwd", a.out, "--tag", a.tag or "ctrl"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
open(os.path.join(a.out, "rs_changed.out"), "w", encoding="utf-8", newline="").write(r.stdout + r.stderr)
print("[rust]   rc=%s | %s" % (r.returncode, [l for l in r.stdout.split("\n") if l.startswith("TOTAL")][-1:] or r.stdout[-300:]))
exe = json.load(open(os.path.join(a.out, "exec.ipynb"), encoding="utf-8"))
rs_ch = {i: text(c.get("outputs", [])) for i, c in enumerate(exe["cells"]) if c["cell_type"] == "code"}

print("\n=== CONTRÔLE %s : entrée changée %s -> %s (cellule %s) ===" % (a.tag, py_old[:40], py_new[:40], idx_s))
ok, bad = 0, 0
lines = []
for i in sorted(committed):
    pm = py_ch.get(i, "").rstrip("\n") != committed[i].rstrip("\n")
    rm = rs_ch.get(i, "").rstrip("\n") != committed[i].rstrip("\n")
    same = py_ch.get(i) == rs_ch.get(i)
    ported = os.path.exists(os.path.join(cells, "cell_%d.rs" % i))
    verdict = "NON PORTÉ" if not ported else ("identiques" if same else "DIFFÉRENTS")
    ok += bool(ported and same and pm == rm)
    bad += bool(ported and not (same and pm == rm))
    lines.append("| %d | %s | %s | %s | %d / %d car. |" % (i, "bouge" if pm else "immobile", "bouge" if rm else "immobile", verdict,
                                                           len(py_ch.get(i, "")), len(rs_ch.get(i, ""))))
    if ported and not same:
        for x, y in zip(py_ch.get(i, "").split("\n"), rs_ch.get(i, "").split("\n")):
            if x != y:
                print("   cellule %d, première ligne différente :\n     PYTHON | %s\n     RUST   | %s" % (i, x[:200], y[:200]))
                break
print("| Cellule | Python | Rust | Sorties changées, Python contre Rust |")
print("|---|---|---|---|")
print("\n".join(lines))
moved_py = [i for i in sorted(committed) if py_ch.get(i, "").rstrip("\n") != committed[i].rstrip("\n")]
print("\nCELLULES QUI BOUGENT des deux côtés : %s | accord du mouvement et des sorties : %d / %d cellules portées"
      % (moved_py, ok, ok + bad))
for i in moved_py[:3]:
    print("--- cellule %d changée (Python) ---\n%s" % (i, py_ch[i][:900]))
open(os.path.join(a.out, "verdict.txt"), "w", encoding="utf-8", newline="").write(
    "\n".join(lines) + "\naccord : %d / %d\n" % (ok, ok + bad))
raise SystemExit(1 if bad else 0)
