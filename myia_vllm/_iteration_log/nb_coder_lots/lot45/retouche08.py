"""Retouche des commentaires de l'amorce Echelles-08 (aucun nom d'API Python) et des deux lignes-marqueurs :
dans l'amorce, un commentaire dit ou le carnet affiche la figure."""
import pathlib

P = pathlib.Path("./echelles08_template.csx")
t = P.read_text(encoding="utf-8")
E = [
    ("// `assert` de la source : silencieux quand la condition est vraie, exception portant le libellé sinon.",
     "// Contrôle : silencieux quand la condition est vraie, exception portant le libellé sinon."),
    ("// Formats de la source, en culture invariante : .Nf, .Ng, .0f…",
     "// Formatage invariant : même arrondi à l'affichage, point décimal quelle que soit la culture du fil."),
    ("// Formats scientifiques de la source, .Ne et +.Ne : exposant en minuscule, signé, sur deux chiffres.",
     "// Notation scientifique : exposant en minuscule, signé, sur deux chiffres ; « signe » force le « + » devant la mantisse."),
    ("// np.linspace(debut, fin, nombre) : pas (fin - debut) / (nombre - 1), points debut + i * pas, dernier point = fin.",
     "// Grille régulière : pas (fin - debut) / (nombre - 1), points debut + i * pas, dernier point = fin."),
    ("repère « axes fraction » de la source", "repère relatif au panneau, de 0 à 1"),
    ("// Figure 1 (900 x 450, comme la source), tracée à la main", "// Figure 1 (900 x 450), tracée à la main"),
    ("// Figure 2 (900 x 450, comme la source), tracée à la main", "// Figure 2 (900 x 450), tracée à la main"),
]
for old, new in E:
    n = t.count(old)
    assert n == 1, (n, old)
    t = t.replace(old, new)
P.write_text(t, encoding="utf-8", newline="\n")
print("template : %d retouches" % len(E))
for n, line in enumerate(t.split("\n"), 1):
    if line.strip().startswith("//") and any(w in line.lower() for w in ("source", "python", "numpy", "matplotlib", "np.", "plt.", "assert")):
        print("   L%d %s" % (n, line.strip()[:170]))
