# F3, passe 2 — élève n° 3, SenseNova-Loop-9B (siège `myia-po-2025:vllm`)

Issue jsboige/vllm #1030 : peut un petit modèle prédire la sortie exacte d'une cellule d'un carnet Jupyter ?
Ce dossier est la passe du siège po-2025 (moteur mini `:5003`, SenseNova-Loop-9B). Elle lit les mêmes cinq
cellules que la passe 1 de po-2028 et la passe 2 de po-2026, avec les prompts de po-2026 à l'octet près.

| fichier | rôle |
| --- | --- |
| `PREREGISTRATION-F3-PASS2-SENSENOVA.md` | la règle, écrite avant tout appel (cellules, oracle, bras, égalité, lectures, arrêts) |
| `RESULTS-F3-PASS2-SENSENOVA.md` | les résultats et leur lecture |
| `scripts/f3_pass_sensenova.py` | le lanceur : `selftest`, `oracle`, `prompts`, `play`, `report` |
| `F3-PASS2SEN/oracle.json` | sortie fraîche du carnet, exécuté deux fois dans un noyau neuf |
| `F3-PASS2SEN/prompts.sha256`, `F3-PASS2SEN/prompts/cell-N.txt` | les cinq prompts et leurs empreintes |
| `F3-PASS2SEN/sensenova-pass2-arm{A,B}.jsonl` | un enregistrement par appel : prompt, réponse brute, raisonnement, jetons, verdict |
| `F3-PASS2SEN/sensenova-pass2-arm{A,B}.jsonl.meta.json` | conditions de chaque lancement (empreintes, moteur, mémoire du siège) |
| `F3-PASS2SEN/sensenova-pass2-report.json` | les comptes des deux bras |

## Reprendre la mesure

Le carnet n'est pas dans ce dépôt : `MyIA.AI.Notebooks/Sudoku/Sudoku-01-Backtracking-Python.ipynb`
(jsboige/CoursIA, blob `504337b6514e84fd346f34dd003208991126718c`), avec son dossier `Sudoku/` à côté.

```
python -I scripts/f3_pass_sensenova.py oracle --nb <carnet> --commit 51697cc5a27ab2d84efbdb9281f62af351a4173e --reference-oracle <oracle de po-2026> --out F3-PASS2SEN/oracle.json
python -I scripts/f3_pass_sensenova.py prompts --nb <carnet> --oracle F3-PASS2SEN/oracle.json --outdir F3-PASS2SEN/prompts
python -I scripts/f3_pass_sensenova.py play --nb <carnet> --oracle F3-PASS2SEN/oracle.json --prompts F3-PASS2SEN/prompts.sha256 --arm sensenova-free --out F3-PASS2SEN/<nouveau fichier>.jsonl
python -I scripts/f3_pass_sensenova.py report F3-PASS2SEN/sensenova-pass2-armA.jsonl F3-PASS2SEN/sensenova-pass2-armB.jsonl --json F3-PASS2SEN/sensenova-pass2-report.json
```

`play` refuse d'écrire sur un fichier qui existe, et s'arrête avant tout appel si un prompt ne porte pas
l'empreinte attendue, si l'oracle n'est pas valide ou si le modèle n'est pas servi. La clé du moteur est lue
dans l'environnement du conteneur, en mémoire, jamais affichée. Sous `python -I`, le lanceur remet lui-même
le dossier des paquets utilisateur dans le chemin d'importation (`nbformat`, `nbclient` y sont installés).
