"""csp08b_enum_check.py — l'énumération des 32 affectations atomiques du témoin (cellule 16),
affectation par affectation, sur les cellules FINALES du portage.

Côté Python : la source exécutée (cellules 2, 6, 10), puis sa cellule 16 avec un relevé ajouté dans
sa propre boucle (le nombre de triangles orientés violés par l'affectation, et ses six choix).
Côté Rust : les cell_NN.rs finales, la cellule 16 avec le même relevé ajouté dans sa boucle.
Compare les 32 relevés, ligne à ligne.

usage : python csp08b_enum_check.py <dossier de travail W>
"""
import contextlib, io, json, os, re, shutil, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
W = os.path.abspath(sys.argv[1])
SRC = os.path.join(W, "src", "CSP-08b-Spatial-RCC8-Python.ipynb")
CELLS = os.path.join(W, "csp08b")
OUT = os.path.join(W, "csp08b_enum")
PY = sys.executable


def sub_once(s, old, new, label):
    if s.count(old) != 1:
        raise SystemExit("%s : %d occurrence(s) de %r (attendu 1)" % (label, s.count(old), old))
    return s.replace(old, new)


# --- côté Python -----------------------------------------------------------------------------------
nb = json.load(open(SRC, encoding="utf-8"))
ns = {}
for i in (2, 6, 10):
    exec("".join(nb["cells"][i]["source"]), ns)
s16 = "".join(nb["cells"][16]["source"])
ancien = "        compatibles += 1\n"
releve = ('    print("LIGNE %s %d" % (",".join(choix), sum(atomique[a, c] not in TABLE[atomique[a, b], atomique[b, c]]'
          ' for a, b, c in permutations("1234", 3))))\n')
tampon = io.StringIO()
with contextlib.redirect_stdout(tampon):
    exec(sub_once(s16, ancien, ancien + releve, "cellule 16 Python"), ns)
py_lignes = [l for l in tampon.getvalue().split("\n") if l.startswith("LIGNE ")]

# --- côté Rust -------------------------------------------------------------------------------------
os.makedirs(OUT, exist_ok=True)
copie = 0
for n in sorted(os.listdir(CELLS)):
    if re.fullmatch(r"cell_\d+\.rs", n):
        shutil.copy2(os.path.join(CELLS, n), os.path.join(OUT, n))
        copie += 1
if not copie:
    raise SystemExit("aucun cell_NN.rs dans %s" % CELLS)
p16 = os.path.join(OUT, "cell_16.rs")
s = open(p16, encoding="utf-8").read()
ancien_rs = "        compatibles += 1;\n    }\n"
releve_rs = ("        compatibles += 1;\n    }\n"
             "    let violes = triplets(&sommets).iter().filter(|&&(a, b, c)| "
             "!table()[&(atomique[&(a, b)], atomique[&(b, c)])].contains(atomique[&(a, c)])).count();\n"
             '    println!("LIGNE {} {}", index.iter().enumerate().map(|(p, k)| domaines[p][*k])'
             '.collect::<Vec<_>>().join(","), violes);\n')
open(p16, "w", encoding="utf-8", newline="").write(sub_once(s, ancien_rs, releve_rs, "cellule 16 Rust"))

r = subprocess.run([PY, os.path.join(W, "rsrun.py"), "--src", SRC, "--cells", OUT,
                    "--out", os.path.join(OUT, "exec.ipynb"), "--cwd", OUT, "--tag", "CSP-08b-enum"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
open(os.path.join(OUT, "run.out"), "w", encoding="utf-8", newline="").write(r.stdout + r.stderr)
exe = json.load(open(os.path.join(OUT, "exec.ipynb"), encoding="utf-8"))
c16 = exe["cells"][16]
if c16["cell_type"] != "code":
    raise SystemExit("la cellule 16 du rejoué n'est pas du code")
rs_brut = "".join("".join(o.get("text", "")) for o in c16.get("outputs", []) if o.get("output_type") == "stream")
errs = [o for o in c16.get("outputs", []) if o.get("output_type") == "error"]
rs_lignes = [l for l in rs_brut.split("\n") if l.startswith("LIGNE ")]

open(os.path.join(OUT, "py_lignes.txt"), "w", encoding="utf-8", newline="").write("\n".join(py_lignes) + "\n")
open(os.path.join(OUT, "rs_lignes.txt"), "w", encoding="utf-8", newline="").write("\n".join(rs_lignes) + "\n")

# --- comparaison -----------------------------------------------------------------------------------
print("cellules recopiées : %d | erreurs de la cellule 16 Rust : %d" % (copie, len(errs)))
print("relevés Python : %d | relevés Rust : %d" % (len(py_lignes), len(rs_lignes)))
ecarts = [i for i, (x, y) in enumerate(zip(py_lignes, rs_lignes)) if x != y]
print("lignes différentes (rang) : %s" % ecarts)
for i in ecarts[:5]:
    print("  PYTHON | %s\n  RUST   | %s" % (py_lignes[i], rs_lignes[i]))
nuls = [l for l in py_lignes if l.endswith(" 0")]
print("affectations sans triangle violé (Python) : %d | violés min : %s" % (
    len(nuls), min(int(l.rsplit(" ", 1)[1]) for l in py_lignes) if py_lignes else None))
verdict = "IDENTIQUES" if (py_lignes == rs_lignes and len(py_lignes) == 32 and not errs) else "DIFFÉRENTS"
print("VERDICT : 32 relevés %s (ordre des affectations et compte des triangles violés)" % verdict)
open(os.path.join(OUT, "verdict.txt"), "w", encoding="utf-8", newline="").write(
    "relevés Python : %d | relevés Rust : %d | lignes différentes : %d | erreurs Rust : %d | %s\n"
    % (len(py_lignes), len(rs_lignes), len(ecarts), len(errs), verdict))
raise SystemExit(0 if verdict == "IDENTIQUES" else 1)
