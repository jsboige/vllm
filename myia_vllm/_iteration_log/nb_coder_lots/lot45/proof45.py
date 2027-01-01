"""Relecture de la lane des specs du lot 43 — chaque chiffre est remesure ici, aucun n'est repris des redacteurs.

Usage : python -I proof43.py <tag> [<tag> ...]
Pour chaque page : relance l'amorce, compare sa sortie a celle capturee par le redacteur et aux sorties commitées
de la source, verifie l'en-tete et la structure de la spec, les formes interdites, le pied de spec contre git.
Rapport : proof_<tag>.out
"""
import difflib
import json
import os
import pathlib
import re
import subprocess
import sys

TAPIS = pathlib.Path("D:/Production/nbcoder/coursia-tapis")
WORK = pathlib.Path(".")
DOTNET_SCRIPT = pathlib.Path("C:/Users/MYIA/.dotnet/tools/dotnet-script.exe")
LOT = "#36404"
PAGES = {
    "analyse16": ("ANALYSE-16", "ANALYSE-16-Krzyz-Coefficient-Conjecture", "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Analyse/"),
    "echelles08": ("Echelles-08", "Echelles-08-Temperature-Echelles-Thermiques", "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/"),
    "verif10": ("VERIF-10", "VERIF-10-Conjecture-De-Vaught", "MyIA.AI.Notebooks/SciencesCalcul/Informatique/Verification/"),
}
NUM = re.compile(r"-?\d+(?:\.\d+)?(?:/\d+)?(?:[eE][+-]?\d+)?")
SECTIONS = ["## Objet", "## Cellules à porter", "## Amorce du spécifieur", "## Acceptation"]


def norm(text):
    return text.replace("\r\n", "\n").split("\n")


def nonempty(lines):
    return [l for l in lines if l.strip()]


def nums(line):
    return sorted(NUM.findall(line.replace(",", ".")))


def git(*a):
    return subprocess.run(["git", "-C", str(TAPIS), *a], capture_output=True, text=True).stdout.strip()


def source_outputs(nb):
    """Lignes de sortie commitées, cellule par cellule."""
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        parts = []
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                parts.append("".join(t) if isinstance(t, list) else t)
            elif o.get("output_type") in ("execute_result", "display_data"):
                v = (o.get("data") or {}).get("text/plain")
                if v is not None:
                    parts.append("".join(v) if isinstance(v, list) else v)
        # Les sorties d'une cellule se lisent une par ligne ; la representation textuelle d'une figure (<Figure ...>)
        # n'est pas une ligne de texte : elle est comptée a part, jamais comparée.
        out.append((i, [l for l in nonempty(norm("\n".join(parts))) if not l.startswith("<Figure")]))
    return out


def proof(tag):
    TAG, base, d = PAGES[tag]
    R = []
    src_rel = d + base + "-Python.ipynb"
    SRC = TAPIS / src_rel
    SPEC = WORK / ("spec_%s.md" % tag)
    bas = low_cs = WORK / ("%s_amorce.csx" % tag)          # nom donne par les redacteurs du lot 43 (tag minuscule)
    if not low_cs.exists():
        bas = WORK / ("%s_amorce.csx" % TAG)               # nom de la reserve (TAG majuscule)
    CSX = bas
    OUT = WORK / (bas.name[:-4] + ".out")
    R.append("=" * 96)
    R.append("%s | %s" % (TAG, src_rel))
    if not (SPEC.exists() and CSX.exists() and OUT.exists()):
        R.append("  ABSENT : spec=%s csx=%s out=%s" % (SPEC.exists(), CSX.exists(), OUT.exists()))
        return "\n".join(R)
    nb = json.loads(SRC.read_text(encoding="utf-8", errors="replace"))
    cells = nb["cells"]
    code_idx = [i for i, c in enumerate(cells) if c["cell_type"] == "code"]

    # A. relance de l'amorce
    env = dict(os.environ)
    env["PATH"] = env.get("PATH", "") + ";C:/Program Files/dotnet;C:/Users/MYIA/.dotnet/tools"
    p = subprocess.run([str(DOTNET_SCRIPT), str(CSX)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(WORK), env=env, timeout=600)
    rerun = WORK / (bas.name[:-4] + ".rerun.out")
    rerun.write_text(p.stdout, encoding="utf-8", newline="\n")
    (WORK / (bas.name[:-4] + ".rerun.err")).write_text(p.stderr, encoding="utf-8", newline="\n")
    R.append("A. relance : rc=%d | stdout=%d car. | stderr=%d car." % (p.returncode, len(p.stdout), len(p.stderr)))
    # preuve42.py comparait une liste de lignes a une liste de CARACTERES (norm oublie) : toujours faux ; corrige ici.
    cap_lines = nonempty(norm(OUT.read_text(encoding="utf-8")))
    same_as_captured = nonempty(norm(p.stdout)) == cap_lines
    R.append("   identique a la sortie capturee par le redacteur (lignes non vides) : %s | capture %d, relance %d"
             % (same_as_captured, len(cap_lines), len(nonempty(norm(p.stdout)))))
    if not same_as_captured:
        for x, y in zip(nonempty(norm(p.stdout)), cap_lines):
            if x != y:
                R.append("      premiere difference : relance=%r | capture=%r" % (x[:110], y[:110]))
                break
    if p.stderr.strip():
        R.append("   stderr (debut) : %s" % p.stderr.strip().splitlines()[0][:160])
    for bad in ("CS8632", "error CS", "Exception", "Unhandled"):
        if bad in p.stdout or bad in p.stderr:
            R.append("   !! '%s' present dans la sortie ou stderr" % bad)

    # B. sorties de la source contre la sortie relancee
    src_cells = source_outputs(nb)
    src_lines = [l for _, ls in src_cells for l in ls]
    n_figs = sum(1 for c in cells if c["cell_type"] == "code" for o in c.get("outputs", []) or []
                 if o.get("output_type") in ("execute_result", "display_data") and any(k.startswith("image/") for k in (o.get("data") or {})))
    am_lines = nonempty(norm(p.stdout))
    j = 0
    matched = []
    unmatched = []
    for l in src_lines:
        k = next((x for x in range(j, len(am_lines)) if am_lines[x] == l), None)
        if k is None:
            unmatched.append(l)
        else:
            matched.append(l)
            j = k + 1
    R.append("B. sorties de la source : %d lignes non vides | retrouvees mot pour mot dans l'amorce : %d | differentes : %d"
             % (len(src_lines), len(matched), len(unmatched)))
    R.append("   figures affichees par la source (images, hors comparaison de texte) : %d" % n_figs)
    used = [l for l in am_lines]
    same_numbers = layout_only = other = 0
    details = []
    for l in unmatched:
        best, ratio = None, 0.0
        for a in am_lines:
            r = difflib.SequenceMatcher(None, l, a).ratio()
            if r > ratio:
                best, ratio = a, r
        if best is not None and nums(l) and nums(l) == nums(best):
            same_numbers += 1
            kind = "MEMES NOMBRES"
        elif best is not None and re.sub(r"[\s\[\]\(\)\{\}',\"]", "", l) == re.sub(r"[\s\[\]\(\)\{\}',\"]", "", best):
            layout_only += 1
            kind = "MISE EN PAGE SEULE"
        else:
            other += 1
            kind = "A LIRE"
        details.append("   [%s r=%.2f] source : %s" % (kind, ratio, l[:150]))
        details.append("              amorce : %s" % ((best or "<aucune>")[:150]))
        if kind == "A LIRE":
            details.append("              nombres source=%s | amorce=%s" % (nums(l)[:12], nums(best or "")[:12]))
    R.append("   parmi les differentes : memes nombres=%d | mise en page seule=%d | a lire=%d" % (same_numbers, layout_only, other))
    R.extend(details[:120])
    R.append("   lignes imprimees par l'amorce et absentes de la source : %d" % len([a for a in am_lines if a not in set(src_lines)]))

    # C. la spec
    spec = SPEC.read_text(encoding="utf-8")
    sl = spec.split("\n")
    cible = d + base + "-CSharp.ipynb"
    title = ""
    for c in cells:
        if c["cell_type"] == "markdown" and "".join(c.get("source", [])).lstrip().startswith("# "):
            title = "".join(c.get("source", [])).strip().splitlines()[0][2:].strip()
            break
    expected = [
        "[SPEC-DRAFT] %s : portage C# (jumeau `.net-csharp`, BCL seule)" % base,
        "",
        "Cible : `%s`" % cible,
        "",
        None,
        "Grain: MED/notebook-dotnet -- lane myia-ai-01:vllm -- prev: MED/notebook-dotnet #35362",
        "",
        "Parent : %s" % LOT,
    ]
    R.append("C. spec : %d car. | en-tete :" % len(spec))
    ok_head = True
    for n, exp in enumerate(expected):
        got = sl[n] if n < len(sl) else "<manquante>"
        if exp is None:
            good = got.startswith("Spec portage C# -- %s — " % base) and got.endswith("(lot C# · vllm n°45)")
            R.append("   l%d %s : %s" % (n + 1, "OK" if good else "DIVERGENCE", got[:170]))
            R.append("      titre de la source : %s" % title[:150])
            ok_head = ok_head and good
        else:
            good = got == exp
            ok_head = ok_head and good
            R.append("   l%d %s : %s" % (n + 1, "OK" if good else "DIVERGENCE", got[:170] if not good else ""))
    for s in SECTIONS:
        if s not in spec:
            ok_head = False
            R.append("   !! section absente : %s" % s)
    rows = re.findall(r"^\| (\d+) \|", spec, re.M)
    missing_rows = [i for i in code_idx if str(i) not in rows]
    R.append("   cellules de code de la source : %s | sans ligne dans 'Cellules a porter' : %s" % (code_idx, missing_rows or "aucune"))
    missing_spec = [l for l in src_lines if l not in spec]
    R.append("   lignes de sortie de la source absentes de la spec (mot pour mot) : %d sur %d" % (len(missing_spec), len(src_lines)))
    for l in missing_spec[:12]:
        R.append("      %s" % l[:150])
    if "Sortie observée" not in spec:
        R.append("   !! pas de bloc « Sortie observée »")
    blocks = re.findall(r"```[^\n]*\n(.*?)```", spec, re.S)
    out_block = [b for b in blocks if nonempty(norm(b)) and nonempty(norm(b))[0] in am_lines]
    in_spec = nonempty(norm("\n".join(blocks)))
    cov = [a for a in am_lines if a in in_spec]
    R.append("   lignes de l'amorce retrounees dans un bloc de la spec : %d sur %d" % (len(cov), len(am_lines)))
    for pat, label in [(r"\bForme[A-ZÉ]\w+", "fonction Forme*"), (r"\bFormes\.", "classe Formes"), (r"`True`/`False`", "True/False comme forme a imprimer"),
                       (r"#r ", "#r"), (r"NuGet", "NuGet (a lire : interdit ou cite comme interdit ?)")]:
        hits = sorted(set(re.findall(pat, spec)))
        if hits:
            R.append("   motif %-34s : %d formes -> %s" % (label, len(hits), hits[:6]))
    R.append("   « seconde route » / Exige mentionnes : Exige=%d, seconde route=%d, tolérance=%d"
             % (len(re.findall(r"\bExige\b", spec)), len(re.findall(r"seconde route", spec, re.I)), len(re.findall(r"tolérance", spec, re.I))))

    # D. pied de spec contre git
    hexes = re.findall(r"`([0-9a-f]{40})`", spec[-1500:])
    if len(hexes) >= 3:
        blob, commit, tree = hexes[0], hexes[1], hexes[2]
        intro = git("log", "--diff-filter=A", "--format=%H", "-1", "--", src_rel)
        R.append("D. pied de spec : blob %s | commit d'introduction %s | arbre %s"
                 % ("OK" if git("rev-parse", "HEAD:" + src_rel) == blob else "FAUX",
                    "OK" if intro == commit else "FAUX (%s attendu)" % intro[:12],
                    "OK" if git("rev-parse", commit + "^{tree}") == tree else "FAUX (%s attendu)" % git("rev-parse", commit + "^{tree}")[:12]))
    else:
        R.append("D. pied de spec :moins de trois empreintes de 40 caracteres (%d)" % len(hexes))
    bad = []
    for n, line in enumerate(sl, 1):
        for ch in line:
            if ord(ch) > 127 and ch not in "—·’‘«»…éèêàâçîôûùüÉÈÀÇÎÔÛÜøØæÆß×÷≤≥≠±°∀∃∑∏∫√πℚ𝔽–→←↔≈≡∨∧¬⊂⊆∈∉ℕℤℝℂ∞∝∼≃≅⌊⌋⌈⌉ᵀ²³⁰¹⁴⁵⁶⁷⁸⁹ⁿℵ₀₁₂₃₄":
                bad.append((n, ch))
                break
    R.append("   caracteres non ASCII hors liste : %d %s" % (len(bad), bad[:6]))

    # E. amorce (statique)
    csx = CSX.read_text(encoding="utf-8", errors="replace")
    cl = norm(csx)
    comments = [l for l in cl if l.strip().startswith("//")]
    R.append("E. amorce : %d lignes | TODO etudiant=%d (source TODO=%d) | Exige=%d | return null=%d"
             % (len(cl), csx.count("TODO etudiant"), sum("".join(c.get("source", [])).count("TODO") for c in cells if c["cell_type"] == "code"),
                csx.count("Exige"), len(re.findall(r"return\s+null\s*;", csx))))
    R.append("   culture : DefaultThreadCurrentCulture=%d | InvariantCulture=%d | #nullable enable=%d | #r=%d"
             % (csx.count("DefaultThreadCurrentCulture"), csx.count("InvariantCulture"), csx.count("#nullable enable"), len(re.findall(r"^\s*#r\b", csx, re.M))))
    py = [(n, l.strip()[:130]) for n, l in enumerate(cl, 1) if l.strip().startswith("//")
          and re.search(r"\bNone\b|\bdef \b|\bprint\(|\bdict\(|\brange\(|\bTrue\b|\bFalse\b|\brepr\b|\bself\b|\bf\"|\blambda\b", l)]
    R.append("   commentaires C# citant du Python : %d" % len(py))
    for n, l in py[:14]:
        R.append("      L%d %s" % (n, l))
    forms = sorted(set(re.findall(r"\b(?:Forme[A-ZÉ]\w+|Formes\.\w+)", csx)))
    if forms:
        R.append("   !! utilitaires de forme Python dans l'amorce : %s" % forms[:10])
    lit = [(n, l.strip()[:120]) for n, l in enumerate(cl, 1) if re.search(r'"(True|False|None)"', l)]
    R.append("   litteraux \"True\"/\"False\"/\"None\" : %d %s" % (len(lit), lit[:4]))
    nullable = [n for n, l in enumerate(cl, 1) if re.search(r"[\]\w)>]\?\s+[\w(]", l) and not l.strip().startswith("//") and "?.?" not in l]
    R.append("   lignes annotant un type avec '?' : %d %s" % (len(nullable), nullable[:10]))
    rnd = [n for n, l in enumerate(cl, 1) if re.search(r"\bRandom\b|Random\.Shared|Guid\.NewGuid|DateTime\.(Now|UtcToday)|Stopwatch|File\.|Directory\.|HttpClient|WebRequest|Thread\.Sleep", l)]
    R.append("   appels interdits (alea, horloge, disque, reseau) : %d %s" % (len(rnd), rnd[:8]))
    R.append("F. regles du lot 42 : Debug.Assert=%d | commentaires // Exige=%d | throw=%d"
             % (len(re.findall(r"Debug\.Assert\b", csx)), len([l for l in cl if l.strip().startswith("//") and "Exige" in l]),
                len(re.findall(r"\bthrow\b", csx))))
    if re.search(r"Debug\.Assert\b", csx):
        R.append("   !! Debug.Assert : inactif sous dotnet-script (DEBUG non defini)")
    exige = [(n, l.strip()[:110]) for n, l in enumerate(cl, 1) if l.strip().startswith("//") and "Exige" in l]
    for n, l in exige[:40]:
        R.append("      Exige L%d %s" % (n, l))
    lits = [(n, l.strip()[:120]) for n, l in enumerate(cl, 1)
            if not l.strip().startswith("//") and re.search(r"(==|!=)\s*\d+\s*[)&|;]", l)]
    R.append("   comparaisons a un entier litteral (a lire : constante copiee ?) : %d" % len(lits))
    for n, l in lits[:40]:
        R.append("      L%d %s" % (n, l))
    return "\n".join(R)


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        text = proof(tag)
        (WORK / ("proof45_%s.out" % tag)).write_text(text + "\n", encoding="utf-8", newline="\n")
        print(text)
