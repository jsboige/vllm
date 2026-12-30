"""fix_bodies.py [--apply] : deux corrections MESUREES sur des corps d'issues de lot deja publies.

#35740 (lot C# n°36) : (a) « 17 jumeaux Rust » -> 26 (recompte sur l'arbre 0626a7fd7f que le corps cite) ;
                       (b) la regle du generateur evoquee a l'envers (une page sans jumeau Rust est admissible en C#).
#35751 (lot C# n°37) : le motif d'ecart des neuf pages restantes, corrige sur leur code
                       (06 n'est pas un tirage : figure 3D et numpy ; 03 porte deux figures ; 23 tire via numpy).
Chaque ancienne chaine doit apparaitre EXACTEMENT une fois. L'ancien corps est conserve dans <issue>_before.md.
Sans --apply : essai a sec, rien n'est ecrit.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv
ROOT = Path("D:/vllm/.tmp/lot37c_pub_0100")
REPO = "repos/jsboige/CoursIA"

EDITS = {
    35740: [
        ("et **17 jumeaux Rust**.",
         "et **26 jumeaux Rust** (compte corrigé le 30/12 : 17 était un mauvais compte, recompté à 26 sur ce même arbre)."),
        ("Sur la série `Serre100` elle-même, les pages sans jumeau Rust (`SERRE-05`, `SERRE-27`, `SERRE-30`) sont "
         "écartées, faute de jumeau Rust de référence.",
         "Sur la série `Serre100` elle-même, `SERRE-27` et `SERRE-30` sont sans jumeau Rust : elles sont admissibles "
         "en C# et entrent dans le lot n°37 (#35751) — *corrigé le 30/12 : cette phrase les disait « écartées, faute "
         "de jumeau Rust de référence », la règle du générateur est l'inverse* ; `SERRE-05` est écartée pour ses "
         "cartes de chaleur `numpy`."),
        ("`SERRE-05`, `SERRE-27` et `SERRE-30` sont admissibles mais **sans jumeau Rust** sur `main` : le générateur "
         "épinglé refuse la spec tant que ce jumeau de référence n'existe pas.",
         "`SERRE-05`, `SERRE-27` et `SERRE-30` sont admissibles mais **sans jumeau Rust** sur `main`. *Corrigé le 30/12 : "
         "la phrase disait que le générateur épinglé refusait la spec tant que ce jumeau n'existe pas ; mesuré dans "
         "`nb_coder_blank_spec.check_refusals` (harnais `1a9ef9af`, lignes 892-899) : il refuse une spec **Rust** dont "
         "le jumeau C# n'est pas sur la référence, et une spec **C#** quand le jumeau Rust **est** sur la référence. "
         "`SERRE-07`, `16`, `27` et `30` entrent donc dans le lot n°37 (#35751).*"),
    ],
    35751: [
        ("- **Après ce lot, la série n'a plus de candidat C# à bibliothèque standard** : les neuf pages qui resteront "
         "sans jumeau C# (01, 03, 05, 06, 10, 11, 23, 24, 31 — mesure du 30/12 sur leur code) ont toutes un motif mesuré "
         "d'écart : tirage aléatoire (06, 11, 23, 24), lecture du disque et sous-processus (01), `mpl_toolkits` et trois "
         "figures (03), `scipy` et horloge (10), figure en carte de chaleur `numpy` (05), figure 3D (31). Le réservoir "
         "C# de la série s'épuise avec ce lot.",
         "- **Après ce lot, la série n'a plus de page qui rentre dans la forme des lots C# de la série** (bibliothèque "
         "standard .NET seule, au plus une figure 2D redessinée en SVG) : les neuf pages qui resteront sans jumeau C# "
         "(01, 03, 05, 06, 10, 11, 23, 24, 31) ont chacune un motif mesuré sur leur code (30/12) : tirage aléatoire "
         "(11, 23, 24), sous-processus et lecture du disque (01), `mpl_toolkits` 3D et deux figures (03), solveur "
         "`scipy` et horloge (10), cartes de chaleur `numpy` (05), figure 3D et `numpy` (06, 31). Aucune n'est écartée "
         "pour toujours : chacune demande une tolérance, une graine ou une figure que ces lots ne portent pas."),
    ],
}


def gh(method, path, payload_file=None, jq=True):
    cmd = ["gh", "api", "-X", method, path]
    if payload_file:
        cmd += ["--input", str(payload_file)]
    if jq:
        cmd += ["--jq", "{number,html_url,id}"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"{method} {path}: {r.stderr[:400]}")
    return r.stdout


def get_body(n):
    """Le corps exact : JSON complet de l'issue, analyse (jamais le corps imprime par --jq, qui ajoute une fin de ligne)."""
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


for n, edits in (EDITS.items() if __name__ == "__main__" else ()):
    body = get_body(n)
    (ROOT / f"issue_{n}_before.md").write_text(body, encoding="utf-8", newline="")
    new = body
    for old, rep in edits:
        c = new.count(old)
        assert c == 1, (n, c, old[:80])
        new = new.replace(old, rep)
    (ROOT / f"issue_{n}_after.md").write_text(new, encoding="utf-8", newline="")
    print(f"#{n} : {len(edits)} correction(s), {len(body.encode())} -> {len(new.encode())} octets, fin {body[-22:]!r}"
          + ("" if APPLY else "  (essai a sec)"))
    if APPLY:
        p = ROOT / f"_fix_{n}.json"
        p.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8")
        gh("PATCH", f"{REPO}/issues/{n}", p)
        back = get_body(n)
        for _old, rep in edits:
            assert rep in back, (n, "correction absente après PATCH", rep[:60])
        assert back == new, (n, "corps relu different du corps envoye", len(back), len(new))
        print(f"#{n} : PATCH relu, {len(back.encode())} octets, corps relu identique au corps envoye, "
              f"{time.strftime('%H:%M:%SZ', time.gmtime())}")
