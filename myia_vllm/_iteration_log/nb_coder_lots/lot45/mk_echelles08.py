"""Echelles-08 : construire l'amorce (une soumission dotnet-script), la variante de capture qui depose les deux figures,
comparer la sortie aux lignes de texte commitees de la source, et lire les deux figures avec l'organe du harnais.

usage : python -I -B mk_echelles08.py
Rapport : mk_echelles08.out
"""
import difflib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

WORK = pathlib.Path(".")
TAPIS = pathlib.Path("D:/Production/nbcoder/coursia-tapis")
HARNESS = pathlib.Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
SRC = TAPIS / "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-08-Temperature-Echelles-Thermiques-Python.ipynb"
DOTNET_SCRIPT = "C:/Users/MYIA/.dotnet/tools/dotnet-script.exe"
# Dans le gabarit, la ligne-commentaire dit ou le carnet affiche la figure ; l'amorce la retire, la capture la remplace.
DEPOSE = {
    "// Dans le carnet, la figure s'affiche ici : display(new PlotSvg(svg_boltzmann));": ('figure_10', 'svg_boltzmann'),
    "// Dans le carnet, la figure s'affiche ici : display(new PlotSvg(svg_ionisation));": ('figure_18', 'svg_ionisation'),
}


def run(csx, env_extra=None):
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ";C:/Program Files/dotnet;C:/Users/MYIA/.dotnet/tools"
    env.update(env_extra or {})
    return subprocess.run([DOTNET_SCRIPT, str(csx)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=str(WORK), env=env, timeout=900)


def lines(text):
    return [l for l in text.replace("\r\n", "\n").split("\n") if l.strip()]


def source_stream(nb):
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        for o in c.get("outputs") or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                out.append((i, lines("".join(t) if isinstance(t, list) else t)))
    return out


def main():
    R = []
    tpl = (WORK / "echelles08_template.csx").read_text(encoding="utf-8")
    for marker in DEPOSE:
        if tpl.count(marker) != 1:
            raise SystemExit("ligne %r trouvee %d fois" % (marker, tpl.count(marker)))
    amorce = WORK / "echelles08_amorce.csx"
    redacteur = WORK / "echelles08_amorce.redacteur.csx"
    if amorce.exists() and not redacteur.exists():
        redacteur.write_bytes(amorce.read_bytes())
        R.append("copie de preservation de l'amorce du redacteur : %s (%d car.)" % (redacteur.name, redacteur.stat().st_size))
    amorce.write_text("".join(l + "\n" for l in tpl.split("\n") if l.strip() not in DEPOSE), encoding="utf-8", newline="\n")
    R.append("amorce : %d lignes, %d car." % (len(amorce.read_text(encoding="utf-8").split("\n")) - 1, len(amorce.read_text(encoding="utf-8"))))
    cells = tpl.split("// --- cellule ")[1:]
    R.append("   blocs : " + ", ".join(b.split(" ---")[0] for b in cells))

    p = run(amorce)
    amorce.with_name("echelles08_amorce.out").write_text(p.stdout, encoding="utf-8", newline="\n")
    amorce.with_name("echelles08_amorce.err").write_text(p.stderr, encoding="utf-8", newline="\n")
    R.append("A. amorce sous dotnet-script : rc=%d | stdout %d car., %d lignes non vides | stderr %d car."
             % (p.returncode, len(p.stdout), len(lines(p.stdout)), len(p.stderr)))
    if p.stderr.strip():
        for l in p.stderr.strip().splitlines()[:12]:
            R.append("   stderr : " + l[:220])
    for bad in ("error CS", "warning CS", "Exception"):
        n = p.stderr.count(bad)
        if n:
            R.append("   '%s' dans stderr : %d" % (bad, n))

    # B. capture : meme code, plus le depot des deux figures
    figdir = WORK / "figures08"
    figdir.mkdir(exist_ok=True)
    cap = tpl
    for marker, (nom, var) in DEPOSE.items():
        cap = cap.replace(marker, 'File.WriteAllText(Path.Combine(Environment.GetEnvironmentVariable("ECH08_FIGURES"), "%s.svg"), %s);' % (nom, var))
    last_using = cap.rfind("using System.Text;")
    cap = cap[:last_using] + "using System.IO;\n" + cap[last_using:]
    capx = WORK / "echelles08_capture.csx"
    capx.write_text(cap, encoding="utf-8", newline="\n")
    q = run(capx, {"ECH08_FIGURES": str(figdir).replace("\\", "/")})
    capx.with_name("echelles08_capture.out").write_text(q.stdout, encoding="utf-8", newline="\n")
    capx.with_name("echelles08_capture.err").write_text(q.stderr, encoding="utf-8", newline="\n")
    R.append("B. capture : rc=%d | stdout identique a l'amorce : %s | stderr %d car."
             % (q.returncode, lines(q.stdout) == lines(p.stdout), len(q.stderr)))
    if q.stderr.strip():
        for l in q.stderr.strip().splitlines()[:8]:
            R.append("   stderr : " + l[:220])

    # C. sorties de la source contre l'amorce
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    src = source_stream(nb)
    src_lines = [l for _, ls in src for l in ls]
    am = lines(p.stdout)
    R.append("C. source : %d lignes de texte sur %d cellules de code %s | amorce : %d lignes"
             % (len(src_lines), len(src), [i for i, _ in src], len(am)))
    same = sum(1 for a, b in zip(am, src_lines) if a == b) if len(am) == len(src_lines) else None
    R.append("   lignes identiques position par position : %s sur %d" % (same, len(src_lines)))
    ndiff = 0
    for n, (a, b) in enumerate(zip(am, src_lines), 1):
        if a != b:
            ndiff += 1
            R.append("   L%d DIFFERE" % n)
            R.append("      source : %s" % b)
            R.append("      amorce : %s" % a)
            sm = difflib.SequenceMatcher(None, b, a)
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag != "equal":
                    R.append("      %s source[%d:%d]=%r amorce[%d:%d]=%r" % (tag, i1, i2, b[i1:i2], j1, j2, a[j1:j2]))
    R.append("   lignes differentes : %d" % ndiff)

    # D. figures par l'organe du harnais
    spec = importlib.util.spec_from_file_location("nb_coder_figures", HARNESS / "nb_coder_figures.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for marker, (nom, var) in DEPOSE.items():
        f = figdir / (nom + ".svg")
        if not f.is_file():
            R.append("D. !! figure absente : %s" % f.name)
            continue
        svg = f.read_text(encoding="utf-8")
        found = mod.svg_findings(svg, int(nom.split("_")[1]))
        charged = [x for x in found if x["rule"] in ("fond-peint-a-moitie", "forme-hors-cadre", "axes-sans-graduations")]
        texts = [t for t in svg.split("<text")[1:]]
        R.append("D. %s : %d car. | <polyline>=%d <line>=%d <circle>=%d <rect>=%d <path>=%d <text>=%d | constats de l'organe : %d (factures sur C# : %d)"
                 % (f.name, len(svg), svg.count("<polyline"), svg.count("<line"), svg.count("<circle"), svg.count("<rect"),
                    svg.count("<path"), len(texts), len(found), len(charged)))
        for x in found:
            R.append("   [%s, %s] %s" % (x["rule"], "bloquant" if x.get("blocking", True) else "consultatif", x["text"])[:300])
    (WORK / "mk_echelles08.out").write_text("\n".join(R) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(R))


if __name__ == "__main__":
    main()
