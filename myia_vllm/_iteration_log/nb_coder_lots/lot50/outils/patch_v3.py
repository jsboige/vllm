"""patch_v3.py [--apply] -- third passage of the lot 47 specs (and LANGLANDS-03) : each clause the
critic measured as contradicted is REPLACED by one imperative per cell ; the « sortie vide, à
l'identique de la cellule source » wording (a silence cannot be identical to a cell that prints)
is corrected in six specs ; RAG-04 cell 40 gets the contract the critic asks (section (1) only) ;
Echelles-01 cell 23 gets its row (the 35-char image representation the source prints). Every
replacement must match EXACTLY once, else nothing is written for that file. Dry run by default.
"""
import re
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
KEEP = Path("D:/vllm/.tmp/cyc0730/specs_before_v3_" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
apply = "--apply" in sys.argv
FORBID = re.compile(r"sorties?\s+python|python\s+cellule|jumeau\s+python", re.I)
TOL = "## Tolerances"

OLD_GROTH = ("  destiné à être affiché. Sa sortie doit être **vide, à l'identique** de la cellule source dont elle\n"
             "  reprend la place — zéro caractère, pas une ligne de plus.\n")
NEW_GROTH = ("  destiné à être affiché. Sa sortie doit être **vide** — zéro caractère, pas une ligne de plus —\n"
             "  alors que la cellule source affiche des données : ces données sont citées dans la note qui précède.\n")
OLD_49 = ("  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide, à l'identique** de la\n"
          "  cellule source dont elle reprend la place — zéro caractère, pas une ligne de plus.\n")
NEW_49 = ("  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide** — zéro caractère, pas une ligne\n"
          "  de plus — alors que la cellule source affiche des données : elles sont citées dans la note qui précède.\n")
OLD_50 = ("  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide, à l'identique** de la\n"
          "  cellule source dont elle reprend la place — ici la place de la vérification par base\n"
          "  de Gröbner, que le jumeau Rust ne fait pas.\n")
NEW_50 = ("  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide** — zéro caractère, pas une ligne\n"
          "  de plus — alors que la cellule source affiche des données : ici la place de la vérification par\n"
          "  base de Gröbner, que le jumeau Rust ne fait pas ; ces données sont citées dans la note qui précède.\n")

SILENCE_INTRO = ("Les indices sont ceux du carnet source, à partir de 0. La cellule est déclarée sans côté Rust dans "
                 "le tableau `## Tolerances` : la porte de conformité n'exige pas son texte. Le silence est la règle, "
                 "l'affichage est le refus.\n")

SECTIONS = {
    "lot48/LANGLANDS-03": ("## Rectifications exigées (01/01 — constat du critique, 16:36:05Z)\n\n" + SILENCE_INTRO + """
1. **Cellule 18 — sortie VIDE.** La cellule 18 ne contient aucune instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`, ni `format!` destiné à être affiché. Sa sortie est vide — zéro caractère. Un refus du 01/01 a relevé qu'elle imprimait l'inventaire complet de `Hecke/FltRoute.lean` (401 lignes, les lignes de déclarations, le compte de `sorry`, les deux conclusions) : ces lignes sont retirées et ne reviennent pas.
2. **Cellule 17 (note) — l'inventaire cité en entier.** La note markdown qui précède la cellule 18 cite, mot pour mot, les lignes que la source affiche dans cette cellule (le nombre de lignes, les déclarations avec leur fichier, le compte de `sorry`, les deux conclusions), marquées comme données citées, non relues ici.
3. **Aucune prose du carnet n'affirme une lecture du dépôt ou du lac.** Le carnet Rust ne lit ni l'un ni l'autre : il cite.
"""),
    "lot47/SERRE-01": ("## Rectifications exigées (01/01, troisième passage — constat du critique, 16:36:57Z)\n\n" + SILENCE_INTRO + """
Ce passage REMPLACE les points 4 et 5 du premier passage : « Toutes les lignes de la source sont imprimées à l'identique » et « un relevé cité, affiché tel quel » n'ont plus cours. Tout le reste des deux passages précédents reste exigé.

1. **Cellule 46 — sortie VIDE.** La cellule 46 ne contient aucune instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`. Sa sortie est vide — zéro caractère. Un refus du 01/01 a relevé qu'elle imprimait 24 lignes : ces lignes sont retirées et ne reviennent pas. Aucune constante de la sortie de la source n'entre dans une cellule de code.
2. **Cellule 45 (note) — le relevé cité en entier.** La note markdown qui précède la cellule 46 cite, mot pour mot, les lignes que la source affiche dans cette cellule (le commit `0df444a360e`, les 9 fichiers « Hasse », les 4 dérivées, les 5 diagrammes, les deux lignes de la mesure), dites comme citées du jumeau Python et non mesurées ici.
3. **Cellule 47 (note) — lecture du résultat.** La note dit que le relevé est cité dans la note précédente et que la cellule 46 n'a pas de sortie ; elle n'affirme ni clone « présent sur la machine », ni mesure.
4. **Aucune prose du carnet n'affirme une lecture du disque.**
"""),
    "lot47/RAG-04": ("## Rectifications exigées (01/01, troisième passage — constats du critique, 16:22:07Z)\n\n" + """
Les indices sont ceux du carnet source, à partir de 0. Ce passage complète les deux précédents et tranche entre eux : sur la cellule 40, c'est lui qui fait foi.

1. **Cellule 40 — la seule section « (1) Estimation au papier ».** Le jumeau Rust imprime cette seule section, calculée par son BPE jouet. La section « (2) Mesure » est OMISE : aucune ligne « (2) Mesure », « Qwen 1397 », « 6 chunks », « 1.397 tokens/mot » n'est imprimée ; ses valeurs sont citées dans la note markdown qui précède la cellule, comme données du jumeau Python. La cellule est déclarée sans côté Rust dans le tableau `## Tolerances` : son texte n'est pas comparé à celui de la source.
2. **Cellule 40 — le contrôle du document n'est pas circulaire.** `DOC` est construit avec `WORDS.iter().cycle().take(1000)` : un contrôle qui compare `DOC.len()` à cette même expression, ou `DOC` au même itérateur, ne prouve rien. Vérifie la longueur par une autre voie (le quotient et le reste de la division de 1000 par `WORDS.len()`) et contrôle le préfixe répété par un recomptage.
3. **Cellule 17 — la seconde voie est une autre voie.** Au moins une valeur de la courbe est recalculée SANS appeler `avg_tokens_per_word` : un comptage direct des symboles du BPE sur un sous-ensemble, ou une relation fermée vérifiable. Un recalcul par la fonction même qui a produit `curve` est circulaire : refusé.
4. **Cellule 32 — énoncé et indices en Rust.** Les appels sont écrits avec la syntaxe et les signatures EFFECTIVES du carnet (`train_bpe(&WORDS, 18)` ; un `HashSet` là où la source écrit `set(...)`) ; aucune syntaxe Python.
5. **Cellule 37 — énoncé et indices en Rust, bibliothèque standard seule.** `mot.upper()`, `unicodedata.normalize('NFD', mot)`, `unicodedata.combining(c)`, `qwen.decode(qwen.encode(x))` sont des appels Python : les trois formes et la procédure de suppression des accents sont reformulées avec ce que le carnet Rust définit lui-même (une table des lettres accentuées du corpus, une fonction de normalisation écrite ici), sans aucun nom d'API Python.
6. **Cellule 42 — indices valables pour le livrable.** Aucun découpage de liste à la Python : en Rust, une tranche bornée (`&tokens[i..(i + TAILLE).min(tokens.len())]`). Dans le livrable, `tok_bpe` est un NOMBRE de tokens (compté par le BPE jouet) et `tok_qwen` le relevé cité : l'exercice travaille sur les listes de tokens que le carnet Rust produit réellement (celles du BPE jouet), jamais sur une liste de tokens Qwen, qui n'existe pas ici.
"""),
    "lot47/RAG-04b": ("## Rectifications exigées (01/01, troisième passage — constats du critique, 17:47:56Z)\n\n" + """
Les indices sont ceux du carnet source, à partir de 0. Ce passage REMPLACE le point 1 du premier passage : les colonnes et lignes de la bibliothèque réelle ne sont PAS reprises dans les sorties, et « sorties identiques à la source, ligne à ligne » n'a plus cours pour les cellules 20, 22 et 25. Il confirme le second passage et le précise cellule par cellule.

1. **Aucune donnée de la bibliothèque réelle n'est IMPRIMÉE par une cellule de code.** Ni colonne ni compteur « lib WP », « lib UG » ; ni pièce ni identifiant de DistilBERT ou de Qwen. Ces données vivent dans les notes markdown qui précèdent les cellules (19, 21 et 24), citées du jumeau Python et dites telles. Imprimer une constante recopiée de la sortie de la source est un refus.
2. **Cellule 20.** Le jumeau Rust imprime ce que donnent ses trois variantes jouet : l'en-tête, les colonnes « jouet BPE », « jouet WP », « jouet UG », puis le tableau des trois variantes jouet (nom, vocabulaire, tokens, tokens par mot). Les colonnes et les lignes « lib … » sont absentes.
3. **Cellule 22.** Le jumeau Rust imprime ce que donnent ses trois variantes jouet sur les quatre mots de la source (corbeau, dépourvue, chanté, strawberry). Les lignes « DistilBERT : … », « Qwen : … » et la colonne des identifiants Qwen sont absentes ; leurs valeurs sont dans la note 21.
4. **Cellule 25.** Le jumeau Rust imprime le tableau des trois langues recalculé pour ses trois variantes jouet : par langue, le nombre de mots et le taux de tokens par mot de chaque variante jouet. La colonne « Qwen réel » et le surcoût qui en dépend sont absents ; les trois comptes de la source (13, 14, 14) sont cités dans la note 24.
5. **Cellule 33 (énoncé) et son indice.** L'objectif est formulé pour les variantes jouet, jamais « pour le Qwen réel ». L'indice fait vérifier qu'un mot est une pièce ENTIÈRE du tokenizer jouet : l'encodage du mot vaut exactement la liste d'une pièce (par exemple `["Schnabel"]`), et non la seule présence du mot comme moitié d'une fusion.
6. **Cellule 11 — largeur des champs.** La source écrit `f"{piece!r:<10}usage {c}"` : la pièce est calée à gauche sur 10 caractères, donc 7 espaces avant « usage » pour une pièce de 3 caractères comme `'r'`. En Rust : `println!("  {:<10}usage {}", format!("'{}'", piece), c)` — largeur 10, pas 11. Compte les espaces de chaque ligne sur la sortie stockée de la source ; une ligne qui diffère d'un espace est un refus.
7. **Cellules 18 et 27 (figures) — commentaires.** Le commentaire de chaque cellule décrit ce qu'elle produit : un SVG écrit à la main, publié par `EVCXR_BEGIN_CONTENT image/svg+xml`. Il ne dit plus « output PNG committé, C.2 ». L'annexe des empreintes est calculée sur une exécution réelle du carnet : elle n'annonce aucune empreinte identique que le code ne produit pas.
"""),
    "lot47/Echelles-01": ("## Rectifications exigées (01/01, troisième passage — constat du critique, 17:50:26Z)\n\n" + """
Les indices sont ceux du carnet source, à partir de 0. Ce passage REMPLACE le point 1 du premier passage (« rends les deux textes égaux ») : les deux textes ne peuvent pas être égaux, pour une raison mesurée.

1. **Cellule 23 — l'écart qui reste n'est pas une faute du port.** La source affiche son image avec `display(Image(...))` : sa sortie TEXTE contient donc la représentation `<IPython.core.display.Image object>` (35 caractères), collée sans saut de ligne devant la dernière ligne « Figure produite : … ». Le jumeau Rust publie un SVG, pas une image PNG : cette représentation n'existe pas dans son carnet. Ne l'imprime jamais.
2. **Cellule 23 — tout le reste est identique, au caractère près.** L'en-tête, la légende, une ligne par décade, l'indentation des lignes de continuation (la largeur de l'en-tête de colonne de la source, jamais un caractère de moins) et la dernière ligne « Figure produite : 64 fiches, 18 positions symboliques. » suivie de son saut de ligne, sans ligne ajoutée. Compare ta sortie à la sortie stockée de la source : le seul écart est la représentation de 35 caractères. Puis un seul bloc `EVCXR_BEGIN_CONTENT image/svg+xml` publie le SVG de l'axe. Les positions sont calculées, jamais recopiées.
"""),
    "lot47/Infer-07b": ("## Rectifications exigées (01/01 — constats du critique, 17:44:48Z et 17:55:16Z)\n\n" + """
Les indices sont ceux du carnet source, à partir de 0.

1. **Aucune prose de service.** Le carnet Rust n'offre ni service web, ni point d'accès REST, ni lanceur Jupyter Kernel Gateway, ni mécanisme de requête : il n'en parle pas comme d'une capacité. Dans les cellules 0, 24, 26, 27, 29 et 30, toute phrase qui promet un service, un point d'accès, un port servi ou un lancement est réécrite. Le titre de la cellule 0 promet le traitement local de requêtes JSON, sans service web. Là où la source décrit un port local servi par un Kernel Gateway, le jumeau dit qu'il appelle la même fonction directement, sans service.
2. **Cellule 6 — `erf` juste sur tout le domaine où le carnet l'emploie.** Une série de Taylor arrêtée à 100 termes est fausse à partir de 1,5 environ (les termes cessent de décroître avant d'être négligeables). Écris une approximation dont l'erreur est inférieure à 1e-12 sur `[0, 6]` (par exemple : série pour `x < 1`, fraction continue pour `erfc` au-delà) et contrôle-la par une propriété vraie, jamais par une valeur recopiée : `erf(x) + erfc(x) = 1` à 1e-12 près sur un balayage régulier, et croissance de `erf`.
3. **Cellule 25 — des rangs vraiment non bornés.** La source accepte des rangs entiers de taille arbitraire. `i128` borne à 2^127 − 1, et un rang plus grand se perd aujourd'hui en flottant puis est rejeté. Conserve le rang exact sous une forme non bornée en bibliothèque standard seule (une chaîne de chiffres, comparée sans perte), et convertis-le en flottant au moment du calcul, comme le fait la source ; l'annonce « quelle que soit leur grandeur » doit être vraie.
"""),
}

# --- Tolerances rows (whole line, located by the first column) -------------------------------
RAG04_40 = ("| 40 | section « (2) Mesure » : chunks d'un document tokenise par le vrai tokenizer Qwen "
            "| cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas le tokenizer Qwen "
            "| invariants, pas le commité : le jumeau Rust imprime la seule section « (1) Estimation au papier », "
            "calculée par son BPE jouet ; la section « (2) Mesure » est omise et ses valeurs sont citées dans "
            "la note markdown qui précède la cellule |")
ECH_23 = ("| 23 | texte de la cellule de l'axe (figure) : la source affiche une image, dont la représentation "
          "`<IPython.core.display.Image object>` précède la dernière ligne "
          "| cellule à contrat d'invariants côté Rust : le jumeau Rust publie un SVG, pas une image "
          "| invariants, pas le commité : la sortie texte du jumeau Rust est celle de la source MOINS la "
          "représentation de l'image (35 caractères) ; toutes les autres lignes sont identiques, au caractère près |")
for row in (RAG04_40, ECH_23):
    assert not FORBID.search(row), row

REPLACE = {
    "lot48/GROTH-09": [(OLD_GROTH, NEW_GROTH)],
    "lot48/GROTH-10": [(OLD_GROTH, NEW_GROTH)],
    "lot48/GROTH-12": [(OLD_GROTH, NEW_GROTH)],
    "lot49/Droit-03": [(OLD_49, NEW_49)],
    "lot49/Geometry-04": [(OLD_49, NEW_49)],
    "lot50/Geometry-03": [(OLD_50, NEW_50)],
}
ROWS = {"lot47/RAG-04": [("40", RAG04_40, "replace")], "lot47/Echelles-01": [("23", ECH_23, "append")]}


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def tol_span(lines: list[str]) -> tuple[int, int]:
    start = next(i for i, ln in enumerate(lines) if ln.strip().startswith("## Toler"))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start, end


bad = 0
for key in sorted(set(REPLACE) | set(SECTIONS) | set(ROWS)):
    path = LOTS / key.split("/")[0] / "specs" / f"{key.split('/')[1]}.md"
    text = path.read_text(encoding="utf-8")
    notes = []
    for old, new in REPLACE.get(key, []):
        n = text.count(old)
        if n != 1:
            print(f"STOP {key} : formulation « vide, à l'identique » trouvée {n} fois")
            bad += 1
        else:
            text = text.replace(old, new)
            notes.append("formulation du silence corrigee")
    lines = text.split("\n")
    start, end = tol_span(lines)
    for cells, row, how in ROWS.get(key, []):
        hits = [i for i in range(start, end) if lines[i].strip().startswith("|") and split_row(lines[i])[0] == cells]
        if how == "replace":
            if len(hits) != 1:
                print(f"STOP {key} : ligne {cells} trouvée {len(hits)} fois")
                bad += 1
                continue
            lines[hits[0]] = row
        else:
            if hits:
                print(f"STOP {key} : la cellule {cells} a déjà une ligne")
                bad += 1
                continue
            last = max(i for i in range(start, end) if lines[i].strip().startswith("|"))
            lines.insert(last + 1, row)
        notes.append(f"ligne Tolerances cellule {cells} : {how}")
    if key in SECTIONS:
        sec = SECTIONS[key]
        head = sec.splitlines()[0]
        if head in text:
            print(f"STOP {key} : la section existe déjà")
            bad += 1
        else:
            lines = "\n".join(lines).split("\n")
            start, end = tol_span(lines)
            lines[start:start] = sec.splitlines() + [""]
            notes.append("section ajoutee : " + head)
    if bad:
        continue
    out = "\n".join(lines)
    if "\n\n\n" in out:
        out = re.sub(r"\n{3,}", "\n\n", out)
    print(f"OK {key} : {' ; '.join(notes)} -> {KEEP.name if apply else '(essai a sec)'}")
    if apply:
        keep = KEEP / key.split("/")[0] / f"{key.split('/')[1]}.md"
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, keep)
        path.write_text(out, encoding="utf-8", newline="\n")
print("apply" if apply else "dry", "| ecarts =", bad)
sys.exit(1 if bad else 0)
