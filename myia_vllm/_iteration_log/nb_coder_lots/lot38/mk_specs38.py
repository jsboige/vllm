"""mk_specs38.py : writes the generator's specs file for Rust lot n°38 (five pages), then the generator is run on it."""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot38_3012")
PARENT = 35822
NB = "MyIA.AI.Notebooks/SciencesCalcul/"
PAGES = [
    dict(file="complexity03q", base="Informatique/Complexity/Complexity-03q-Strassen-Dualite-Conique-Tripode",
         short="Complexity-03q Strassen dualite conique tripode", folder="Informatique/Complexity",
         objet="Jumeau Rust `std` du carnet Complexity-03q (Strassen, dualité conique et trépied) : le calcul matriciel de Strassen "
               "rejoué en Rust standard, la dualité conique et la lecture du trépied. Le portage compare chaque valeur imprimée à celle "
               "du jumeau Python, sans bibliothèque tierce."),
    dict(file="informationtheory04", base="Informatique/InformationTheory/InformationTheory-04-Codes-Correcteurs-Modernes",
         short="InformationTheory-04 codes correcteurs modernes", folder="Informatique/InformationTheory",
         objet="Jumeau Rust `std` du carnet InformationTheory-04 (codes correcteurs modernes) : encodage, syndromes et décodage "
               "repris en Rust standard, chaque valeur imprimée comparée à celle du jumeau Python."),
    dict(file="gol08", base="Informatique/Automata/GOL-08-Loi-II-Translateur-Life",
         short="GOL-08 loi II traducteur Life", folder="Informatique/Automata",
         objet="Jumeau Rust `std` du carnet GOL-08 (loi II, traducteur Life) : les règles de réécriture et le traducteur vers Life "
               "portés en Rust standard, la trace imprimée comparée à celle du jumeau Python."),
    dict(file="serre05", base="Mathematiques/Serre100/SERRE-05-table-de-caracteres",
         short="SERRE-05 table de caracteres", folder="Mathematiques/Serre100",
         objet="Jumeau Rust `std` du carnet SERRE-05 (table de caractères) : les tables de caractères et de produits scalaires en "
               "arithmétique exacte (rationnels), la figure du carnet reprise en SVG écrit par le carnet. Les valeurs imprimées sont "
               "des rationnels exacts, comparés numériquement et non par leur représentation Python."),
    dict(file="echelles09", base="Physique/Echelles/Echelles-09-Horizons-Cosmologiques",
         short="Echelles-09 horizons cosmologiques", folder="Physique/Echelles",
         objet="Jumeau Rust `std` du carnet Echelles-09 (horizons cosmologiques) : les échelles de temps et de distance de l'univers, "
               "l'intégrale de Simpson rejouée en Rust standard. Les valeurs sont des flottants : la comparaison porte sur la valeur, "
               "avec la tolérance déclarée dans la table « Tolerances »."),
]
specs = []
for p in PAGES:
    src = NB + p["base"] + "-Python.ipynb"
    tgt = NB + p["base"] + "-Rust.ipynb"
    specs.append({
        "file": p["file"],
        "title": f"Spec portage Rust -- {p['short']} (lot Rust std · vllm n°38)",
        "grain": f"portage-rust/{p['folder']} -- lane myia-ai-01:vllm",
        "parent": PARENT,
        "source": src,
        "target": tgt,
        "lang": "rust",
        "objet": p["objet"],
        "allow_no_csharp": True,
        "notes": [
            "Jumeau C# absent de `origin/main` pour cette page : le refus du générateur est levé par `allow_no_csharp` (le carnet "
            "n'a jamais eu de jumeau C# ; il n'y a donc pas de référence d'idiomes à reprendre, la prose et les sorties viennent de la "
            "source seule).",
        ],
    })
(ROOT / "specs38.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8")
print("specs38.json: entries", len(specs))
