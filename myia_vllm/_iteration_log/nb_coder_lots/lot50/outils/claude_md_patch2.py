"""claude_md_patch2.py [--dry] -- cycle 14, seconde passe (19:10Z) : état relu des PR, règles de série comprimées,
règle « dépôt public ». Mêmes gardes que la première passe : ancres uniques, CRLF conservé, verbatim rendu à
l'historique, budget de 40 000 caractères.
usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B claude_md_patch2.py [--dry]
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("D:/vllm")
CLAUDE = ROOT / "CLAUDE.md"
HIST = ROOT / "myia_vllm/docs/history/current-state-history.md"
MAX = 40_000
DRY = "--dry" in sys.argv
HIST_LINK = "myia_vllm/docs/history/current-state-history.md"

R = [
    ("R6b lots C# et PR en attente", "**Lots C# n°41, n°42, n°45** (mesuré le 01/01 à 07:20Z, non remesuré depuis)",
     "Détail et PR de séries : [historique](" + HIST_LINK + ").",
     "**Lots C# n°41, n°42, n°45** (lus à 18:55Z) : n°42 **fusionné** (`CoursIA#36423`, 18:36:50Z) ; n°45 ouvert et "
     "propre (`#36417`, revue de 07:24Z **répondue à 19:07Z**, VERIF-10 en attente) ; n°41 quatre grains approuvés "
     "et **sa PR de série à publier**. **En attente du coordinateur** : `#36415` (journal de bord ; collision « "
     "forte » avec `#36412`) et `#36416` (Constructeur-05, Rust ; sans revue, label `large-pr-no-review` depuis "
     "14:54Z). **Alternance due : un lot C#** (`Compression-05d`, puis `Image-05-0f`/`0g`). PR fusionnées le 01/01 : "
     "`#36497`, `#36498`. Détail : [historique](" + HIST_LINK + ")."),
    ("R8b dette", "- **Dette de la lane** : ",
     "**in the next PR touching that crate**. TASK #32246 : tranchée le 31/12 (lot Rust n°43, `CoursIA#36133`).",
     "- **Dette de la lane** : **ACTION #35077** — one sentence in the README of "
     "`MyIA.AI.Notebooks/Config/rust/myia_nb/` (« Les tests de la caisse tournent en CI sur `myia-nb-tests.yml`. », "
     "`Closes #35077` on its own line) **in the next PR touching that crate**."),
    ("R9 quatre series de la nuit", "- **The night's four series, every review answered**", "warned at 03:17Z).",
     "- **Series PRs — rules measured 30-31/12** (the four series `#36104`, `#36083`, `#36092`, `#36058` and their "
     "reviews: [history](" + HIST_LINK + ")) : the seal names the staged paths, never `-a` (its `git commit -a` "
     "turned five files to CRLF), and the file list is re-read before pushing ; the body's `prev:` points at a PR, "
     "never an issue ; a page re-executed outside papermill leaves stale blocks — the repair is to remove them "
     "(`BLOCK_REMOVED`), the parity attestation is re-issued **after** the page is committed ; "
     "`detect_svg_empty_display.py --check <notebook>` ; `md hierarchy` is red behind `main`, green after the merge "
     "; in evcxr a failing `assert_eq!` goes to **stderr** — only the **text identity** proves an assertion ; a PR "
     "body is a **set of claims** (`check_pr_perimeter.py` compares its « N fichiers » count with the real file "
     "count) ; an **approved branch is frozen** — warn the coordinator before pushing.\n"
     "- **The repository is public** (no name, no address) : a kernel replay log carries the listener's banner — "
     "the seat's IPv6 addresses — so no log is copied into it unread ; "
     "`myia_vllm/tests/test_public_repo_addresses.py` refuses one (measured 01/01 : seven logs, and nine public "
     "addresses of an old map in eleven files — scrubbed except six, [lot 50 § 8]"
     "(myia_vllm/_iteration_log/nb_coder_lots/lot50/README.md))."),
]

raw_c = CLAUDE.read_bytes().decode("utf-8")
assert raw_c.count("\r\n") == raw_c.count("\n"), "CLAUDE.md n'est pas en CRLF homogène"
text = raw_c.replace("\r\n", "\n")
assert len(text) == 39_976, len(text)
new_text, moved, total = text, [], 0
for name, a, b, rep in R:
    ia = [m.start() for m in re.finditer(re.escape(a), new_text)]
    ib = [m.start() for m in re.finditer(re.escape(b), new_text)]
    assert len(ia) == 1 and len(ib) == 1, (name, len(ia), len(ib))
    start, end = ia[0], ib[0] + len(b)
    assert end > start, (name, "ordre des ancres")
    old = new_text[start:end]
    assert old != rep, (name, "remplacement identique")
    delta = len(rep) - len(old)
    total += delta
    print("%-30s ancien %5d -> neuf %5d  (%+d)" % (name, len(old), len(rep), delta))
    moved.append((name, old))
    new_text = new_text[:start] + rep + new_text[end:]
print("total %+d -> %d caractères (budget %d, marge %d)" % (total, len(new_text), MAX, MAX - len(new_text)))
assert len(new_text) <= MAX, "au-dessus du budget : %.0f" % (len(new_text) - MAX)

raw_h = HIST.read_bytes().decode("utf-8")
assert raw_h.count("\r\n") == raw_h.count("\n"), "l'historique n'est pas en CRLF homogène"
hist = raw_h.replace("\r\n", "\n")
stale = ("- Lots C# n°41, n°42, n°45, grain `PT-01`, `#35958` : état du 01/01 07:20Z, non remesuré dans ce cycle.")
assert hist.count(stale) == 1, "puce perimee introuvable"
fresh = ("- PR de la lane, relues à 18:55Z : **fusionnées** `CoursIA#36497` (attestation LANGLANDS-05, 18:31:02Z), "
         "`#36498` (ICT-15d, 18:31:37Z), `#36423` (série C# du lot 42, 26 fichiers, 18:36:50Z) ; `#36417` (série C# "
         "du lot 45) ouvert, `mergeable_state=clean`, tête `aea0dc7a5b` — la revue [Hermes] de 07:24:20Z (COMMENT, "
         "3 P3) était **sans réponse depuis 11 h 43** : réponse posée à 19:07:19Z (commentaire 8288680342, "
         "`lot50/outils/reply_36417_hermes_20270101T1907Z.md`) ; `#36415` (journal de bord) ouvert, avis "
         "« Path-collision » fort avec `#36412` (même fichier) ; `#36416` (Constructeur-05, Rust) ouvert, 92 "
         "contrôles verts, **aucune revue**, label `large-pr-no-review` posé à 14:54:33Z. Les neuf PR ouvertes du "
         "dépôt `jsboige/vllm` (1109, 1106, 1105, 1100, 1099, 1097, 1061, 994, 792) sont celles d'autres lanes.")
hist = hist.replace(stale, fresh)
section = ["", "### Sécurité — des adresses dans le dépôt public (trouvées à 18:58Z)", "",
           "Le récit, les comptes et les gestes sont dans `myia_vllm/_iteration_log/nb_coder_lots/lot50/README.md` "
           "§ 8. En une ligne : sept journaux de rejeu suivis portaient la bannière de l'écouteur du noyau .NET "
           "(IPv6 globales du siège, IPv4 privée, sous-réseaux WSL) ; neuf adresses publiques de l'ancienne « carte "
           "connue » d'octobre étaient dans onze fichiers suivis. Sept journaux nettoyés (210 lignes), cinq "
           "documents de la lane nettoyés (240 remplacements par empreinte), six fichiers restent (code de "
           "surveillance, test, jeu d'unités, deux docs de sièges d'autres lanes) : tâche dédiée. Garde : "
           "`myia_vllm/tests/test_public_repo_addresses.py`. **L'historique git n'est pas réécrit** : question au "
           "registre.", ""]
for name, old in moved:
    if name.startswith("R9"):
        section += ["#### Texte remplacé — les quatre séries de la nuit (verbatim)", "", old, ""]
section += ["#### Texte remplacé — lots C# (première passe, 18:50Z)", "",
            next(old for name, old in moved if name.startswith("R6b")), ""]
assert "Sécurité — des adresses dans le dépôt public" not in hist, "section deja presente"
new_hist = hist.rstrip("\n") + "\n" + "\n".join(section).rstrip("\n") + "\n"
print("historique : %d -> %d caractères" % (len(hist), len(new_hist)))
if DRY:
    print("DRY : rien n'est écrit")
    raise SystemExit(0)
CLAUDE.write_bytes(new_text.replace("\n", "\r\n").encode("utf-8"))
HIST.write_bytes(new_hist.replace("\n", "\r\n").encode("utf-8"))
print("écrit : CLAUDE.md %d caractères ; historique %d caractères" % (
    len(CLAUDE.read_bytes().decode("utf-8").replace("\r\n", "\n")),
    len(HIST.read_bytes().decode("utf-8").replace("\r\n", "\n"))))
