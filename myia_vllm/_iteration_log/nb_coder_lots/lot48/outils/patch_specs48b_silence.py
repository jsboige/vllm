"""patch_specs48b_silence.py — regle de silence dans les trois specs GROTH du lot 48.

CAUSE DOMINANTE MESUREE (01/01 17:05Z, deux verdicts du critic lus) : la spec dit
« n'imprime rien » pour les cellules qui lisent le lac Lean sur le disque, et le
jumeau Rust les IMPRIME quand meme. Deux refus pour la meme cause :

* GROTH-10 (verify du 01/01 16:47:55Z, termine 16:48:34Z) — cellules 2, 4, 24 :
  la cellule 2 imprime « lac : present… » et « archive : presente… », la cellule 4
  imprime les quatre declarations, la cellule 24 imprime les 25 declarations puis
  « 25 declarations lues sur disque, 0 introuvable(s) ».
* GROTH-12 (verify du 01/01, termine 16:44:35Z) — cellules 0, 1, 2, 16 : la prose
  de la cellule 0 pretend une lecture sur disque ; la note de la cellule 1 ne cite
  ni le nombre de fichiers Lean, ni le nombre de lignes, ni l'empreinte SHA-256 que
  la cellule 2 affiche ; la cellule 16 imprime 23 declarations et une ligne
  « declarations lues sur disque ».

La spec etait deja explicite ; elle ne l'etait pas pour le PORTEUR. La regle ecrite
ici est imperatif, nomme les cellules, nomme les chaines interdites et nomme la
note qui doit porter les donnees citees.

Usage : patch_specs48b_silence.py [--apply]
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SPECS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots/lot48/specs")
APPLY = "--apply" in sys.argv

COMMUN = """## Rectifications exigées

Trois verdicts du critique ont été refusés sur la **même** cause : une cellule que la spec déclare
silencieuse a imprimé. La spec le disait ; elle ne le disait pas assez pour le porteur. Les règles
suivantes sont **impératives**.

- **Cellule silencieuse = sortie VIDE.** Une cellule listée ci-dessous ne contient **aucune**
  instruction d'affichage : ni `println!`, ni `print!`, ni `eprintln!`, ni `dbg!`, ni `format!`
  destiné à être affiché. Sa sortie doit être **vide, à l'identique** de la cellule source dont elle
  reprend la place — zéro caractère, pas une ligne de plus.
- **La note markdown qui précède la cellule silencieuse porte les données.** Tout ce que la source
  AFFICHE dans une cellule silencieuse est cité — **en entier** — dans la note markdown immédiatement
  précédente : tous les nombres, l'empreinte complète, la liste des déclarations avec leur fichier et
  leur ligne. Une note qui dit « la cellule suivante affiche ces valeurs » sans les citer **ne vaut
  pas** : la citation doit être complète et lisible dans la note.
- **Interdit dans tout le carnet** (prose, code, sorties) : « lu sur disque », « lue sur le disque »,
  « déclarations lues sur disque », « lac : présent », « archive : présente », « déclarations
  introuvable(s) », « fichier …, ligne … » présenté comme une lecture effectuée. Le carnet Rust
  **ne lit ni le dépôt ni le lac** : il cite.
- **Ne jamais désigner une cellule source par son numéro** dans la prose du carnet.
"""

PER_SPEC = {
    "GROTH-09.md": """
- **Cellules silencieuses : 2 et 4.** Ces deux cellules lisent le lac Lean sur le disque ; le jumeau
  Rust ne le lit pas. Elles doivent produire une **sortie vide**, et les données qu'elles affichent
  (présence du lac, empreinte de l'archive, têtes de déclarations) doivent être **citées en entier**
  dans la note markdown qui précède chacune d'elles, marquées « données citées ».
""",
    "GROTH-10.md": """
- **Cellules silencieuses : 2, 4 et 24.** Un refus du 01/01 (critique, 16:47:55Z) a relevé exactement
  ceci : la cellule 2 imprimait « lac : present… » et « archive : presente… », la cellule 4 imprimait les
  quatre déclarations, la cellule 24 imprimait les 25 déclarations **puis** la ligne
  « 25 declarations lues sur disque, 0 introuvable(s) ». Les trois sorties sont **retirées** ; les
  données correspondantes sont citées dans les notes qui précèdent les cellules 2, 4 et 24 (présence
  du lac, archive, têtes des déclarations, la liste des 25 déclarations avec fichier et ligne).
""",
    "GROTH-12.md": """
- **Cellules silencieuses : 2 et 16.** Un refus du 01/01 (critique, 16:44:35Z) a relevé que la cellule 2
  imprimait « 198 », « 14528 » et l'empreinte `fa9747d0082afbf8` en dur, et que la cellule 16 imprimait
  23 déclarations, leurs fichiers et leurs lignes, **puis** « declarations lues sur disque ». Les deux
  sorties sont **retirées**.
- **Cellule 0 (prose) :** la formulation « lue sur le disque avec son fichier et sa ligne » est
  **fausse** pour ce carnet (il ne lit pas le dépôt). La réécrire comme une **citation** des
  déclarations du lac, sans prétendre qu'elles sont relues.
- **Cellule 1 (note) :** la note qui précède la cellule 2 doit citer **le nombre de fichiers Lean, le
  nombre de lignes et l'empreinte SHA-256** que la source affiche — les trois, en entier, marqués
  « données citées ». Sans cela, la cellule 2 afficherait des littéraux sans citation préalable.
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


for nom in ("GROTH-09.md", "GROTH-10.md", "GROTH-12.md"):
    patch(nom)
if not APPLY:
    print("DRY : rien écrit")
