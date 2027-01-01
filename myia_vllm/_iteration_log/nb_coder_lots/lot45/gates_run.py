"""Portes du harnais (etape 3) jouees en local, en lecture seule, sur un jumeau C# rejoue — les memes fonctions que
le harnais epingle, importees sans ecrire d'octet dans l'arbre epingle (-B).

usage : python -I -B gates_run.py <source-Python.ipynb> <jumeau-CSharp.exec.ipynb> <spec.md> <rel du jumeau> <sortie.json>
Le depot sert de reference aux gardes du depot (liens, prose) et a l'organe des affirmations.
"""
import importlib.util
import json
import os
import pathlib
import sys

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
HARNESS = pathlib.Path("D:/Production/nbcoder/harness-b348f6f3/servers/sk-agent/harness/nb_coder")
REPO = pathlib.Path("D:/CoursIA")


def load(name):
    spec = importlib.util.spec_from_file_location(name, HARNESS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    src, built, spec_path, rel, out_path = (pathlib.Path(a) if n < 2 or n == 4 else a for n, a in enumerate(sys.argv[1:6]))
    spec_body = pathlib.Path(spec_path).read_text(encoding="utf-8")
    drv = load("nb_coder_driver")
    scratch = pathlib.Path("./gates_scratch")
    scratch.mkdir(exist_ok=True)
    canon = (json.loads((REPO / "MyIA.AI.Notebooks/SciencesCalcul/Physique/Echelles/Echelles-06-Analyse-Dimensionnelle-CSharp.ipynb")
                        .read_text(encoding="utf-8")).get("metadata", {}).get("language_info") or {}).get("version")
    gates = drv.run_gates(src, built, create_mode=True, canon_version=canon, repo=REPO, rel=rel, scratch=scratch,
                          spec_body=spec_body, kernel_name=".net-csharp")
    mesurees, non_mesurees = drv.split_gates(gates)
    echec = [g["gate"] for g in gates if not g.get("ok")]
    print("portes : %d | passees et mesurees : %d | passees sans mesure : %s | en echec : %s"
          % (len(gates), len(mesurees), non_mesurees, echec))
    print("source %s | jumeau %s" % (src.name, built.name))
    print("spec : %d car. | « svg » dans la spec (figure-lost facturee) : %s" % (len(spec_body), bool(drv.SPEC_ASKS_SVG_RE.search(spec_body))))
    print("canon language_info.version : %s" % canon)
    for g in gates:
        d = g.get("detail") or {}
        mesure = d.get("measured")
        extra = {k: v for k, v in d.items() if k not in ("findings",) and not isinstance(v, (list, dict)) or k in ("cells", "hits")}
        print("%-22s ok=%-5s %s %s" % (g["gate"], g["ok"], "" if mesure is None else "[mesure=%s]" % mesure, json.dumps(extra, ensure_ascii=False)[:230]))
        for f in (d.get("findings") or [])[:6]:
            print("      - cellule %s : %s" % (f.get("cell"), str(f.get("text"))[:260]))
        for h in (d.get("hits") or [])[:6]:
            print("      - %s" % json.dumps(h, ensure_ascii=False)[:260])
        for h in (d.get("inherited") or [])[:6]:
            print("      (herite) %s" % str(h)[:200])
    print("bloquantes en echec : %d | consultatives en echec : %d"
          % (sum(1 for g in gates if not g.get("ok") and g.get("blocking", True)),
             sum(1 for g in gates if not g.get("ok") and not g.get("blocking", True))))
    pathlib.Path(out_path).write_text(json.dumps(gates, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
