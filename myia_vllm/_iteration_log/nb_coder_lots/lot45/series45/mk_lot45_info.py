import json
from pathlib import Path
base = Path(r"D:\vllm\.tmp\cyc1345\lot43")
body = (
 "Livraison du lot C# n°45 (deux jumeaux sur trois) — PR #36417, "
 "https://github.com/jsboige/CoursIA/pull/36417\n\n"
 "- ANALYSE-16-Krzyz-Coefficient-Conjecture-CSharp.ipynb : criticat independant `approve` (aucun constat), "
 "rejeu local dans un noyau .net-csharp neuf (8 cellules de code, 0 erreur, sorties identiques a celles du "
 "tapis), 17 portes du harnais vertes, inscription du cote C# dans le registre de parite + attestation 0003 "
 "de premiere main.\n"
 "- Echelles-08-Temperature-Echelles-Thermiques-CSharp.ipynb : idem (second tour, les trois constats du premier "
 "corriges), 18 portes vertes, porte figure-lost comprise.\n"
 "- VERIF-10-Conjecture-De-Vaught-CSharp.ipynb : grain en erreur `call-failed` sur un 429 du fournisseur "
 "(« Usage limit reached for 5 hour », reinitialisation a 14:54:03Z) — echec d'instrument, pas un defaut du "
 "carnet ; le harnais a reporte ce grain (`deferred`) et le remettra en file apres la reinitialisation. Le lot "
 "n'est donc pas marque `[DELIVERED]` : il reste nourrissable pour ce troisieme cible, et le marqueur de "
 "livraison complet viendra avec lui.\n\n"
 "Les douze fichiers de la serie sont nommes dans le corps de la PR ; deux gardes du depot (chaine de navigation, "
 "liens de navigation) sortent en rouge avec des sorties identiques octet pour octet a celles d'un worktree "
 "vierge sur origin/main : elles sont heritees, pas portees par cette serie."
)
(base / "lot45_info.json").write_text(json.dumps({"body": body}, ensure_ascii=False), encoding="utf-8")
print("ok")
