"""patch_specs49_silence.py — regle de silence portee dans les deux specs du lot 49.

La cause dominante du lot 48 (mesuree le 01/01, deux verdicts du critic lus :
GROTH-10 a 16:48:34Z et GROTH-12 a 16:44:35Z) est qu'une cellule que la spec
declare silencieuse IMPRIME quand meme : le porteur copie la sortie de la source
au lieu de la porter dans la note markdown qui precede la cellule. La spec des
lots 47 et 48 le disait ; elle ne le disait pas assez pour le porteur.

Les deux specs du lot 49 portent le meme schema (une ou trois cellules
silencieuses) : la regle imperative y est posee AVANT publication, pour ne pas
reproduire le refus.

Usage : patch_specs49_silence.py [--apply]
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SPECS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot49/specs")
APPLY = "--apply" in sys.argv

COMMUN = """## Rectifications exigées

La cause la plus fréquente de refus sur ces pages, **mesurée** sur le lot 48 le
01/01 (deux verdicts du critique lus), est qu'une cellule que cette spec déclare
silencieuse **imprime quand même**. Les règles suivantes sont **impératives**.

- **Cellule silencieuse = sortie VIDE.** Une cellule listée ci-dessous ne contient
  **aucune** instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni
  `dbg!`, ni `format!` destiné à être affiché. Sa sortie est **vide, à l'identique** de la
  cellule source dont elle reprend la place — zéro caractère, pas une ligne de plus.
- **La note markdown qui précède la cellule silencieuse porte les données.** Tout ce que
  la source AFFICHE dans une cellule silencieuse est cité — **en entier** — dans la note
  markdown immédiatement précédente : tous les nombres, l'empreinte, la liste complète des
  éléments, la formule. Une note qui dit « la cellule suivante affiche ces valeurs » sans
  les citer **ne vaut pas** : la citation doit être complète et lisible dans la note.
- **Interdit dans tout le carnet** (prose, code, sorties) : présenter ces données comme
  lues, recalculées ou observées ici ; toute mention d'une lecture du dépôt ou d'un
  organe tiers. Le carnet Rust **lit le dépôt** ; il **cite**.
- **Ne jamais désigner une cellule source par son numéro** dans la prose du carnet.
- **Ne jamais copy-coller une constante de la sortie Python dans une cellule de code** :
  une valeur citée va dans la note markdown ; une valeur recalculée se déduit par une
  seconde voie ou une propriété mathématique.
"""

PER_SPEC = {
    "Droit-03.md": """
- **Cellule silencieuse : 3.** Elle localise l'organe natif `argumentation_lib/_atms_core.py`
  dans le dépôt ; le jumeau Rust **n'importe rien** de ce dépôt. Sa sortie doit être **vide**,
  et l'organe doit être **cité** dans la note markdown qui la précède (chemin du fichier et
  rôle), marqué « organe cité ».
""",
    "Geometry-04.md": """
- **Cellules silencieuses : 15, 17 et 20.** Elles font appel à `sympy` (base de Gröbner,
  réduction polynomiale) ; le jumeau Rust **ne fait pas d'algèbre symbolique**. Leurs
  sorties doivent être **vides**, et les données qu'elles affichent (la base de Gröbner, les
  deux énoncés prouvés, le résidu et son verdict) doivent être **citées en entier** dans les
  notes markdown qui les précèdent, marquées « données citées ».
""",
}


def patch(nom: str) -> None:
    p = SPECS / nom
    txt = p.read_text(encoding="utf-8")
    if "## Rectifications exigées" in txt:
        print("déjà là :", nom)
        return
    ancre = "## Tolerances"
    assert ancre in txt, f"{nom} : ancre ## Tolerances introuvable"
    bloc = COMMUN + PER_SPEC[nom].rstrip() + "\n\n"
    txt = txt.replace(ancre, bloc + ancre, 1)
    if APPLY:
        p.write_text(txt, encoding="utf-8", newline="\n")
    print("patché :", nom, "|", len(txt), "car.")


for nom in ("Droit-03.md", "Geometry-04.md"):
    patch(nom)
if not APPLY:
    print("DRY : rien écrit")
