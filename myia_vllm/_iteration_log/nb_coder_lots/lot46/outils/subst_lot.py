"""subst_lot.py — remplace le marqueur `#__LOT__` d'une spec par le numéro du lot, et écrit
les marqueurs SPEC1_ID / SPEC2_ID d'un corps d'issue par les identifiants des commentaires.

usage : python subst_lot.py <entrée> <sortie> [<lot> [<id1> [<id2>]]]
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
texte = open(src, encoding="utf-8").read()
if len(sys.argv) > 3 and sys.argv[3]:
    texte = texte.replace("#__LOT__", sys.argv[3])
if len(sys.argv) > 4 and sys.argv[4]:
    texte = texte.replace("SPEC1_ID", sys.argv[4])
if len(sys.argv) > 5 and sys.argv[5]:
    texte = texte.replace("SPEC2_ID", sys.argv[5])
open(dst, "w", encoding="utf-8", newline="").write(texte)
print("ecrit : %s (%d caracteres)" % (dst, len(texte)))
