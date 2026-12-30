"""amend_35752_35755.py [--apply] : ajoute aux deux feuilles rejetees du lot C# n°37 la regle
manquante, chacune d'elles mesuree sur le verdict du critique du 30/12 :

  #35752 (SERRE-07, zéros des fonctions L) : verdict `reject` du 30/12 02:40:39Z (4e tentative,
    run issue-35752-8fa2cbda) — finding c2 (majeur) : la correction de `Sci` est incomplete ; le
    format `"E"` de .NET ecrit l'exposant sur TROIS chiffres (`1.7E-009`, `3.2E-015`, `4E-015`,
    `1E-014` — mesure pwsh 7.6.11 / .NET 10, culture invariante, 30/12 02:47Z) alors que la
    source Python l'ecrit sur DEUX chiffres au moins, en minuscule (`1.7e-09`, `3.2e-15`, `4e-15`,
    `1e-14`, `1.23e+100` — mesure Python 3.14.3) ; les sorties de la source sont donc mal
    reproduites (`3.2e-015` au lieu de `3.2e-15`, `1.7e-009`, `4e-015`, `1e-014`).
  #35755 (SERRE-30, fonction de partition) : verdict `reject` du 30/12 02:33:37Z (3e tentative,
    run issue-35755-1e2b47ae) — findings c13 et c15 (majeurs) : des constantes RECOPIEES de la
    sortie du jumeau Python restent dans le carnet (`vals[0] == 1`, `vals[100] == 190569292`,
    `maxVal == 190569292`, et trois `ExigeProche` a `6.54`, `4.57`, `3.20`), alors que
    l'Acceptation l'interdit.

Chaque feuille recoit aussi la regle generique des stubs (`null`, markdown `null`, `BigInteger`),
qui figurait deja dans les deux makeurs mais pas dans ces deux corps (publies avant qu'elle ne
soit mesuree sur SERRE-02).

Le script insere les puces APRES la puce des stubs (une seule occurrence) et relit les corps
apres PATCH. Sans --apply : essai a sec.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APPLY = "--apply" in sys.argv
ROOT = Path("D:/vllm/.tmp/cyc30a")
REPO = "repos/jsboige/CoursIA"

ANCHOR = ("- Les exercices de la source deviennent des stubs compilables et exécutables sans "
          "erreur volontaire, `// TODO etudiant`, sans solution et sans indice AJOUTÉ : les "
          "consignes et les indices écrits dans la source sont conservés.\n")

STUB_RULE = (
    "- **Stub sans résultat, markdown et portée arithmétique (règle mesurée le 30/12 sur la page "
    "SERRE-02, trois refus du critique)** : une fonction de la source dont le squelette rend "
    "`None` donne un stub C# qui rend **`null`** — type nullable (`long?`, `BigInteger?`), jamais "
    "`0` ni une autre valeur inventée ; la cellule markdown de l'exercice nomme les cases vides "
    "du carnet C# (« `null` »), jamais `None` ; les **lignes imprimées** restent celles de la "
    "source, mot pour mot, y compris celles qui contiennent le mot `None` ; et tout produit "
    "intermédiaire qui peut dépasser `long.MaxValue` (9,22×10^18) — par exemple deux résidus "
    "modulo `p^N` quand `p^N` dépasse ≈ 3,04×10^9 — se calcule en `BigInteger` : un débordement "
    "`long` est silencieux et donne un résultat faux.\n"
)

RULES = {
    35752: (
        "- **Format scientifique : l'exposant se réécrit (règle mesurée le 30/12 02:47Z sur ce "
        "siège, après le refus du critique sur cette page)** : en .NET, le format `\"E\"` écrit "
        "l'exposant sur **trois chiffres** — `1.7E-009`, `3.2E-015`, `4E-015`, `1E-014` (mesuré : "
        "pwsh 7.6.11, .NET 10.0.16, culture invariante) — alors que la source Python écrit "
        "l'exposant sur **deux chiffres au moins**, en minuscule et sans zéro initial : `1.7e-09`, "
        "`3.2e-15`, `4e-15`, `1e-14`, `1.23e+100` (mesuré : Python 3.14.3). Le jumeau C# doit donc "
        "**reformater l'exposant lui-même** : séparer la mantisse et l'exposant, réécrire "
        "l'exposant sans zéro initial (au moins deux chiffres, `+` devant un exposant positif comme "
        "Python) et la lettre en minuscule `e`. Un remplissage de zéros (`\"E\" + n`, `PadLeft`) ne "
        "suffit pas : le format .NET fournit déjà trois chiffres, et c'est ce qui a produit "
        "`3.2e-015`, `1.7e-009`, `4e-015`, `1e-014` au lieu de `3.2e-15`, `1.7e-09`, `4e-15`, "
        "`1e-14`. Les **lignes imprimées** sont EXACTEMENT celles de la source, et le formateur "
        "lui-même est vérifié par un `Exige` sur un exposant à un seul chiffre significatif (une "
        "valeur de l'ordre de `1e-9`), pas seulement sur les valeurs de la source.\n"
    ),
    35755: (
        "- **Aucune constante recopiée de la sortie du jumeau Python (règle mesurée le 30/12 "
        "02:33Z, refus du critique sur cette page)** : l'Acceptation l'interdit déjà (« chaque "
        "quantité que la source affiche est CALCULÉE et AFFICHÉE […] jamais comparée en dur à une "
        "valeur du jumeau Python », « pas d'assertion contre une sortie du jumeau ») ; le portage "
        "l'enfreint encore : la cellule 13 compare `vals[0] == 1`, `vals[100] == 190569292` et "
        "`maxVal == 190569292`, la cellule 15 compare trois écarts calculés à `6.54`, `4.57` et "
        "`3.20` — exactement les valeurs affichées par la source. Ces constantes **disparaissent** : "
        "ni comparaison, ni valeur par défaut, ni tolérance nommée qui recopie une sortie de la "
        "source (une tolérance de mesure, par exemple `1e-5`, reste une tolérance : ce qui est "
        "interdit, c'est la VALEUR affichée par la source). Chaque valeur affichée est contrôlée "
        "par une **seconde voie calculée** — un autre algorithme (ici la programmation dynamique, "
        "qui recalcule les 101 valeurs, comparée par séquences) — ou par une **propriété "
        "mathématique** (signe, monotonie, ordre de grandeur) ; si aucune seconde route n'existe "
        "pour une valeur, cette valeur est calculée et affichée, et rien d'autre n'est écrit.\n"
    ),
}


def get_body(n):
    r = subprocess.run(["gh", "api", "-X", "GET", f"{REPO}/issues/{n}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"GET {n}: {r.stderr[:300]}")
    return json.loads(r.stdout)["body"].replace("\r\n", "\n")


for issue in (35752, 35755):
    body = get_body(issue)
    (ROOT / f"spec_{issue}_before.md").write_text(body, encoding="utf-8", newline="")
    assert body.count(ANCHOR) == 1, (issue, "ancre", body.count(ANCHOR))
    assert "Format scientifique : l'exposant" not in body and "Aucune constante recopiée" not in body
    added = STUB_RULE + RULES[issue]
    new = body.replace(ANCHOR, ANCHOR + added)
    (ROOT / f"spec_{issue}_after.md").write_text(new, encoding="utf-8", newline="")
    print(f"#{issue} : 2 puces ajoutees | {len(body.encode())} -> {len(new.encode())} octets"
          + ("" if APPLY else "  (essai a sec)"))
    if APPLY:
        p = ROOT / f"_spec_{issue}.json"
        p.write_text(json.dumps({"body": new}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["gh", "api", "-X", "PATCH", f"{REPO}/issues/{issue}", "--input", str(p),
                            "--jq", "{number,html_url}"], capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit(f"PATCH {issue}: {r.stderr[:300]}")
        back = get_body(issue)
        assert back == new, (issue, "corps relu different", len(back), len(new))
        print(f"#{issue} : PATCH relu, corps identique, {time.strftime('%H:%M:%SZ', time.gmtime())}")
