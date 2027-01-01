"""claude_md_patch.py [--dry] -- cycle 14 : met à jour d:/vllm/CLAUDE.md sous son budget (40 000 caractères).

Chaque remplacement est borné par deux ancres qui doivent exister une fois et une seule ; sinon rien n'est
écrit. Le texte remplacé est recopié tel quel (verbatim) à la fin de
myia_vllm/docs/history/current-state-history.md, sous une section datée, avec le récit du cycle.
usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B claude_md_patch.py [--dry]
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

L50 = "myia_vllm/_iteration_log/nb_coder_lots/lot50/README.md"
HIST_LINK = "myia_vllm/docs/history/current-state-history.md"

# (nom, ancre de début, ancre de fin, texte de remplacement)
R = [
    ("R1 amont", "Last pass 01/01 00:11Z:", "Muse list SAME (16/16).",
     "Last pass 01/01 18:34Z: four WAKEs qualified, **none for this host or the rollback** — the lane's two docs PRs "
     "merged (1118, 1120); 17 new Qwen4 quants (four unreadable, six MLX, two EXL3, two custom, one undocumented, two "
     "vLLM-tagged QUASAR QAT quants of 45.4 and 46.9 GB, created 01/01, **not measured**, the only ones worth a GPU-2 "
     "slot after ICT-25 and behind Swift); seven finetunes (one BF16 at 113.7 GB, four MLX, two unreadable); a recipe "
     "repository 3 → 6 stars, no code read. Qwen4 and Muse baselines re-frozen."),
    ("R2 titre", "## Current State (1 Jan, 07:20Z)", None,
     "## Current State (1 Jan, 18:50Z)"),
    ("R3 recreations", "jusqu'à la recréation du 31/12 14:51:40Z", "neuf portes au vert à 14:54:56Z.",
     "jusqu'aux recréations du 01/01 (garde de clé le 31/12 14:51:40Z ; puis l'essai 1 et son retour : moteur recréé "
     "16:57:25Z, RestartCount 0, neuf portes au vert à 16:58:50Z)."),
    ("R4 figures", "**Figures** (`cycle_check.py` à 15:43Z", "jamais « since boot ».",
     "**Figures** (`cycle_check.py` à 18:46Z, 01/01 ; moteur recréé le 01/01 16:57:25Z, RestartCount 0) : health 200, "
     "GPU 0 21 820 et GPU 1 21 444 MiB de 24 564, KV 35,5 %, 11 en cours, 0 en attente, 0 préemption, hit 92,3 % ; sur "
     "33 min : 537 requêtes, premier jeton p50 2,4 s / p95 9,8 s / p99 45,0 s, 210 tok/s en sortie, 7 % des 644 "
     "intervalles sous 2 tok/s. Le hub plafonne Muse à 12 requêtes concurrentes (claudish, po-2025, 15:03:08Z). Lire "
     "la ligne de fenêtre de `cycle_check.py engine`, jamais « since boot »."),
    ("R5 lots 47-48", "**lot n°47 = `CoursIA#36458`**", "([record](myia_vllm/_iteration_log/nb_coder_lots/lot48/)).",
     "**lots Rust n°47 à n°50** (`CoursIA#36458`, `#36499`, `#36513`, `#36514` ; à 18:47Z : 8 en vol, 4 en attente ; "
     "seul NLP-10 est approuvé). **Trois causes de refus lues dans le code le 01/01** : (a) « non comparée » "
     "dans `## Tolerances` est un **masque de colonne**, pas une absence — une cellule Rust déclarée silencieuse "
     "restait comparée strictement ; un côté absent ou à sortie propre s'écrit « **invariants, pas le commité** » ; "
     "(b) la porte `prose-counts` refuse en markdown un nombre suivi de `lignes`, `fichiers`, `cellules`, "
     "`notebooks`, `modules` — la spec citait elle-même les comptes à recopier ; (c) une ligne de file est refusée en "
     "31 s si son donneur de noyau (`meta_from`) n'est pas sur `origin/main` — **un chemin se recopie, il ne se tape "
     "pas** (le donneur Rust est sous `GenAI/SemanticKernel/`). **Trois outils avant de publier, de ré-offrir et de "
     "déposer** (`myia_vllm/scripts/testing/`) : `spec_declared_cells_check.py <spec.md…>`, `built_gates_replay.py "
     "--built <carnet> --spec <ancienne> <nouvelle>`, `queue_line_check.py --queue <file.jsonl>` (les refus de "
     "l'étape 0, que le `load_queue` ne lit pas). Douze specs corrigées, huit complétées : "
     f"[lot 50]({L50}), [lot 47](myia_vllm/_iteration_log/nb_coder_lots/lot47/README.md), "
     "[lot 48](myia_vllm/_iteration_log/nb_coder_lots/lot48/README.md), "
     "[lot 49](myia_vllm/_iteration_log/nb_coder_lots/lot49/README.md)."),
    ("R6 lots C#", "**Lot C# n°42 = `CoursIA#36382` : livré**", "section du 01/01 07:20Z.",
     "**Lots C# n°41, n°42, n°45** (mesuré le 01/01 à 07:20Z, non remesuré depuis) : n°42 livré (`CoursIA#36423`), "
     "n°45 deux jumeaux livrés (`#36417`, VERIF-10 différé), n°41 quatre grains approuvés et **sa PR de série à "
     "publier** ; grain Rust `PT-01` (#36099) approuvé et tenu ; `#35958` revendiqué par `myia-ai-01:CoursIA-2`. "
     "**Alternance due : un lot C#** (`Compression-05d`, puis `Image-05-0f`/`0g`). Détail et PR de séries : "
     f"[historique]({HIST_LINK})."),
    ("R7 regles de serie", "- **Rules measured on the series published on 30/12**", "(24/24 code cells on #36104).",
     "- **A Rust notebook published in a series** (rules measured 30/12, PR numbers in the history): **two registry "
     "entries** before the fast lane passes it — its fiche in `scripts/notebook_tools/twin_pairs.d/` "
     "(`rust_twin_registry.py write …`, check « Rust twin registry ratchet »), then a first-hand parity attestation "
     "(`check_twin_parity.py --update --pair \"<name>\" --by <lane>`, after the audit; check « twin-parity-guard »); "
     "a C# series needs neither."),
    ("R8 dette", "- **Dette de la lane (31/12)** :", "**in the next PR touching that crate**.",
     "- **Dette de la lane** : **ACTION #35077** — one sentence in the README of "
     "`MyIA.AI.Notebooks/Config/rust/myia_nb/` (« Les tests de la caisse tournent en CI sur `myia-nb-tests.yml`. », "
     "`Closes #35077` on its own line) **in the next PR touching that crate**. TASK #32246 : tranchée le 31/12 "
     "(lot Rust n°43, `CoursIA#36133`)."),
]

# Les deux fichiers sont en CRLF : lus en octets, travaillés en LF, réécrits en CRLF (jamais de conversion).
raw_c = CLAUDE.read_bytes().decode("utf-8")
assert "\r\n" in raw_c and raw_c.count("\r\n") == raw_c.count("\n"), "CLAUDE.md n'est pas en CRLF homogène"
text = raw_c.replace("\r\n", "\n")
assert len(text) == 39_996, len(text)
moved, new_text, total = [], text, 0
for name, a, b, rep in R:
    ia = [m.start() for m in re.finditer(re.escape(a), new_text)]
    assert len(ia) == 1, (name, "ancre de debut", len(ia))
    if b is None:
        old = a
        start = ia[0]
        end = start + len(a)
    else:
        ib = [m.start() for m in re.finditer(re.escape(b), new_text)]
        assert len(ib) == 1, (name, "ancre de fin", len(ib))
        start = ia[0]
        end = ib[0] + len(b)
        assert end > start, (name, "ordre des ancres")
        old = new_text[start:end]
    assert old != rep, (name, "remplacement identique")
    delta = len(rep) - len(old)
    total += delta
    print("%-18s ancien %5d -> neuf %5d  (%+d)" % (name, len(old), len(rep), delta))
    moved.append((name, old))
    new_text = new_text[:start] + rep + new_text[end:]

print("total %+d -> %d caractères (budget %d, marge %d)" % (total, len(new_text), MAX, MAX - len(new_text)))
assert len(new_text) <= MAX, "au-dessus du budget : %.0f caractères à déplacer" % (len(new_text) - MAX)
assert new_text.count("\n") == text.count("\n"), "une fin de ligne a changé"

section = ["", "", "## 1 Jan 2027, 18:50Z — cycle 14 : trois causes de refus lues dans le code et corrigées "
           "(lignes de tolérance, `prose-counts`, `meta_from`), trois outils, veille re-gelée", "",
           "Le détail des causes, des outils et des refus est dans "
           "`myia_vllm/_iteration_log/nb_coder_lots/lot50/README.md` (§ 1 à § 7). Cette section garde le verbatim de "
           "ce que `CLAUDE.md` a rendu à l'historique pour rester sous ses 40 000 caractères.", ""]
for name, old in moved:
    if name in ("R2 titre", "R3 recreations"):
        continue
    section += [f"### Texte remplacé — {name}", "", old, ""]
section += ["### Ce que le cycle a mesuré", "",
            "- Tapis à 18:46Z : 8 en vol, 4 en attente, file d'entrée vide ; moteur : health 200, KV 35,5 %, 11 en "
            "cours, 0 en attente, 0 préemption ; hôte VERT (23,3 Go disponibles), engagement 71,1 %.",
            "- Veille amont (18:34Z) : quatre `WAKE` qualifiés, aucun pour cet hôte ni pour le repli ; les deux "
            "listes sont re-gelées (`--write-baseline`) dans la PR du cycle. Deux quants QUASAR QAT de Qwen4 "
            "étiquetés vLLM (W4A16 G128, 45,4 Go ; NVFP4, 46,9 Go ; créés le 01/01) : non mesurés, candidats possibles "
            "pour un créneau GPU 2 après ICT-25 et après Swift.",
            "- Lots C# n°41, n°42, n°45, grain `PT-01`, `#35958` : état du 01/01 07:20Z, non remesuré dans ce cycle.",
            ""]
raw_h = HIST.read_bytes().decode("utf-8")
assert "\r\n" in raw_h and raw_h.count("\r\n") == raw_h.count("\n"), "l'historique n'est pas en CRLF homogène"
hist = raw_h.replace("\r\n", "\n")
assert "cycle 14 : trois causes de refus" not in hist, "section deja presente"
print("historique : +%d caractères" % (sum(len(s) + 1 for s in section)))
if DRY:
    print("DRY : rien n'est écrit")
    raise SystemExit(0)
CLAUDE.write_bytes(new_text.replace("\n", "\r\n").encode("utf-8"))
new_hist = hist.rstrip("\n") + "\n" + "\n".join(section).rstrip("\n") + "\n"
HIST.write_bytes(new_hist.replace("\n", "\r\n").encode("utf-8"))
print("écrit : CLAUDE.md %d caractères ; historique %d caractères" % (
    len(CLAUDE.read_bytes().decode("utf-8").replace("\r\n", "\n")),
    len(HIST.read_bytes().decode("utf-8").replace("\r\n", "\n"))))
