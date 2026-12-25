# -*- coding: utf-8 -*-
"""Veille amont vLLM — le service léger SCHÉDULÉ du siège po-2028:vllm.

Ce que ce service est : toutes les N heures, il lit les **nouveaux** tickets et
pull requests de `vllm-project/vllm` (REST, jamais GraphQL) et fait **classer**
chacun par le harnais voltron dans une taxonomie fermée de notre pile
(quantification, WSL2, Qwen, décodage spéculatif, cache KV). Le gate du contrat
`classify` exige que la classe appartienne à la taxonomie **et** que la ligne
justificative soit recopiée mot pour mot depuis le texte : la sortie est donc
vérifiable mécaniquement, pas une opinion.

Ce qu'il n'est pas : une sonde de vie (`verify_service.py` couvre ça) ni une
mesure d'adoption. Un appel de ce service est du TRAVAIL : il porte son propre
`X-Voltron-Caller`, `po-2028:vllm:veille`, donc il apparaît dans `by_caller`
sous un nom distinct des consommateurs externes — le compteur d'adoption reste
lisible sans mélange. Aucun `X-Voltron-Probe` ici : ce n'est pas une mesure.

Pourquoi cette forme plutôt qu'une autre (les deux options, et le critère) :

  A. tendance de banc périodique (rejouer les contrats et publier latence +
     conformité). Rejetée : c'est une **sonde** déguisée, elle ne produit aucun
     travail nouveau, et le cycle de vigie mesure déjà 7/7 toutes les 6 h.
  B. tâche de contenu sur un matériau qui évolue sans moi — retenue.
     Critère appliqué : (i) l'artefact est lu par quelqu'un (le cycle du siège
     et la lane prod ai-01:vllm) ; (ii) la sortie est **mécaniquement
     vérifiable** (gate) et non un jugement ; (iii) la source évolue sans moi
     (le dépôt amont) ; (iv) coût borné (REST + quelques secondes de moteur) ;
     (v) l'échec est bruyant. A échoue (i) et (iii) ; B passe les cinq.
     Le trou qu'il comble est nommé dans CLAUDE.md (§ 05/11 : « la surveillance
     n'avait aucun volet veille amont »).

Mesure honnête : la **justesse de la classification n'est pas mesurée** (pas de
vérité terrain) — la sortie est donc une **liste de candidats**, chacun avec sa
preuve verbatim, pas un verdict. Ce que le service mesure de lui-même : taux
`ok`, répartition par classe, part de `unrelated`.

Usage :
    python -I voltron_upstream_watch.py --max-items 20
    python -I voltron_upstream_watch.py --dry-run --max-items 10   # aucun appel moteur
    python -I voltron_upstream_watch.py --reset-bootstrap          # repart du curseur = max actuel
    python -I voltron_upstream_watch.py --base http://192.168.0.54:5029

Sorties (jamais dans un dépôt) : `--out-dir` (défaut
`D:\\vllm-data\\bench\\seat-po2028\\veille`) reçoit `state.json`, `digest.jsonl`
(une ligne par ticket traité) et `latest.md` (le résumé à publier).

Codes de sortie : 0 = passage fait (même sans nouveauté, `nouveaux=0`),
1 = panne (gh, moteur, écriture, refus HTTP) — l'état n'avance pas au-delà du
dernier item traité, donc rien n'est perdu ; un refus systématique du service
(brûler le lot à `rc=0`) est une panne, pas un passage ; 2 = premier passage
(curseur initialisé, aucun appel).
"""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = "vllm-project/vllm"
CALLER = "po-2028:vllm:veille"
ENV_DEFAULT = r"D:\vllm-data\bench\v2_service.env"
OUT_DEFAULT = r"D:\vllm-data\bench\seat-po2028\veille"
BASE_DEFAULT = "http://127.0.0.1:5029"
BODY_CHARS = 1500          # par ticket : au-delà, le prompt perd le titre utile
MAX_ITEMS_DEFAULT = 20

# Taxonomie FERMÉE — l'ordre est celui du prompt, les libellés sont comparés à
# l'identique par le gate (`classe ∈ classes`). « unrelated » en tête et
# définitions restrictives : mesuré le 24/12 sur deux lots de 80 tickets
# étiquetés à la main, la précision passe de 54-55 % à 60-70 % sans manqué.
CLASSES = ["unrelated", "quantization", "wsl2", "qwen", "spec-dec", "kv-cache"]
CLASS_DEFINITIONS = {
    "quantization": "ONLY if the ticket is about quantized weights or quantized KV "
                    "(AWQ, GPTQ, FP8, NVFP4, MXFP, W4A16, W8A16, compressed-tensors, "
                    "Marlin, TurboQuant)",
    "wsl2": "ONLY if the ticket mentions WSL2, a Windows host, GPU paravirtualization, "
            "UVA or pinned memory",
    "qwen": "ONLY if the ticket names a Qwen model or GDN",
    "spec-dec": "ONLY if the ticket is about speculative decoding: draft model, MTP, EAGLE, "
                "DFlash, DSpark, n-gram",
    "kv-cache": "ONLY if the ticket is about the KV cache: its size, offload, tiering, "
                "prefix caching, KV connectors",
    "unrelated": "DEFAULT, the most frequent answer. Choose it for other models (MiniMax, "
                 "Kimi, GLM, DeepSeek, Mistral), ROCm, XPU, tool or reasoning parsers, "
                 "Rust frontend, CI, multimodal, recipes, unless one of the rules above "
                 "clearly applies",
}

# Mots du TITRE qui suffisent à désigner un ticket, sans modèle. Mesuré sur les
# mêmes 160 tickets : 56 désignations justes sur 57. « connector » seul a été retiré
# ensuite : aucun des 201 titres du corpus d'évaluation n'en changeait de classe.
# L'ordre départage un titre qui répond à plusieurs règles.
TITLE_RULES = [
    ("spec-dec", r"spec(ulative)?[ -]dec|\bmtp\b|\beagle|dflash|dspark|\bdraft|n-gram"),
    ("kv-cache", r"\bkv\b|offload|prefix[ -]cach|\btiering\b"),
    ("quantization", r"\bawq\b|gptq|\bfp8\b|nvfp4|mxfp|quant|compressed[ -]tensors|"
                     r"marlin|w4a16|w8a16|\bint8\b"),
    ("qwen", r"qwen|\bgdn\b"),
    ("wsl2", r"wsl|\bwindows\b|\buva\b|pinned[ -]memory|pin[ -]memory|paravirt"),
]


def title_class(title):
    """Classe désignée par les mots du titre, ou chaîne vide."""
    for cls, pattern in TITLE_RULES:
        if re.search(pattern, title or "", re.I):
            return cls
    return ""


def read_key(env_path):
    """Lit la clé entrante par regex ; ne l'imprime JAMAIS (empreinte seule)."""
    key = ""
    try:
        with io.open(env_path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"^VOLTRON_INBOUND_KEY=(.*)$", line.strip())
                if m:
                    key = m.group(1).strip().strip('"').strip("'")
                    break
    except Exception:
        return "", ""
    fp = hashlib.sha256(key.encode()).hexdigest()[:12] if key else ""
    return key, fp


def http_json(method, url, body=None, headers=None, timeout=120, key=""):
    h = dict(headers or {})
    if key and "Authorization" not in h:
        h["Authorization"] = "Bearer %s" % key
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, raw, time.time() - t0
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace"), time.time() - t0


def _gh_page(page, limit):
    """Une page REST de `vllm-project/vllm` (issues + PR), du plus récent au plus ancien."""
    jq = ('[.[] | {number, title, created_at, html_url, is_pr: has("pull_request"), '
          'body: (.body // "")}]')
    cmd = ["gh", "api",
           "repos/%s/issues?state=all&sort=created&direction=desc&per_page=%d&page=%d"
           % (REPO, limit, page),
           "--jq", jq]
    out = subprocess.run(cmd, capture_output=True, timeout=120,
                         encoding="utf-8", errors="replace")   # jamais cp1252 : titres amont en UTF-8
    raw = (out.stdout or "").strip()
    if out.returncode != 0:
        raise RuntimeError("gh api a échoué (rc=%d) : %s"
                           % (out.returncode, (out.stderr or "").strip()[:300]))
    if not raw:
        # un stdout vide n'est PAS « aucun nouvel item » : c'est une lecture manquée
        raise RuntimeError("gh api n'a rien rendu (stdout vide) : %s"
                           % (out.stderr or "").strip()[:300])
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise RuntimeError("réponse gh illisible : %s" % exc)


def gh_items(last_number=None, limit=100, max_pages=10):
    """Nouveaux items amont, du plus récent au plus ancien, paginés jusqu'au curseur.

    Une seule page de 100 laissait un trou **permanent** dès que plus de 100
    items arrivaient entre deux passages (relevé par la revue du 04/12) : le
    curseur sautait par-dessus les non lus, qui n'étaient jamais classés. On
    descend donc les pages jusqu'à couvrir `last_number`. Si le plafond de
    pages est atteint sans l'atteindre, c'est une panne bruyante (rc=1, curseur
    inchangé) — jamais un saut silencieux.
    """
    items, seen = [], set()
    for page in range(1, max_pages + 1):
        batch = _gh_page(page, limit)
        for it in batch:
            n = int(it.get("number", 0))
            if n not in seen:
                seen.add(n)
                items.append(it)
        if len(batch) < limit:
            return items            # fin du flux
        if last_number is None:
            return items            # premier passage : le sommet suffit
        if batch and min(int(it.get("number", 0)) for it in batch) <= int(last_number):
            return items            # le curseur est couvert : rien de plus ancien ne compte
    raise RuntimeError("gh api : %d pages de %d sans atteindre le curseur #%s — "
                       "trou potentiel, rien n'est avancé" % (max_pages, limit, last_number))



def select_new(items, last_number, max_items):
    """Items strictement au-dessus du curseur, du plus ancien au plus récent."""
    fresh = [it for it in items if int(it.get("number", 0)) > int(last_number)]
    fresh.sort(key=lambda it: int(it.get("number", 0)))
    return fresh[:max_items], max(0, len(fresh) - max_items)


MIN_BODY_FOR_PROOF = 40
EVIDENCE_PREFIX = "> "     # marque les lignes du corps recevables comme preuve
MIN_EVIDENCE_CHARS = 20    # en deçà, une ligne ne prouve rien
LINE_CHARS = 200           # une ligne plus longue se recopie mal : on la coupe
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_CHECKBOX = re.compile(r"^[-*] \[[ xX]\]")


def collapse(text):
    return re.sub(r"\s+", " ", (text or "").strip())


def body_text(item):
    return collapse(item.get("body"))


def evidence_body_lines(item):
    """Lignes du corps recevables comme preuve, bornées à BODY_CHARS au total.

    Écartés : commentaires HTML, titres markdown et cases à cocher (texte du
    gabarit de PR, pas du ticket), lignes trop courtes, lignes qui répètent le
    titre. Une ligne longue est coupée à un mot : son début reste verbatim.
    """
    title = collapse(item.get("title"))
    out, used = [], 0
    for raw in _HTML_COMMENT.sub("", item.get("body") or "").splitlines():
        ln = collapse(raw)
        if (len(ln) < MIN_EVIDENCE_CHARS or ln.startswith("#") or ln.startswith("```")
                or _CHECKBOX.match(ln) or (title and title in ln)):
            continue
        if len(ln) > LINE_CHARS:
            head = ln[:LINE_CHARS]
            ln = head.rsplit(" ", 1)[0] if " " in head[MIN_EVIDENCE_CHARS:] else head
        if used + len(ln) > BODY_CHARS:
            break
        out.append(ln)
        used += len(ln)
    return out


def task_data(item, strict=False):
    """Titre en tête (c'est lui qui classe), corps borné ensuite.

    `strict` envoie le corps en lignes préfixées, pour restreindre la preuve à
    ces lignes (`evidence_prefixes`, gate d'égalité). Aucune consigne n'entre
    dans `data` : tout ce qui s'y trouve est recopiable comme preuve, et la
    consigne placée en tête l'était dans 1 120 des 1 534 reprises retenues
    entre le 04/12 et le 24/12.
    """
    title = (item.get("title") or "").strip()
    kind = "PR" if item.get("is_pr") else "issue"
    head = "%s #%s : %s" % (kind, item.get("number"), title)
    if strict:
        return "\n".join([head] + [EVIDENCE_PREFIX + ln for ln in evidence_body_lines(item)])
    return head + "\n" + body_text(item)[:BODY_CHARS]


def payload_for(item, strict=False):
    payload = {
        "type": "classify",
        "data": task_data(item, strict=strict),
        "classes": CLASSES,
        "class_definitions": CLASS_DEFINITIONS,
    }
    if strict:
        payload["evidence_prefixes"] = [EVIDENCE_PREFIX]
    return payload


TRANSPORT_STAGES = ("engine-down", "engine-error", "failed")


def is_transport_failure(stage):
    """Un refus de transport n'est pas une classification ratée.

    Relevé par la revue du 04/12 : un 401/500 rendu par le service porte
    `{"error": …}` — ni `ok` ni `stage` — donc l'ancien code le lisait
    `stage="failed"`, continuait, avançait le curseur et rendait `rc=0` : le
    lot entier était brûlé en silence. Toute panne de transport interrompt le
    passage sans avancer l'état.
    """
    return bool(stage) and (stage.startswith("http-") or stage in TRANSPORT_STAGES)


def parse_result(resp):
    """Rend (classe, ligne_cle, stage, detail) — sans jamais lever."""
    stage = resp.get("stage", "")
    # le service rend `detail` sur un verdict, `error` sur un refus HTTP
    detail = str(resp.get("detail") or resp.get("error") or "")[:200]

    if not resp.get("ok"):
        return "", "", stage or "failed", detail
    answer = resp.get("answer") or ""
    try:
        obj = json.loads(answer)
    except Exception:
        m = re.search(r"\{.*\}", answer, re.S)
        try:
            obj = json.loads(m.group(0)) if m else {}
        except Exception:
            obj = {}
    return (str(obj.get("classe") or ""), str(obj.get("ligne_cle") or ""),
            stage or "a", detail)


def header_line(item):
    return "%s #%s : %s" % ("PR" if item.get("is_pr") else "issue",
                            item.get("number"), (item.get("title") or "").strip())


def proof_quality(ligne, item):
    """La preuve vient-elle du CORPS ? Sinon : titre recopié, ou autre chose.

    Mesuré au premier passage réel (04/12) : sur 12 tickets, 3 preuves acceptées par
    le gate n'étaient que l'écho de la ligne de titre (« PR #71826 : [Core] … »).
    Le gate du contrat ne peut pas le distinguer — la sous-chaîne est valide. On le
    marque donc ici, mécaniquement, plutôt que de le présenter comme une preuve.
    `corps` exige que la ligne soit dans le corps du ticket : « tout ce qui n'est
    pas le titre » comptait aussi une consigne ou un libellé recopié.
    """
    lg = re.sub(r"\s+", " ", (ligne or "").strip())
    if not lg:
        return "absente"
    title = re.sub(r"\s+", " ", (item.get("title") or "").strip())
    # écho de la ligne de titre, ou du titre seul recopié sans son préfixe
    if lg in re.sub(r"\s+", " ", header_line(item)) or (title and title in lg):
        # sans corps il n'y a rien d'autre à recopier : ce n'est pas une faiblesse du modèle
        return "titre" if len(body_text(item)) >= MIN_BODY_FOR_PROOF else "vide"
    if lg in body_text(item) or lg in collapse(_HTML_COMMENT.sub("", item.get("body") or "")):
        return "corps"
    return "hors_corps"


MARKS = {"titre": " ⟨preuve = titre, à confirmer⟩",
         "vide": " ⟨corps vide : le titre est la seule preuve possible⟩",
         "hors_corps": " ⟨preuve hors du corps, à confirmer⟩"}


def _grouped(rows, key):
    """Lignes d'une liste de candidats, groupées par classe dans l'ordre fermé."""
    out = []
    for cls in CLASSES:
        group = [r for r in rows if key(r) == cls]
        if not group:
            continue
        out += ["", "**%s** (%d)" % (cls, len(group))]
        for r in group:
            proof = " — preuve : « %s »" % r["ligne"][:110] if r.get("ligne") else ""
            out.append("- %s#%d %s%s%s"
                       % ("PR" if r["is_pr"] else "issue", r["number"], r["title"][:110],
                          proof, MARKS.get(r.get("preuve"), "")))
    return out


def render_markdown(records, meta):
    """Résumé publiable : les candidats d'abord, le bruit compté ensuite.

    Deux listes, parce qu'elles n'ont pas la même valeur : les tickets désignés
    par leur titre (presque tous justes), puis ceux que seul le modèle retient
    (presque tous du bruit, gardés comme filet).
    """
    hinted = [r for r in records if title_class(r.get("title"))]
    model_only = [r for r in records if not title_class(r.get("title"))
                  and r["classe"] not in ("", "unrelated")]
    relevant = hinted + model_only
    unrelated = [r for r in records
                 if r["classe"] == "unrelated" and not title_class(r.get("title"))]
    failed = [r for r in records if not r["classe"] and not title_class(r.get("title"))]
    weak = [r for r in relevant if r.get("preuve") == "titre"]
    empty = [r for r in relevant if r.get("preuve") == "vide"]
    foreign = [r for r in relevant if r.get("preuve") == "hors_corps"]
    lines = ["### Veille amont vLLM — %d ticket(s) classé(s), %d retenu(s) pour notre pile"
             % (len(records), len(relevant))]
    if hinted:
        lines += ["", "#### Désignés par le titre (%d)" % len(hinted)]
        lines += _grouped(hinted, lambda r: title_class(r.get("title")))
    if model_only:
        lines += ["", "#### Retenus par le modèle seul, à vérifier (%d)" % len(model_only)]
        lines += _grouped(model_only, lambda r: r["classe"])
    lines.append("")
    lines.append("Écartés : %d `unrelated`, %d non classés. Fiabilité mesurée le 24/12 sur "
                 "160 tickets étiquetés à la main (un seul juge) : première liste 56 justes "
                 "sur 57, seconde 1 utile sur 35. Des candidats, pas un verdict."
                 % (len(unrelated), len(failed)))
    if weak:
        lines.append("Preuves faibles : **%d sur %d** ne recopient que la ligne de titre même "
                     "après reprise — le gate les accepte, elles ne prouvent rien du corps."
                     % (len(weak), len(relevant)))
    if foreign:
        lines.append("Preuves hors du corps : **%d sur %d** — ni le titre ni une phrase du "
                     "ticket." % (len(foreign), len(relevant)))
    if empty:
        lines.append("Corps vide : **%d sur %d** — rien d'autre à recopier que le titre."
                     % (len(empty), len(relevant)))
    redone = sum(1 for r in records if r.get("reprise"))
    if redone:
        lines.append("Reprises (preuve restreinte aux lignes du corps, sur preuve faible uniquement) : **%d** — "
                     "la classe peut avoir changé à la reprise." % redone)
    if failed:
        for r in failed[:5]:
            lines.append("- non classé : %s#%d — %s (%s)"
                         % ("PR" if r["is_pr"] else "issue", r["number"],
                            r["title"][:80], r["stage"]))
    lines.append("")
    lines.append("_Service `voltron_upstream_watch` · appelant `%s` · passage %s · %s_"
                 % (CALLER, meta.get("run_at", ""),
                    "PASSAGE DE VALIDATION, hors compteur d'adoption"
                    if meta.get("probe") else
                    "travail interne compté sous son propre nom, à part de l'adoption externe"))
    return "\n".join(lines)


def write_atomic(path, text):
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--env-file", default=ENV_DEFAULT)
    ap.add_argument("--out-dir", default=OUT_DEFAULT)
    ap.add_argument("--max-items", type=int, default=MAX_ITEMS_DEFAULT)
    ap.add_argument("--dry-run", action="store_true", help="aucun appel moteur, aucune écriture")
    ap.add_argument("--probe", action="store_true",
                    help="passage de VALIDATION : en-tête X-Voltron-Probe, hors compteur")
    ap.add_argument("--render-only", action="store_true",
                    help="re-rend latest.md depuis digest.jsonl, sans gh ni moteur")
    ap.add_argument("--reset-bootstrap", action="store_true",
                    help="pose le curseur au maximum actuel et sort (2)")
    ap.add_argument("--bootstrap-window", type=int, default=0,
                    help="au premier passage, recule le curseur de N pour classer les N "
                         "derniers items tout de suite (défaut 0 = ne rien reclasser)")
    args = ap.parse_args(argv)

    # Une tâche planifiée redirige la sortie : sans ça, Windows encode en cp1252 et
    # les accents deviennent des U+FFFD dans les journaux.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    os.makedirs(args.out_dir, exist_ok=True)
    state_path = os.path.join(args.out_dir, "state.json")
    state = {}
    if os.path.exists(state_path):
        try:
            with io.open(state_path, encoding="utf-8") as f:
                state = json.load(f)
        except Exception:
            state = {}

    key, fp = read_key(args.env_file)
    print("empreinte de la cle entrante : %s" % (fp or "-"))

    if args.render_only:
        src = os.path.join(args.out_dir, "digest.jsonl")
        if not os.path.exists(src):
            print("PANNE : %s absent, rien à rendre" % src)
            return 1
        recs = [json.loads(l) for l in io.open(src, encoding="utf-8").read().splitlines() if l.strip()]
        recs = recs[-max(1, args.max_items):] if args.max_items else recs
        for r in recs:
            r.setdefault("preuve", proof_quality(r.get("ligne", ""),
                                                 {"is_pr": r.get("is_pr"), "number": r["number"],
                                                  "title": r.get("title", "")}))
        write_atomic(os.path.join(args.out_dir, "latest.md"),
                     render_markdown(recs, {"run_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                   time.gmtime())}) + "\n")
        print("re-rendu depuis %d enregistrement(s)" % len(recs))
        return 0

    try:
        # on descend jusqu'au curseur : une page de 100 sautait les non lus au-delà
        items = gh_items(state.get("last_number"))
    except Exception as exc:
        print("PANNE gh : %s" % exc)
        return 1
    if not items:
        print("nouveaux=0 (gh n'a rien rendu)")
        return 0

    top = max(int(it.get("number", 0)) for it in items)
    if args.reset_bootstrap or "last_number" not in state:
        start = max(0, top - max(0, args.bootstrap_window))
        state.update({"last_number": start,
                      "bootstrapped_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                       time.gmtime())})
        if not args.dry_run:
            write_atomic(state_path, json.dumps(state, indent=1, sort_keys=True))
        print("curseur initialisé à #%d (sommet #%d, fenêtre %d) — %d item(s) déjà présents "
              "ne seront pas classés" % (start, top, args.bootstrap_window, len(items)))
        return 2

    selected, dropped = select_new(items, state.get("last_number", 0), args.max_items)
    print("curseur=#%d  selection=%d  reportes=%d" % (state.get("last_number", 0),
                                                     len(selected), dropped))
    if not selected:
        print("nouveaux=0")
        return 0
    if args.dry_run:
        print("--- dry-run : aucun appel moteur, aucune ecriture ---")
        for it in selected:
            print("  %s#%-7d %s" % ("PR" if it.get("is_pr") else "issue",
                                    it.get("number"), (it.get("title") or "")[:90]))
        p = payload_for(selected[0])
        print("\npremier payload (%d classes, data %d car.) :\n%s"
              % (len(p["classes"]), len(p["data"]), p["data"][:600]))
        return 0

    usage0 = usage_total(args.base, key)
    records, done_number = [], int(state.get("last_number", 0))

    def attempt(item, strict=False):
        headers = {"X-Voltron-Caller": CALLER}
        if args.probe:
            headers["X-Voltron-Probe"] = "1"
        status, raw, dt = http_json("POST", args.base + "/v1/task",
                                    payload_for(item, strict=strict),
                                    headers, timeout=180, key=key)
        try:
            resp = json.loads(raw)
        except Exception:
            resp = {"ok": False, "detail": raw[:200]}
        if status != 200:
            # un refus HTTP n'est pas une réponse de modèle : son corps `{"error": …}`
            # n'a ni `ok` ni `stage` — lu comme « non classé », il brûlait le lot à rc=0.
            resp = {"ok": False, "stage": "http-%d" % status,
                    "detail": str(resp.get("error") or resp.get("detail") or raw)[:200]}
        return parse_result(resp) + (round(dt, 2),)

    transport_failed = False
    for it in selected:
        classe, ligne, stage, detail, dt_s = attempt(it)
        if is_transport_failure(stage):
            print("PANNE de transport (%s) : %s — état laissé à #%d, le reste sera repris au "
                  "passage suivant" % (stage, detail[:120], done_number))
            transport_failed = True
            break
        rec = {"number": int(it.get("number", 0)), "title": (it.get("title") or "")[:160],
               "is_pr": bool(it.get("is_pr")), "url": it.get("html_url", ""),
               "created_at": it.get("created_at", ""), "classe": classe,
               "ligne": ligne, "preuve": proof_quality(ligne, it),
               "stage": stage, "detail": detail, "dt_s": dt_s}
        # reprise ciblée : la première preuve ne vient pas du corps, alors qu'un corps
        # existe. Un seul essai, preuve restreinte aux lignes du corps par la gate.
        if (classe and rec["preuve"] in ("titre", "hors_corps")
                and len(body_text(it)) >= MIN_BODY_FOR_PROOF
                and evidence_body_lines(it)):
            c2, l2, s2, d2, dt2 = attempt(it, strict=True)
            if l2.startswith(EVIDENCE_PREFIX):
                l2 = l2[len(EVIDENCE_PREFIX):]
            if is_transport_failure(s2):
                # la première classification est gardée ; on s'arrête après l'avoir écrite
                rec["detail"] = "reprise impossible : %s" % s2
                transport_failed = True
            elif c2 and proof_quality(l2, it) == "corps":
                rec.update({"classe": c2, "ligne": l2, "stage": s2, "detail": d2,
                            "preuve": "corps", "reprise": True, "dt_reprise": dt2,
                            "classe_avant_reprise": classe})
                line = "  ↳ reprise #%d : %s → preuve du corps (%.2fs)" % (
                    rec["number"], c2, dt2)
                print(line)
        records.append(rec)
        print("  %s#%-7d %-12s %5.2fs  %s" % ("PR" if rec["is_pr"] else "issue",
                                              rec["number"], rec["classe"] or "non-classé",
                                              rec["dt_s"], rec["title"][:70]))
        done_number = rec["number"]
        if transport_failed:
            print("PANNE de transport pendant la reprise de #%d (%s) — classement initial "
                  "conservé, état à #%d, le reste sera repris au passage suivant"
                  % (rec["number"], rec["detail"], done_number))
            break

    run_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    usage1 = usage_total(args.base, key)
    meta = {"run_at": run_at, "caller": CALLER,
            "probe": bool(args.probe),
            "tasks_delta": (usage1 - usage0)
            if None not in (usage0, usage1) else None}
    md = render_markdown(records, meta)
    if records:
        with io.open(os.path.join(args.out_dir, "digest.jsonl"), "a",
                     encoding="utf-8", newline="\n") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
        write_atomic(os.path.join(args.out_dir, "latest.md"), md + "\n")
    state.update({"last_number": done_number, "last_run": run_at,
                  "last_count": len(records)})
    write_atomic(state_path, json.dumps(state, indent=1, sort_keys=True))

    ok = sum(1 for r in records if r["classe"])
    print("\ntraites=%d ok=%d non_classes=%d reprises=%d tasks_delta=%s"
          % (len(records), ok, len(records) - ok,
             sum(1 for r in records if r.get("reprise")), meta["tasks_delta"]))
    print("latest=%s" % os.path.join(args.out_dir, "latest.md"))
    return 1 if transport_failed else 0


def usage_total(base, key):
    """Compteur d'adoption, lu avant/après : preuve que le travail est compté."""
    try:
        status, raw, _ = http_json("GET", base + "/v1/usage", None, {}, timeout=30, key=key)
        return int(json.loads(raw).get("tasks_total"))
    except Exception:
        return None


if __name__ == "__main__":
    sys.exit(main())
