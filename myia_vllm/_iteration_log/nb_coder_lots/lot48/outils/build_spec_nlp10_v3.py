"""build_spec_nlp10_v3.py — republie la spec NLP-10 avec le temoin `linfa-bayes` 0.9.0.

Point de depart : le dernier [SPEC-DRAFT] publie pour la cible (commentaire 8285596275
du 01/01 16:29:48Z, tel que relu sur l'issue #36499). Le pilote prend la DERNIERE spec
d'une cible : c'est donc celle-ci qui fera foi au prochain passage.

Ce que change la revue du coordinateur (01/01 01:33Z) : le temoin de la cellule 12
doit etre une VRAIE bibliotheque — la crate `linfa-bayes` 0.9.0 (`MultinomialNb`) —
et non une reimplantation Rust qui se compare a elle-meme. Les exigences du 01/01 qui
interdisaient de presenter une reimplantation comme un temoin exterieur restent
entieres : la note nomme la crate APPELEE, jamais `sklearn`.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

SRC = Path(r"D:/vllm/.tmp/cyc17/spec_nlp10_last.md")
OUT = Path(r"D:/vllm/.tmp/cyc17/spec_nlp10_v3.md")

SECTION = """## Rectifications exigées (02/01 — revue du coordinateur : le témoin doit être une vraie bibliothèque)

Ces exigences s'ajoutent à celles du 01/01 (section précédente) et les remplacent là où elles se contredisent : le point 1 du 01/01 interdisait de présenter une réimplémentation comme un témoin extérieur ; le témoin est désormais une CRATE réellement appelée. L'interdiction de nommer `sklearn` reste entière.

1. **Cellule 12 — le témoin est la crate `linfa-bayes` 0.9.0, appelée pour de vrai.** La cellule 12 de la source confronte la machine from scratch à `CountVectorizer` + `MultinomialNB` de scikit-learn. Le jumeau Rust appelle `linfa-bayes` 0.9.0 : `linfa_bayes::MultinomialNb::params().alpha(1.0).fit(&dataset)?` puis `predict` (traits `linfa::traits::{Fit, Predict}`), sur une matrice de compte DENSE (`ndarray` à deux dimensions : une ligne par document, une colonne par mot du vocabulaire) et un vecteur d'étiquettes. AUCUNE réimplémentation de `MultinomialNB` : la cellule APPELLE la crate, et le dit. Dépendances crates.io : `linfa_bayes = "0.9.0"`, `linfa = "0.9.0"`, `ndarray = "0.16"` (la crate tire `ndarray-stats` et `thiserror`) — aucune autre.
2. **Le témoin porte le même rôle que `CountVectorizer` + `MultinomialNB` dans la source.** MÊME split (24 documents de train, 8 de test), MÊME tokenisation (minuscules, suites de lettres — `[a-z]+`), MÊME vocabulaire (les 118 mots du train, triés), MÊME lissage (`alpha = 1.0`), MÊME estimation (MLE + add-α). Les probabilités du témoin ne sont pas comparées chiffre à chiffre : ce qui est comparé, ce sont les CLASSES PRÉDITES et les COMPTES.
3. **Cellules 0, 11, 13, 21, 24 (et 23, 25 si elles nomment la bibliothèque) — la note nomme la crate APPELÉE.** La note markdown qui précède chaque cellule concernée dit, en une phrase : que le témoin est `linfa-bayes` 0.9.0 (`MultinomialNb`), une bibliothèque extérieure réellement exécutée par ce carnet, et que la source Python appelle, elle, scikit-learn. Sont INTERDITS : « `sklearn` », « scikit-learn », « Deux implémentations écrites indépendamment », « coïncide avec `sklearn` » — et toute tournure qui attribue au témoin un résultat que le témoin n'a pas produit. La machine from scratch reste une réimplémentation : elle n'est pas un témoin.
4. **Le tableau de la cellule 12 garde la forme de la source** : mêmes lignes, mêmes colonnes (vrai / from-scratch / témoin), mêmes nombres ; seule la colonne du témoin porte le nom de la crate appelée (`linfa-bayes`) au lieu de `sklearn`. Nombres attendus (sortie stockée de la source) : précision OOS from scratch 7/8, témoin 7/8, accord 8/8 ; la septième ligne est `vrai=finance from-scratch=sport temoin=sport`. La comparaison de cette cellule est déclarée par invariants (tableau `## Tolerances`, ligne 12) : la comparaison de texte strict ne peut pas tenir, puisque la colonne nomme la crate appelée.
5. **Côté `twin_pairs.d/`** : l'entrée `nlp-10-naive-bayes` porte désormais les TROIS côtés (`python`, `csharp`, `rust`) ; `engines.python` = numpy, `engines.csharp` = Python.NET (scikit-learn appelé depuis C#), `engines.rust` = `linfa-bayes 0.9.0 (MultinomialNb)` — trois noms de moteurs distincts, `implementation_independence: distinct-engines` — plus une entrée `known_differences` datée qui consigne la substitution du témoin (scikit-learn → `linfa-bayes`) et l'égalité des nombres. `rust_conformance.d/<slug>.yaml` : une mesure par cellule comparée.

"""

REMPLACEMENTS = [
    # 1. la ligne de la cellule 12 dans le tableau des cellules a porter
    (
        "| 12 | `from sklearn.feature_extraction.text import CountVectorizer` | préambule | "
        "cellule non comparee : le jumeau Rust n a pas scikit-learn, il n imprime que le score from-scratch |",
        "| 12 | `from sklearn.feature_extraction.text import CountVectorizer` | temoin | "
        "la cellule appelle la crate tierce `linfa-bayes` 0.9.0 (`MultinomialNb`) sur le MEME split, "
        "le MEME vocabulaire de train (118 mots) et la MEME tokenisation (`[a-z]+`) ; elle affiche la "
        "precision OOS du temoin et la table des accords avec la machine from scratch, comme la source |",
    ),
    # 2. la ligne « sans equivalent std »
    (
        "- Sans équivalent std (mesuré) : scikit-learn (cellules 3, 12). Le jumeau en fait une "
        "réimplémentation fidèle de ce que la source calcule, jamais une substitution par une autre "
        "méthode ; la formule réimplémentée est écrite dans le carnet.",
        "- Sans équivalent std (mesuré) : scikit-learn (cellules 3, 12). La source Python garde sa "
        "bibliothèque ; le jumeau Rust appelle la crate tierce `linfa-bayes` 0.9.0 (`MultinomialNb`, "
        "lissage `alpha = 1.0`) et n'écrit AUCUNE réimplémentation de `MultinomialNB` : la cellule 12 "
        "est un APPEL de la crate, pas une imitation. La tokenisation reste celle de la source "
        "(`[a-z]+`, minuscules) pour que le témoin porte le même rôle que "
        "`CountVectorizer(token_pattern=r\"[a-z]+\")` ; le vocabulaire est celui du train (118 mots) et "
        "les 8 documents de test sont les mêmes.",
    ),
    # 3. la ligne « std seulement ; aucune crate »
    (
        "- std seulement ; aucune crate, aucune cellule `:dep`, aucun pont Python, ni réseau, Lean, "
        "solveur ni accès au compendium privé.",
        "- Une seule crate tierce : `linfa-bayes` 0.9.0 (avec `linfa` 0.9.0 et `ndarray` 0.16, ses "
        "dépendances) — la cellule `:dep` porte `:dep linfa_bayes = \"0.9.0\"` (et `:dep linfa`, "
        "`:dep ndarray` si le code les utilise), en tête du premier bloc de code, une seule fois ; AUCUNE "
        "autre crate, aucun pont Python, ni Lean, ni solveur, ni accès au compendium privé.",
    ),
    # 4. la ligne de tolerance de la cellule 12
    (
        "| 12 | comparaison avec scikit-learn (CountVectorizer) et table des accords entre les deux "
        "predicteurs | cellule non comparable cote Rust : la bibliotheque n existe pas en bibliotheque "
        "standard seule | non comparee : le jumeau Rust n a pas scikit-learn ; la cellule n est pas "
        "jugee |",
        "| 12 | classes prédites par le témoin, comptes de précision OOS et accord entre les deux "
        "predicteurs | invariants, pas le commité : le tableau garde la forme de la source (mêmes "
        "lignes, mêmes colonnes vrai / from-scratch / témoin) ; les huit classes prédites, les deux "
        "comptes (from scratch 7/8, témoin 7/8) et l'accord (8/8) sont ceux de la sortie stockée de la "
        "source ; seule la colonne du témoin porte le nom de la crate appelée (`linfa-bayes`) au lieu "
        "de `sklearn` ; les probabilités du témoin ne sont pas comparées | la sortie stockée de la "
        "source (cellule 12) |",
    ),
    # 5. les notes markdown qui nomment la bibliotheque
    (
        "| 12 | classes prédites par le témoin",
        "| 0, 11, 13, 21, 24 | notes markdown qui nomment la bibliothèque du témoin | invariants, pas "
        "le commité : la note nomme la crate réellement appelée (`linfa-bayes` 0.9.0, `MultinomialNb`) "
        "et ne nomme jamais `sklearn` ni scikit-learn | la source (qui, elle, appelle scikit-learn) |\n"
        "| 12 | classes prédites par le témoin",
    ),
]

text = SRC.read_text(encoding="utf-8")
if "## Rectifications exigées (02/01" in text:
    raise SystemExit("la spec porte deja la section du 02/01")
if "## Tolerances" not in text:
    raise SystemExit("section Tolerances introuvable")

for avant, apres in REMPLACEMENTS:
    if avant not in text:
        raise SystemExit("fragment introuvable : " + avant[:80])
    if text.count(avant) != 1:
        raise SystemExit("fragment ambigu (%d occurrences) : %s" % (text.count(avant), avant[:80]))
    text = text.replace(avant, apres, 1)

text = text.replace("## Tolerances", SECTION + "## Tolerances", 1)

OUT.write_text(text, encoding="utf-8", newline="\n")
print("ecrit :", OUT, len(text), "caracteres")
print("--- controle de la tete ---")
for i, l in enumerate(text.splitlines()[:14]):
    print("%2d | %s" % (i + 1, l[:110]))
m = re.search(r"^[ \t>*-]*\**Cible\**[ \t]*:[ \t]*`([^`\n]+?\.ipynb)`", text, re.M)
print("ligne Cible reconnue par le pilote :", bool(m), m.group(1) if m else "")
print("--- sections ---")
for l in text.splitlines():
    if l.startswith("## "):
        print("   ", l[:90])
print("--- lignes de tolerance ---")
for l in text.splitlines():
    if l.startswith("| ") and "12" in l[:6]:
        print("   ", l[:200])
