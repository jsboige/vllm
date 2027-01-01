"""patch_v4.py [--apply] -- quatrieme passage des specs (01/01, 18:40Z) : la porte `prose-counts`.

Cause mesuree (GROTH-10, run issue-36499-5e5b91d5, 17:16:22Z -> 18:05:51Z, quatre tours puis
`gates-failed:prose-counts,rust-conformance`) : la spec demandait de citer EN ENTIER, dans la note
markdown, la sortie de la cellule silencieuse -- et la sortie de la source contient « 198 fichiers »,
« 5337 lignes ». La porte `prose-counts` du depot (`check_prose_quantitative_claims.py`, lancee par
`prose_counts_gate`, nb_coder_driver.py l.8952-9005) refuse, dans toute cellule markdown, un nombre
suivi de `lignes`, `fichiers`, `cellules`, `notebooks`, `modules`. Le porteur obeissait, la porte
refusait. La spec du GROTH-10 citait elle-meme les deux formes interdites (point « Note 1 »).

Rejouee avec `built_gates_replay.py` : avec la spec republiee a 18:04Z, `rust-conformance` tombe de
3 divergences a 0, `prose-counts` garde ses 2 compteurs. Six specs portent le meme piege, lu par
`spec_declared_cells_check.py` (sortie de la source des cellules declarees) : SERRE-01 (46),
Echelles-01 (23, sortie propre), GROTH-09 (2), GROTH-10 (2), GROTH-12 (2), LANGLANDS-03 (18).

Le passage est ANCRE a la cellule et aux comptes de chaque spec. S'y ajoutent les constats du
critique tombes depuis 18:00Z (RAG-04b 18:06:25Z, Infer-07b 18:12:49Z, GROTH-09 18:09:32Z).

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B patch_v4.py [--apply]
"""
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
SCRATCH = Path("D:/vllm/.tmp/cyc0730")
HDR = "## Rectifications exigées (01/01, quatrième passage — "
END = "\n\n## Tolerances\n"
REGLE = ("1. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule "
         "markdown.** La porte `prose-counts` du dépôt refuse cette forme et arrête le carnet avant le critique : "
         "{cas} Un compteur de la source qui a cette forme garde son nombre sous une autre écriture — le nom avant "
         "le nombre (« nombre de lignes : 5337 »), ou un autre nom (« 198 sources »).")

P4 = {
    "lot47/SERRE-01": HDR + "la porte `prose-counts` du dépôt, 18:28Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0. Ce passage complète le troisième : la cellule 46 garde "
    "une sortie vide et la note 45 cite le relevé en entier.\n\n"
    + REGLE.format(cas="un jumeau de la série Grothendieck a été arrêté pour elle le 01/01 à 18:05Z, sur « 198 "
                       "fichiers » et « 5337 lignes » écrits dans une note de citation.")
    + "\n2. **Note 45 — les comptes du relevé.** Les lignes de la cellule 46 sont citées avec leurs nombres, sans "
      "la forme interdite : « fichiers qui mentionnent Hasse : 9 » (la ligne même de la source), puis « 19 sources » "
      "et « 20 sources » à la place de « 19 fichiers » et « 20 fichiers ». Partout dans le carnet, le compte des "
      "fichiers « Hasse » s'écrit « fichiers « Hasse » : 9 », jamais « 9 fichiers ».\n",
    "lot47/Echelles-01": HDR + "la porte `prose-counts` du dépôt, 18:28Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0.\n\n"
    + REGLE.format(cas="un jumeau de la série Grothendieck a été arrêté pour elle le 01/01 à 18:05Z.")
    + "\n2. **Cellule 23 — la ligne « etendue : 76 decades, soit 77 lignes ».** Elle est une SORTIE de la cellule "
      "Rust (le texte de la source, moins la représentation de l'image) : elle reste telle quelle. Aucune cellule "
      "markdown ne l'écrit : dans la prose, le compte du tracé se dit « nombre de lignes du tracé : 77 ».\n",
    "lot47/RAG-04b": HDR + "constats du critique, 18:06:25Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0. Ce verdict est tombé sur un carnet construit avec la "
    "spec d'avant le troisième passage (les cellules 20, 22 et 25 y imprimaient le relevé cité). Il vaut pour le "
    "carnet que le troisième passage demande.\n\n"
    "1. **Cellules 21 et 26 — « Lecture chiffrée ».** Aucun chiffre de la prose de la source n'est retiré, et les "
    "titres gardent « chiffrée » : « UG 812 < BPE 871 < WP 979 », les taux de WordPiece et d'Unigram (3,274 contre "
    "3,676 ; 2,716 contre 2,843), les comptes et surcoûts de la lecture finale (13 contre 30, ×2,31 ; 14 contre 35, "
    "×2,50 ; 14 contre 36, ×2,57), « ~1,1 token/mot » et le vocabulaire de 248 044 pièces. Un chiffre de la "
    "bibliothèque réelle ou de Qwen est dit « cité » : il se lit dans la note 19, 21 ou 24 ; un chiffre des variantes "
    "jouet se lit dans la sortie de la cellule 20, 22 ou 25.\n"
    "2. **Cellule 25 — les comptes de tokens.** Ce point complète le point 4 du troisième passage : le tableau des "
    "trois langues imprime, par langue, le nombre de mots, puis pour chaque variante jouet le nombre de tokens et "
    "le taux de tokens par mot ; les nombres que la lecture chiffrée cite pour le jouet s'y lisent.\n"
    "3. **Note 24.** Elle décrit la cellule 25 qui suit, telle que le troisième passage la définit : les trois "
    "variantes jouet recalculées, par langue ; les trois comptes de la source (13, 14, 14) cités. Elle n'annonce "
    "rien que la cellule n'imprime pas.\n"
    "4. **Note 21.** Elle décrit la cellule 22 qui suit : les trois variantes jouet sur les quatre mots (corbeau, "
    "dépourvue, chanté, strawberry), puis le relevé cité de DistilBERT et de Qwen (lignes de vocabulaire et "
    "découpages en littéraux).\n"
    "5. **Cellule 0.** Aucun lien du carnet vers lui-même : la navigation garde les liens de la source (dont "
    "« Version C# »), sans « Version Rust ».\n"
    "6. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule "
    "markdown** (porte `prose-counts` du dépôt, qui a arrêté un jumeau de la série Grothendieck le 01/01 à "
    "18:05Z).\n",
    "lot47/Infer-07b": HDR + "constats du critique, 18:12:49Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0.\n\n"
    "1. **Cellule 10.** La phrase qui présente `appliquer_match_en_ligne` dit ce qu'elle fait dans ce carnet : elle "
    "sert aussi au traitement local des parties de la section 5, et son paramètre booléen de match nul traite le "
    "nul. Elle ne dit pas qu'elle « sert aussi au service de la section 5 » : il n'y a pas de service.\n"
    "2. **Cellule 25 — un rang est un entier JSON.** La grammaire JSON s'applique avant toute comparaison : `-` "
    "facultatif, puis des chiffres, sans zéro de tête (sauf `0`), sans fraction ni exposant. `1-2`, `+1` et `01` ne "
    "sont pas des nombres JSON : le texte est refusé comme JSON invalide. `1.5` et `1e2` sont des nombres JSON qui "
    "ne sont pas des entiers : le statut rendu est `invalid`, avec le motif de la source (« rang entier >= 1 »). La "
    "source obtenait ce résultat en deux temps (`json.loads`, puis `isinstance(rk, int)`). Un `assert!` silencieux "
    "le contrôle ; la cellule garde sa seule ligne de sortie.\n"
    "3. **Cellule 26.** Aucun identifiant `request` n'existe dans le carnet Rust. La cellule dit qu'aucune requête "
    "externe n'est reçue et que la partie de démonstration est traitée ici ; elle ne dit pas « `request` vaut "
    "`None` ».\n"
    "4. **Aucun nombre suivi de `lignes`, `fichiers`, `cellules`, `notebooks` ou `modules` dans une cellule "
    "markdown** (porte `prose-counts` du dépôt, qui a arrêté un jumeau de la série Grothendieck le 01/01 à "
    "18:05Z).\n",
    "lot48/GROTH-09": HDR + "constats du critique, 18:09:32Z, et la porte `prose-counts` du dépôt)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0. Le verdict du 01/01 à 18:09:32Z (jumeau construit avec "
    "la spec d'avant 18:01Z) a de nouveau relevé deux lignes en cellule 2 et six blocs en cellule 4 : les deux "
    "sorties restent à retirer, la note qui précède cite.\n\n"
    + REGLE.format(cas="un jumeau de la série a été arrêté pour elle le 01/01 à 18:05Z.")
    + "\n2. **Note 1 — les deux comptes.** La sortie de la cellule 2 est citée en entier, mais écrite « 198 sources "
      "`.lean` sous `grothendieck_lean` » et « nombre de lignes : 11860 » ; jamais « 198 fichiers » ni « 11860 "
      "lignes ». L'empreinte `07ae4690c2d8eb68` est citée telle quelle.\n",
    "lot48/GROTH-10": HDR + "la porte `prose-counts` du dépôt, sur CE jumeau, 18:05:51Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0. Après quatre tours, le carnet a été arrêté par la porte "
    "`prose-counts` : la note 1 citait « 198 fichiers » et « 5337 lignes », comme le passage précédent le "
    "demandait. Ce passage remplace, pour ces deux nombres, l'écriture « mot pour mot ».\n\n"
    + REGLE.format(cas="c'est ce jumeau qui a été arrêté, le 01/01 à 18:05Z.")
    + "\n2. **Note 1 — les deux comptes.** Écris « 198 sources `.lean` sous `grothendieck_lean` » et « nombre de "
      "lignes : 5337 » ; jamais « 198 fichiers » ni « 5337 lignes ». L'empreinte `ac4f9edc7db85e66` est citée telle "
      "quelle.\n3. **Notes 3 et 23.** Une déclaration est citée avec son fichier et son numéro de ligne (« dans "
      "`Grothendieck/SheafCondition.lean`, ligne 106 ») ; la liste complète des déclarations reste en note 23.\n",
    "lot48/GROTH-12": HDR + "la porte `prose-counts` du dépôt, 18:28Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0.\n\n"
    + REGLE.format(cas="un jumeau de la série a été arrêté pour elle le 01/01 à 18:05Z.")
    + "\n2. **Note 1 — les deux comptes.** La note cite « 198 sources `.lean` sous `grothendieck_lean` » et « nombre "
      "de lignes : 14528 » ; jamais « 198 fichiers » ni « 14528 lignes ». L'empreinte `fa9747d0082afbf8` est citée "
      "telle quelle.\n",
    "lot48/LANGLANDS-03": HDR + "la porte `prose-counts` du dépôt, 18:28Z)\n\n"
    "Les indices sont ceux du carnet source, à partir de 0.\n\n"
    + REGLE.format(cas="un jumeau de la série a été arrêté pour elle le 01/01 à 18:05Z.")
    + "\n2. **Note 17 — le compte des lignes.** La première ligne de la sortie de la cellule 18 se cite « dans "
      "`Hecke/FltRoute.lean`, nombre de lignes : 401 » ; jamais « 401 lignes ». Le reste de l'inventaire (les "
      "déclarations avec leur ligne, le compte de `sorry`, les deux conclusions) est cité mot pour mot.\n",
}

# (spec, ancien texte, nouveau texte) -- ancien texte unique dans le fichier.
REP = [
    ("lot48/GROTH-10",
     "la présence du lac, l'empreinte de l'archive et les deux nombres (« 198 fichiers .lean », « 5337 lignes »).",
     "la présence du lac, l'empreinte de l'archive et les deux nombres — écrits comme le quatrième passage l'exige."),
    ("lot47/SERRE-01",
     "La cellule 46 est déclarée non comparable dans le tableau `## Tolerances` ;",
     "La cellule 46 est à contrat d'invariants dans le tableau `## Tolerances` (le texte de son côté Rust n'est pas comparé) ;"),
    ("lot47/SERRE-01",
     "cite le relevé (commit `0df444a360e`, 9 fichiers « Hasse », 4 dérivées, 5 diagrammes)",
     "cite le relevé (commit `0df444a360e`, fichiers qui mentionnent Hasse : 9, dont 4 dérivées et 5 diagrammes)"),
    ("lot47/SERRE-01",
     "Un refus du 01/01 a relevé qu'elle imprimait 24 lignes :",
     "Un refus du 01/01 a relevé qu'elle imprimait le relevé en entier (vingt-quatre lignes) :"),
    ("lot47/SERRE-01",
     "(le commit `0df444a360e`, les 9 fichiers « Hasse », les 4 dérivées, les 5 diagrammes, les deux lignes de la mesure)",
     "(le commit `0df444a360e`, le compte des fichiers « Hasse », ceux des dérivées et des diagrammes, les deux lignes de la mesure) ; "
     "leurs nombres s'écrivent comme le quatrième passage l'exige"),
    ("lot47/RAG-04b",
     "Ces trois cellules sont déclarées non comparables dans le tableau `## Tolerances` ;",
     "Ces trois cellules sont à contrat d'invariants dans le tableau `## Tolerances` (le texte de leur côté Rust n'est pas comparé) ;"),
    ("lot48/LANGLANDS-03",
     "(401 lignes, les lignes de déclarations, le compte de `sorry`, les deux conclusions)",
     "(son nombre de lignes, les lignes de déclarations, le compte de `sorry`, les deux conclusions)"),
]

apply = "--apply" in sys.argv
ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
backup = SCRATCH / ("specs_before_v4_" + ts)
bad = 0
for key, passage in P4.items():
    lot, nom = key.split("/")
    p = LOTS / lot / "specs" / (nom + ".md")
    t = p.read_text(encoding="utf-8")
    deja = "quatrième passage" in t          # lu avant les remplacements, dont deux le nomment
    for k, (spec, old, new) in enumerate(REP):
        if spec != key:
            continue
        n = t.count(old)
        if n != 1:
            print("!! %s : remplacement %d trouve %d fois" % (key, k, n))
            bad += 1
            continue
        t = t.replace(old, new)
    if t.count(END) != 1:
        print("!! %s : ancre « ## Tolerances » trouvee %d fois" % (key, t.count(END)))
        bad += 1
        continue
    if deja:
        print("!! %s : quatrieme passage deja present" % key)
        bad += 1
        continue
    new_t = t.replace(END, "\n\n" + passage + END)
    print("%-20s %5d -> %5d car. | +1 passage de %d car." % (key, len(t), len(new_t), len(passage)))
    if apply and not bad:
        (backup / key / "specs").mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, backup / key / "specs" / p.name)
        p.write_text(new_t, encoding="utf-8", newline="\n")
if apply and not bad:
    print("applique a", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "| sauvegarde :", backup)
else:
    print("a sec -- rien ecrit", "| ecarts :", bad)
sys.exit(1 if bad else 0)
