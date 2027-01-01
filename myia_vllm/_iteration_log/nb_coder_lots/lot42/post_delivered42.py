"""Lot C# n°42 — phase I : marqueur [DELIVERED] sur l'issue de lot #36382 (les cinq grains
sont livrés dans la PR de série #36423 ; plus rien à nourrir).

usage : python -I post_delivered42.py [--apply]
"""
import json, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

LOT = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot42")
GHAPP = "/d/Production/nbcoder/operator-kit-20261223/cyc/ghapp.sh"
PR, HEAD = 36423, "d197638fb482"
NB = "MyIA.AI.Notebooks/"
A = NB + "SciencesCalcul/Mathematiques/Analyse/ANALYSE-18-PaperLib-Schwarz-Domain-Decomposition-Lean"
R = NB + "SciencesCalcul/Mathematiques/Langlands/LANGLANDS-07-chabauty-kim-iwasawa"
G = NB + "SciencesCalcul/Informatique/Automata/GOL-10-Fractran"
AR = NB + "SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/Argumentation-06g-Evidences-Residuelles"
L = NB + "SymbolicAI/Lean/Lean-47-Ultrafiltres-Tao-Sheydvasser"
T = "scripts/notebook_tools/twin_pairs.d/"

PATHS = [
    A + "-CSharp.ipynb", A + "-Python.ipynb", NB + "SciencesCalcul/Mathematiques/Analyse/README.md",
    R + "-CSharp.ipynb", R + "-Python.ipynb", NB + "SciencesCalcul/Mathematiques/Langlands/README.md",
    G + "-CSharp.ipynb", G + "-Python.ipynb", NB + "SciencesCalcul/Informatique/Automata/README.md",
    AR + "-CSharp.ipynb", AR + "-Python.ipynb", NB + "SymbolicAI/ArgumentAnalysis/Argumentation-06-JTMS/README.md",
    L + "-CSharp.ipynb", L + "-Python.ipynb", NB + "SymbolicAI/Lean/README.md",
    T + "analyse-18-paperlib-schwarz-domain-decomposition-lean.yaml",
    T + "analyse-18-paperlib-schwarz-domain-decomposition-lean/**",
    T + "langlands-07-chabauty-kim-iwasawa-c.yaml", T + "langlands-07-chabauty-kim-iwasawa-c/**",
    T + "gol-10-fractran-c.yaml", T + "gol-10-fractran-c/**",
    T + "argumentation-06g-evidences-residuelles-c.yaml", T + "argumentation-06g-evidences-residuelles-c/**",
    T + "lean-47-ultrafiltres-tao-sheydvasser-c.yaml", T + "lean-47-ultrafiltres-tao-sheydvasser-c/**",
]

# l'heure se lit, elle ne se devine pas
now = subprocess.run(["git", "-C", "D:/vllm", "log", "-1", "--format=%cI"], capture_output=True, text=True).stdout.strip()
import datetime
stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

body = (
    "[DELIVERED] lane myia-ai-01:vllm -- paths: " + ", ".join(PATHS) + " -- " + stamp + "\n\n"
    "PR #" + str(PR) + " (tête `" + HEAD + "`) : les cinq jumeaux C# du lot sont livrés dans une seule PR de série (`Refs #36382`).\n\n"
    "- Critique indépendant : `approve` sur les cinq grains (ANALYSE-18, Argumentation-06g, Lean-47, GOL-10, LANGLANDS-07), "
    "verdicts lus dans le `verify-36382.json` de chaque dossier de run.\n"
    "- Rejeu sur ce siège, dans un noyau `.net-csharp` neuf : 8, 9, 9, 13 et 16 cellules de code selon la page, 0 erreur, "
    "sorties identiques à celles du tapis (0 différence, cellule par cellule, sur les cinq).\n"
    "- Portes du harnais jouées en local sur chaque jumeau rejoué : 17/17 vertes sur les cinq.\n"
    "- `check_twin_parity.py --check` : `OK=1 DRIFT=0` sur les cinq paires.\n"
    "- 26 fichiers, fins de ligne inchangées (0 CRLF ajouté).\n"
    "- Deux gardes du dépôt rouges (`check_notebook_nav_chain.py`, `check_notebook_navlinks.py`), relues sur un second "
    "worktree posé sur `origin/main` avec le même cône : `navlinks` identique ; `nav chain` 82 constats communs, "
    "un de plus sur la série — le lien du jumeau C# de Lean-47 vers `VERIF-10-Conjecture-De-Vaught-Python.ipynb`, "
    "le même que ses jumeaux Python et Rust déjà sur `main` ; la cible existe sur `main` et son dossier est hors du cône.\n\n"
    "Inscription des paires : ANALYSE-18 avait une fiche (python + rust) — le côté C# y est déclaré et attesté de première "
    "main (0003, `audit_kind: manual`) ; les quatre autres pages n'avaient aucune fiche — elle naît dans la branche de grain "
    "(python + csharp), leur jumeau Rust reste non inscrit au registre, comme avant cette PR.\n\n"
    "Le lot est fermé côté lane : plus rien à nourrir."
)
(LOT / "delivered42.md").write_text(body, encoding="utf-8", newline="")
(LOT / "delivered42.json").write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8")
print("corps : %d car. | %d chemins | horodatage %s" % (len(body), len(PATHS), stamp))
if "--apply" in sys.argv:
    r = subprocess.run(["bash", GHAPP, "gh", "api", "-X", "POST",
                        "repos/jsboige/CoursIA/issues/36382/comments", "--input",
                        str(LOT / "delivered42.json"), "--jq", ".id"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    (LOT / "delivered42_post.out").write_text(r.stdout + r.stderr, encoding="utf-8")
    print("poste : rc=%s %s %s" % (r.returncode, r.stdout.strip(), r.stderr.strip()[:300]))
else:
    print("a sec -- rien poste (ajouter --apply)")
