"""mk_specs39.py : writes the generator's specs file for Rust lot n°39 (five pages), then the generator is run on it.
Every page was read before it was fed (30/12 06:10-06:20Z, by the lane and by a sub-agent) : the objects below
quote what the page prints, not what its title suggests."""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot39_3012")
PARENT = 99999            # replaced by the lot issue at publication (pubx.py)
NB = "MyIA.AI.Notebooks/"
PAGES = [
    dict(file="semantickernel00", base="GenAI/SemanticKernel/SemanticKernel-00-Environnement",
         short="SemanticKernel-00 environnement et contrat de cles", folder="GenAI/SemanticKernel",
         objet="Jumeau Rust du carnet SemanticKernel-00 (environnement et contrat de cles) : le dictionnaire "
               "`CONTRATS` (quatre familles de variables, la declaration d'ordre conservee), la fonction qui "
               "nomme les variables absentes ou vides d'une configuration, l'exemple a valeurs fictives et le "
               "cas d'exercice. La page n'importe rien, ne lit aucune variable d'environnement, ne trace "
               "aucune figure et ne tire aucun hasard (mesure) ; ses trois lignes imprimees se comparent a "
               "l'octet pres, listes Python comprises."),
    dict(file="gametheory11g", base="GameTheory/GameTheory-11g-Microstructure-Ordres-Informes",
         short="GameTheory-11g microstructure ordres informes", folder="GameTheory",
         objet="Jumeau Rust du carnet GameTheory-11g (microstructure : ordres informes ou bruites) : la table "
               "des quotes conditionnelles (Bayes sur une valeur a deux etats), les trois regimes d'information "
               "et la simulation Monte-Carlo de 100 000 ordres par regime et par graine, avec son erreur-type "
               "et son intervalle a 95 %. Les tirages de la source (MT19937 de CPython) sont rejoues tirage pour "
               "tirage par la crate locale `myia_nb` ; les trois cellules d'exercice restent des gabarits."),
    dict(file="langlands09", base="SciencesCalcul/Mathematiques/Langlands/LANGLANDS-09-bsd-complete-varietes-abeliennes",
         short="LANGLANDS-09 BSD et varietes abeliennes", folder="SciencesCalcul/Mathematiques/Langlands",
         objet="Jumeau Rust du carnet LANGLANDS-09 (conjecture BSD et varietes abeliennes) : les coefficients "
               "`a_p` des courbes 11a1 et 37a1, les valeurs L et L' par les formules de Mellin (somme "
               "compensee, `exp`, `log`, `sqrt`), les points de borne d'un cas limite et les series de Dirichlet "
               "contre les produits d'Euler. La page ne tire aucun hasard, ne trace aucune figure et ne lit "
               "rien : les valeurs sont comparees sur leur valeur, a leur dernier chiffre pres."),
    dict(file="gol11", base="SciencesCalcul/Informatique/Automata/GOL-11-Vie-dans-la-vie",
         short="GOL-11 vie dans la vie", folder="SciencesCalcul/Informatique/Automata",
         objet="Jumeau Rust du carnet GOL-11 (vie dans la vie) : le moteur B3/S23 sur grille booleenne, les "
               "trois figures d'attracteur (block, blinker, planeur) qui servent d'oracle, le semis aleatoire "
               "a 12 % sur 120x120 suivi sur 300 generations, la persistance mesuree jusqu'a 1200 generations "
               "et la reproductibilite des trajectoires. Les tirages de la source (PCG64 de NumPy) sont rejoues "
               "tirage pour tirage par la crate locale `myia_nb` ; les deux figures sont rejouees en SVG ecrit "
               "par le carnet."),
    dict(file="serre06", base="SciencesCalcul/Mathematiques/Serre100/SERRE-06-bulles-minkowski",
         short="SERRE-06 bulles de Minkowski", folder="SciencesCalcul/Mathematiques/Serre100",
         objet="Jumeau Rust du carnet SERRE-06 (bulles diaboliques de Minkowski) : les densites d'empilement "
               "carre, hexagonal et cubique a faces centrees, le theoreme de Minkowski verifie sur sa borne "
               "stricte, la preuve de Fermat par Minkowski executee sur les 29 premiers p = 1 mod 4, et le "
               "tableau des dimensions hautes (E8, Leech) avec l'ecart a la borne de Minkowski-Hlawka. La page "
               "ne tire aucun hasard ; les deux figures (empilement 2D, maille FCC en 3D) sont rejouees en SVG "
               "ecrit par le carnet ; les trois cellules d'exercice restent des gabarits."),
]
specs = []
for p in PAGES:
    src = NB + p["base"] + "-Python.ipynb"
    tgt = NB + p["base"] + "-Rust.ipynb"
    specs.append({
        "file": p["file"],
        "title": f"Spec portage Rust -- {p['short']} (lot Rust vllm n°39)",
        "grain": f"portage-rust/{p['folder']} -- lane myia-ai-01:vllm",
        "parent": PARENT,
        "source": src,
        "target": tgt,
        "lang": "rust",
        "objet": p["objet"],
        "allow_no_csharp": True,
        "notes": [
            "Jumeau C# absent de `origin/main` pour cette page : le refus du generateur est leve par "
            "`allow_no_csharp` (le carnet n'a jamais eu de jumeau C# ; il n'y a donc pas de reference "
            "d'idiomes a reprendre, la prose et les sorties viennent de la source seule).",
            "Registre des jumeaux Rust (regle du coordinateur du 30/12) : la PR de livraison cree la fiche de "
            "paire qui declare ce carnet par la cle `rust:` -- `python scripts/notebook_tools/rust_twin_registry.py "
            "write --rust <chemin du carnet> --note \"<phrase mesuree>\"` ; la phrase `known_differences` est "
            "mesuree dans les deux carnets, jamais un gabarit. Sans fiche, la garde est rouge.",
        ],
    })
(ROOT / "specs39.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1), encoding="utf-8")
print("specs39.json: entries", len(specs))
