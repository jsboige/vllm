"""twin_siblings.py — les jumeaux déjà présents d'un carnet, toutes variantes de suffixe.

Pourquoi (mesuré le 02/01/2027 sur `origin/main` de jsboige/CoursIA) : la sélection d'un lot C# cherchait
le jumeau d'un même nom ; `GameTheory-04l-Complexite-PPAD-Python.ipynb` n'a pas de
`GameTheory-04l-Complexite-PPAD-CSharp.ipynb`, mais `main` porte
`GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp.ipynb` (fusionné le 28/12 par #35154 et #35215).
Le portage a donc été proposé et publié en double. Sur `main` : 857 carnets `*-CSharp.ipynb`, dont
**18 `*-From-Scratch-CSharp.ipynb`** et 4 `*-from-scratch-CSharp.ipynb` — 22 occurrences hors du nom exact.

Ce script liste, pour un nom de base, tous les jumeaux déjà présents (variantes de suffixe comprises) et
dit si un jumeau C# existe déjà : à passer en garde AVANT de proposer un portage C#.

Lecture seule : une seule commande `git ls-tree`, aucun checkout, aucun jeton.

Usage :
    python -X utf8 twin_siblings.py --stem GameTheory-04l-Complexite-PPAD
    python -X utf8 twin_siblings.py --stems-file cibles.txt [--json]
    python -X utf8 twin_siblings.py --stems-file cibles.txt   # exit 1 si un jumeau C# existe deja
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CLONE_DEFAUT = "D:/Production/nbcoder/coursia-tapis"
REF_DEFAUT = "origin/main"
# Un jumeau : le nom de base suivi de segments alphanumeriques, puis le marqueur de langage.
# La casse du marqueur est ignoree (-CSharp / -Csharp), pas celle du nom de base.
MARQUEURS = {"csharp": re.compile(r"-CSharp\.ipynb$", re.IGNORECASE),
             "rust": re.compile(r"-Rust\.ipynb$", re.IGNORECASE),
             "python": re.compile(r"-Python\.ipynb$", re.IGNORECASE)}


def freres(noms: list[str], base: str) -> dict[str, list[str]]:
    """Jumeaux de `base` presents dans `noms`, par langage.

    Le nom de base doit preceder le marqueur de langage ; les segments intermediaires sont libres
    (`-From-Scratch`, `-from-scratch`, `-01-Introduction`…).
    """
    trouves: dict[str, list[str]] = {}
    for chemin in noms:
        nom = chemin.rsplit("/", 1)[-1]
        for langage, motif in MARQUEURS.items():
            m = motif.search(nom)
            if not m:
                continue
            sans_langage = nom[: m.start()]
            # le nom de base doit preceder les segments de suffixe
            if sans_langage == base or sans_langage.startswith(base + "-"):
                trouves.setdefault(langage, []).append(chemin)
    return trouves


def ls_tree(clone: str, ref: str) -> list[str]:
    r = subprocess.run(["git", "-C", clone, "ls-tree", "-r", "--name-only", ref],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"ls-tree a echoue sur {clone} @{ref} : {(r.stderr or r.stdout)[:300]}")
    return [l for l in r.stdout.splitlines() if l.endswith(".ipynb")]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clone", default=CLONE_DEFAUT)
    ap.add_argument("--ref", default=REF_DEFAUT)
    ap.add_argument("--stem", action="append", default=[], help="nom de base d'un carnet (sans extension)")
    ap.add_argument("--stems-file", help="fichier texte : un nom de base par ligne")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    bases = list(args.stem)
    if args.stems_file:
        bases += [l.strip() for l in Path(args.stems_file).read_text(encoding="utf-8").splitlines() if l.strip()]
    if not bases:
        ap.error("au moins un --stem ou --stems-file")

    noms = ls_tree(args.clone, args.ref)
    rapport, deja_csharp = [], []
    for base in bases:
        f = freres(noms, base)
        rapport.append({"stem": base,
                        "csharp": sorted(f.get("csharp", [])),
                        "rust": sorted(f.get("rust", [])),
                        "python": sorted(f.get("python", []))})
        if f.get("csharp"):
            deja_csharp.append(base)

    if args.json:
        print(json.dumps({"ref": args.ref, "rapport": rapport, "deja_csharp": deja_csharp},
                         ensure_ascii=False, indent=2))
    else:
        print(f"arbre {args.ref} : {len(noms)} carnets")
        for r in rapport:
            print(f"  {r['stem']}")
            for langage in ("python", "rust", "csharp"):
                for n in r[langage]:
                    print(f"     {langage:6} {n}")
            if not r["csharp"]:
                print("     -> aucun jumeau C# : un portage C# est admissible")
            else:
                print("     -> jumeau C# DEJA PRESENT : ne pas proposer de portage C#")
        print(f"{len(deja_csharp)} base(s) avec un jumeau C# deja present")
    return 1 if deja_csharp else 0


if __name__ == "__main__":
    sys.exit(main())
