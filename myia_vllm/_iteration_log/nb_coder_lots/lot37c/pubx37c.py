"""pubx37c.py <cfg.json> parent | leaf <md> | show    (idempotent through <cfg>.state.json)

C# variant of pubx.py for the lot 37 (five leaves, Serre100 : SERRE-07, 16, 27, 30, 30b). Each source uses the
Python standard library for its computations; four of them draw ONE figure cell with `matplotlib`.
`matplotlib` has no qualified line on docs/reference/dotnet-ecosystem-map.md, so those four specs are
`from_scratch` accrétions (BCL only, inline SVG through the `PlotSvg` pattern of the merged twins) and carry
an EXECUTED specifier amorce ; the fifth (SERRE-30b, no figure) is a standard BCL-only port, also with an
EXECUTED amorce (the generator writes the amorce section for every C# spec).
Copy of pubx36c.py with the lot-37 paths and the per-target amorce/figure assertions.
"""
import json, re, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
C = Path(sys.argv[1]); cfg = json.loads(C.read_text(encoding="utf-8")); J = C.with_suffix(".state.json")
S = json.loads(J.read_text(encoding="utf-8")) if J.exists() else {"leaves": {}}
BOT = "🤖 Generated with [Claude Code](https://claude.com/claude-code)"
STATUS = "**Statut : [SPEC-DRAFT]** — relecture adjoint bienvenue ; depuis c0017 (a) elle ne bloque plus le portage."
CLONE = "D:/Production/nbcoder/coursia-tapis"      # read only : `origin/main` of the belt's clone (no fetch here)
LANE = "myia-ai-01:vllm"
AMORCE_AT = "sortie observée (exécutée le 30/12 sur le siège ai-01, noyau `.net-csharp`"
FIG_TARGETS = {  # les quatre pages a figure (matplotlib -> SVG inline, BCL seule)
    "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-07-zeros-fonctions-l-gaps-gue-CSharp.ipynb",
    "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-16-fonctions-l-dirichlet-progression-premiers-CSharp.ipynb",
    "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-27-pell-fermat-CSharp.ipynb",
    "MyIA.AI.Notebooks/SciencesCalcul/Mathematiques/Serre100/SERRE-30-fonction-partition-nombres-pentagonaux-CSharp.ipynb",
}


def save():
    J.write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")


def gh(m, p, d):
    t = C.with_name("_pl37c.json"); t.write_text(json.dumps(d))
    r = subprocess.run(["gh", "api", "--method", m, p, "--input", str(t), "--jq", "{number,html_url,id}"],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(r.stderr[:400])
    return json.loads(r.stdout)


def tree(p):
    return subprocess.run(["git", "-C", CLONE, "cat-file", "-e", "origin/main:" + p], capture_output=True).returncode == 0


def body():
    rows = []
    for x in cfg["leaves"]:
        v = S["leaves"].get(x["target"])
        rows.append(f"- {'#'+str(v['issue'])+' ' if v else '(fiche en préparation) '}{x['short']} — cible `{x['target']}`")
    return cfg["body"].replace("@@LEAVES@@", "\n".join(rows)) + "\n\n" + BOT + "\n"


def spec(md):
    L = Path(md).read_text(encoding="utf-8").replace("\r\n", "\n")
    src = re.search(r"- Source Python : `([^`]+)`", L).group(1)
    tgt = re.search(r"- Cible C# : `([^`]+)`", L).group(1)
    first = re.search(r"MyIA\.AI\.Notebooks/\S*?-CSharp\.ipynb", L).group(0)
    assert first == tgt, (first, tgt)
    assert any(x["target"] == tgt for x in cfg["leaves"]), tgt
    assert "## Cellules à porter" in L and "## Acceptation" in L and len(L.encode()) < 60000, "spec not finalised"
    assert not re.search(r"(?i)d:[/\\]|\.tmp", L), "local path in the spec"
    assert "Bibliothèques nommées avant l'écriture" in L and "bibliothèque standard .NET seule" in L \
        and "Dépendances : aucune" in L, "libraries"
    assert not re.search(r'#r "nuget|#load "', L), "a directive is required"
    assert "(_after_BCL_)" not in L, "marker left in the text (lot 35 defect)"
    # amorce : ecrite ET executee une fois sous `.net-csharp` (les cinq feuilles en ont une)
    assert "## Amorce du spécifieur" in L and AMORCE_AT in L, "amorce not executed"
    assert not re.search(r"<2 ou 3 déclarations|<la ou les lignes|<pages learn\.microsoft|sortie observée : <sortie>", L), \
        "amorce placeholder left"
    if tgt in FIG_TARGETS:
        # la figure n'est jamais typee « préambule » (la regle de l'import en tete du generateur)
        assert not re.search(r"^\| \d+ \| `import matplotlib[^\n]*\| préambule \|", L, re.M), "figure cell typed préambule"
        assert "display(new PlotSvg(svg.ToString()));" in L, "figure pattern"
    else:
        assert "PlotSvg" not in L, "a page without figure must not carry the figure pattern"
    blob = re.search(r"carnet source `([0-9a-f]{12})`", L).group(1)
    now = subprocess.run(["git", "-C", CLONE, "rev-parse", "origin/main:" + src], capture_output=True, text=True).stdout.strip()
    assert now.startswith(blob), ("source drifted", blob, now)
    assert not tree(tgt), "target exists"
    return L, src, tgt


A = sys.argv[2]
if A == "show":
    print(body()); print(json.dumps(S, ensure_ascii=False, indent=1))
if A == "check":     # lecture seule : les cinq brouillons passent-ils les assertions d'une feuille ?
    for md in sorted((C.parent / "draft").glob("*.md")):
        L, src, tgt = spec(str(md))
        assert tgt not in S["leaves"], ("deja publiee", tgt)
        r = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", 'q=repo:jsboige/CoursIA is:open "'
                            + tgt.split("/")[-1] + '" in:body,comments', "--jq", '.items[]|"\\(.number) \\(.title[0:110])"'],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit("search failed: " + r.stderr[:200])
        hits = [x for x in r.stdout.splitlines() if x.strip()]
        print("OK", md.name, len(L.encode()), "octets |", "figure" if tgt in FIG_TARGETS else "sans figure",
              "| issues ouvertes nommant la cible :", hits or "aucune")
if A == "parent" and "parent" not in S:
    r = gh("POST", "repos/jsboige/CoursIA/issues", {"title": cfg["title"], "body": body()})
    S["parent"] = r["number"]; save(); print("lot", r["html_url"])
if A == "leaf":
    L, src, tgt = spec(sys.argv[3]); PN = S["parent"]; v = S["leaves"].get(tgt)
    if not v:        # the target may already be named in another lane's issue (read it first)
        r = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", 'q=repo:jsboige/CoursIA is:open "'
                            + tgt.split("/")[-1] + '" in:body,comments', "--jq", '.items[]|"\\(.number) \\(.title[0:110])"'],
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise SystemExit("search failed: " + r.stderr[:200])
        hits = [x for x in r.stdout.splitlines() if int(x.split()[0]) not in {PN, *cfg.get("seen", [])}]
        if hits:
            raise SystemExit("target named elsewhere, read these first, then list them in cfg['seen']:\n" + "\n".join(hits))
        T = L.replace("#99999", f"#{PN}").split("\n"); b = "\n".join(T[1:]).strip("\n")
        assert "Spec portage C#" in T[0] and f"Parent : #{PN}" in b and "#99999" not in b
        r = gh("POST", "repos/jsboige/CoursIA/issues", {"title": T[0].strip(), "body": STATUS + "\n\n" + b + "\n\n" + BOT + "\n"})
        v = S["leaves"][tgt] = {"issue": r["number"], "src": src}; save(); print("leaf", r["html_url"]); time.sleep(1.5)
    if "claim" not in v:
        short = next(x["short"] for x in cfg["leaves"] if x["target"] == tgt); n = v["issue"]
        if tgt in FIG_TARGETS:
            quoi = ("accrétion C# « from scratch » de " + short + " — bibliothèque standard .NET seule, nommée dans la spec ; "
                    "la figure `matplotlib` de la source (une cellule) redessinée en SVG par le pattern `PlotSvg` ; "
                    "amorce du spécifieur exécutée une fois sous `.net-csharp`")
        else:
            quoi = ("portage C# standard de " + short + " — bibliothèque standard .NET seule, nommée dans la spec ; "
                    "aucune figure (la source n'en a pas) ; amorce du spécifieur exécutée une fois sous `.net-csharp`")
        r = gh("POST", f"repos/jsboige/CoursIA/issues/{n}/comments",
               {"body": f"[CLAIMED] lane {LANE} -- auto-approvisionnement (gel des carnets C# neufs levé le 25/12, décision "
                        f"du mainteneur relayée par le coordinateur ; lot #{PN}) : {quoi} -- "
                        f"paths: {tgt}\n\nLe tapis nb_coder construit et vérifie ce carnet, puis il est livré avec sa série en une seule PR. "
                        f"La réservation est posée sur cette feuille uniquement, jamais sur l'issue de lot #{PN} ; `[DELIVERED]` à l'atterrissage de la PR.\n\n{BOT}\n"})
        v["claim"] = r["id"]; save(); print("claimed", n); time.sleep(1.5)
    gh("PATCH", f"repos/jsboige/CoursIA/issues/{PN}", {"body": body()}); print("lot issue updated")
