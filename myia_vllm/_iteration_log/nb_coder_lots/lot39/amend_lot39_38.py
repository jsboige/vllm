"""amend_lot39_38.py [--apply] : correct the specs of two lot-38 leaves the critic refused on 30/12 (06:17Z and 06:23Z),
from its measured reasons. Each cause gets one bullet, inserted before « Dépendances mesurées : ».
Without --apply: writes the amended bodies next to this script and prints what changed."""
import difflib
import pathlib
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path("D:/vllm/.tmp/lot39_3012")
APPLY = "--apply" in sys.argv
REPO = "jsboige/CoursIA"

BULLETS = {
    "35824": [
        "- **Identifiants Python dans la prose (règle mesurée le 30/12 06:23Z sur cette feuille, refus du critique).** La cellule 1 "
        "cite encore `fractions.Fraction` (bandeau d'honnêteté) et `einsum(...)` (définition de la restriction d'un tenseur). La prose "
        "mathématique est conservée, mais ces deux expressions techniques se réécrivent pour Rust : le type `Fraction` du carnet pour "
        "la première, une contraction indicée sans nom d'API Python pour la seconde. Aucun identifiant cité dans la prose n'est propre "
        "au Python : chacun existe dans le code Rust du carnet, sous ce nom.",
    ],
    "35826": [
        "- **Lignes de verdict écrites en dur (règle mesurée le 30/12 06:17Z sur cette feuille, refus du critique).** Les lignes de "
        "verdict des cellules 9 et 12 (`verdict    : AUCUN translateur …`, `Contrast : (2,0,3) vide par PHYSIQUE ; …`) se dérivent du "
        "certificat et des résultats calculés — une branche sur le contenu des témoins et sur la présence du vaisseau — jamais comme "
        "une chaîne inconditionnelle : avec un autre jeu de paramètres la ligne dit autre chose. Pour les paramètres de la source, le "
        "texte imprimé reste celui de la source, à l'octet près.",
    ],
}


def fetch(n):
    r = subprocess.run(["gh", "api", f"repos/{REPO}/issues/{n}", "--jq", ".body"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, (n, r.stderr[:200])
    return r.stdout


def insert_before(body, anchor_prefix, block):
    lines = body.split("\n")
    idx = [i for i, ln in enumerate(lines) if ln.startswith(anchor_prefix)]
    assert len(idx) == 1, (anchor_prefix, len(idx))
    i = idx[0]
    return "\n".join(lines[:i] + block + [""] + lines[i:])


for n in sys.argv[1:] if len(sys.argv) > 1 and sys.argv[1] != "--apply" else list(BULLETS):
    old = fetch(n)
    assert "🤖 Generated with" in old and old.lstrip().startswith("**Statut : [SPEC-DRAFT]**"), n
    key = BULLETS[n][0][:60]
    assert key not in old, (n, "already amended")
    new = insert_before(old, "Dépendances mesurées :", BULLETS[n])
    out = ROOT / f"amended_{n}.md"
    out.write_text(new, encoding="utf-8")
    plus = minus = 0
    for ln in difflib.unified_diff(old.split("\n"), new.split("\n"), lineterm="", n=0):
        if ln.startswith("+") and not ln.startswith("+++"):
            plus += 1
        elif ln.startswith("-") and not ln.startswith("---"):
            minus += 1
    line = f"#{n}: {len(old)} -> {len(new)} chars (+{plus}/-{minus})"
    if APPLY:
        r = subprocess.run(["gh", "api", "-X", "PATCH", f"repos/{REPO}/issues/{n}", "-F", f"body=@{out}",
                            "--jq", ".body|length"], capture_output=True, text=True, encoding="utf-8")
        line += f" | PATCH rc={r.returncode} -> {r.stdout.strip()[:12]} {r.stderr.strip()[:120]}"
    print(line)
