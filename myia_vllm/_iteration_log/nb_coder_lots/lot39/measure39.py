"""measure39.py : mesure les faits utiles de lot 39 sur origin/main (lecture seule du clone du tapis).
Sortie : pour chaque page, cellules de code, caracteres imprimes, figures, alea, formats de flottants,
et l'existence d'un jumeau Rust / C# dans l'arbre."""
import json, re, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")
REPO = "D:/Production/nbcoder/coursia-tapis"
NB = "MyIA.AI.Notebooks/"
PAGES = {
 "semantickernel00": NB + "GenAI/SemanticKernel/SemanticKernel-00-Environnement-Python.ipynb",
 "gametheory11g":    NB + "GameTheory/GameTheory-11g-Microstructure-Ordres-Informes-Python.ipynb",
 "langlands09":     NB + "SciencesCalcul/Mathematiques/Langlands/LANGLANDS-09-bsd-complete-varietes-abeliennes-Python.ipynb",
 "gol11":            NB + "SciencesCalcul/Informatique/Automata/GOL-11-Vie-dans-la-vie-Python.ipynb",
 "serre06":          NB + "SciencesCalcul/Mathematiques/Serre100/SERRE-06-bulles-minkowski-Python.ipynb",
}
def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
tree = git("ls-tree", "-r", "--name-only", "origin/main").splitlines()
treel = set(tree)
print("=== arbre origin/main :", len(tree), "fichiers")
for key, path in PAGES.items():
    base = path[:-len("-Python.ipynb")]
    rust = base + "-Rust.ipynb"
    cs = [t for t in tree if t.startswith(base) and t.endswith("-CSharp.ipynb")]
    print(f"[{key}] existe={path in treel} rust={rust in treel} csharp={cs}")
for key, path in PAGES.items():
    if path not in treel:
        print(f"### {key} ABSENT de origin/main"); continue
    raw = git("show", f"origin/main:{path}")
    nb = json.loads(raw)
    cells = nb["cells"]
    code_idx = [i for i, c in enumerate(cells) if c["cell_type"] == "code"]
    printed = 0
    lines = []
    figs = []
    for i, c in enumerate(cells):
        if c["cell_type"] != "code":
            continue
        for o in c.get("outputs", []):
            if o.get("output_type") == "stream":
                t = o.get("text", "")
                t = t if isinstance(t, list) else [t]
                for x in t:
                    printed += len(x)
                    lines.append((i, x.rstrip("\n")))
            if o.get("output_type") in ("display_data", "execute_result"):
                if "image/png" in (o.get("data") or {}):
                    figs.append(i)
    src = "\n".join("".join(c["source"]) for c in cells if c["cell_type"] == "code")
    rng = sorted(set(re.findall(r"(numpy\.random\.\w+|np\.random\.\w+|random\.Random|default_rng)", src)))
    prints = sorted(set(re.findall(r"print\(", src)))
    formats = sorted(set(re.findall(r"\.\d+[fge]\b", src)))
    has_imports_ok = "imports OK" in raw or "Imports OK" in raw
    print(f"\n### {key}  ({path})")
    print(f"  cellules={len(cells)} code={len(code_idx)} idx={code_idx}")
    print(f"  caracteres imprimes={printed}  lignes stdout={len(lines)}")
    print(f"  figures (cellules)={figs}  'imports OK'={has_imports_ok}")
    print(f"  alea={rng}  formats={formats}")
    for i, ln in lines:
        print(f"   c{i}: {ln}")
