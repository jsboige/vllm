"""patch_v4b.py [--apply] -- deux corrections du quatrieme passage, juste apres `patch_v4.py --apply`
(01/01, 18:28:30Z) : l'heure d'ecriture des quatre passages sans verdict date (18:40Z annonce, 18:28Z reel)
et le point 2 de RAG-04b, qui complete le point 4 du troisieme passage au lieu de le recopier.
Le script d'origine recoit les memes deux corrections : le dossier garde ce qui a ete applique.

Usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B patch_v4b.py [--apply]
"""
import shutil
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
LOTS = Path("D:/vllm/myia_vllm/_iteration_log/nb_coder_lots")
SCRATCH = Path("D:/vllm/.tmp/cyc0730")
OLD2 = ("2. **Cellule 25 — les comptes de tokens.** Le tableau des trois langues imprime, par langue, le nombre de mots, "
        "puis pour chaque variante jouet le nombre de tokens et le taux de tokens par mot : les nombres que la lecture "
        "chiffrée cite pour le jouet s'y lisent.")
NEW2 = ("2. **Cellule 25 — les comptes de tokens.** Ce point complète le point 4 du troisième passage : le tableau des "
        "trois langues imprime, par langue, le nombre de mots, puis pour chaque variante jouet le nombre de tokens et "
        "le taux de tokens par mot ; les nombres que la lecture chiffrée cite pour le jouet s'y lisent.")
# (fichier, [(ancien, nouveau)])
CIBLES = [(LOTS / lot.split("/")[0] / "specs" / (lot.split("/")[1] + ".md"), [("du dépôt, 18:40Z)", "du dépôt, 18:28Z)")])
          for lot in ("lot47/SERRE-01", "lot47/Echelles-01", "lot48/GROTH-12", "lot48/LANGLANDS-03")]
CIBLES.append((LOTS / "lot47/specs/RAG-04b.md", [(OLD2, NEW2)]))
# dans le script d'origine, les deux textes sont coupes sur trois lignes
CIBLES.append((SCRATCH / "patch_v4.py", [
    ("du dépôt, 18:40Z)", "du dépôt, 18:28Z)"),
    ('"2. **Cellule 25 — les comptes de tokens.** Le tableau des trois langues imprime, par langue, le nombre de mots, "\n'
     '    "puis pour chaque variante jouet le nombre de tokens et le taux de tokens par mot : les nombres que la lecture "\n'
     '    "chiffrée cite pour le jouet s\'y lisent.\\n"',
     '"2. **Cellule 25 — les comptes de tokens.** Ce point complète le point 4 du troisième passage : le tableau des "\n'
     '    "trois langues imprime, par langue, le nombre de mots, puis pour chaque variante jouet le nombre de tokens et "\n'
     '    "le taux de tokens par mot ; les nombres que la lecture chiffrée cite pour le jouet s\'y lisent.\\n"')]))

apply = "--apply" in sys.argv
bad = 0
ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
for p, reps in CIBLES:
    t = p.read_text(encoding="utf-8")
    new_t = t
    for old, new in reps:
        n = new_t.count(old)
        if n < 1:
            print("!! %s : texte absent" % p.name)
            bad += 1
            continue
        new_t = new_t.replace(old, new)
        print("%-16s %d occurrence(s) remplacee(s)" % (p.name, n))
    if apply and not bad:
        bk = SCRATCH / ("specs_before_v4b_" + ts) / p.name
        bk.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, bk)
        p.write_text(new_t, encoding="utf-8", newline="\n")
print("applique a %s" % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) if apply and not bad else "a sec -- rien ecrit",
      "| ecarts :", bad)
sys.exit(1 if bad else 0)
