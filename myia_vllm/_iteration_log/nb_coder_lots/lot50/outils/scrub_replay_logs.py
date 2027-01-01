"""scrub_replay_logs.py -- retire des sept journaux de rejeu les lignes de banniere de l'ecouteur dotnet.

Mesure du 01/01 18:58Z : `lot45/series45/replay_*.out` (deux fichiers, commit 16b25bf860, 06:51:08Z) et
`lot42/series42/replay_*.out` (cinq fichiers, commit ff90eb1dac, 07:11:51Z) sont suivis dans le depot PUBLIC
`jsboige/vllm` et portent la banniere « Now listening on: ... » du noyau .NET : quatre adresses IPv6
globales du siege, une adresse IPv4 privee, les sous-reseaux WSL/Hyper-V, une link-local. Le README du lot 45
disait ces journaux « non versiones » : deux l'etaient quand meme, et les cinq du lot 42 aussi.

Ce script ne supprime rien : il retire de chaque fichier les lignes de banniere (celles qui ne sont pas une
mesure du rejeu) et garde les lignes de preuve (« cells to execute », « warm-up done », une ligne par cellule).
Les lignes retirees restent dans l'historique git des commits ci-dessus (purge de l'historique = decision user).

usage : D:/cycle-sc21/venv-py/Scripts/python.exe -I -B scrub_replay_logs.py [--apply]
"""
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path("D:/vllm")
DROP = ("info: Microsoft.Hosting.Lifetime", "      Now listening on:", "      Hosting environment",
        "      Application started", "      Content root path")


def tracked():
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "myia_vllm/_iteration_log/nb_coder_lots"],
                         capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    return [REPO / p for p in out if Path(p).name.startswith("replay_") and p.endswith(".out")]


apply = "--apply" in sys.argv
n_files = n_lines = 0
for p in tracked():
    raw = p.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8")
    lines = text.split("\r\n" if crlf else "\n")
    kept = [l for l in lines if not l.startswith(DROP)]
    dropped = len(lines) - len(kept)
    if not dropped:
        print("rien a retirer :", p.relative_to(REPO).as_posix())
        continue
    n_files += 1
    n_lines += dropped
    print("%-78s -%d ligne(s), %d gardees" % (p.relative_to(REPO).as_posix(), dropped, len(kept)))
    if apply:
        p.write_bytes(("\r\n" if crlf else "\n").join(kept).encode("utf-8"))
print("%d fichier(s), %d ligne(s) retirees%s" % (n_files, n_lines, " (applique)" if apply else " (a sec)"))
