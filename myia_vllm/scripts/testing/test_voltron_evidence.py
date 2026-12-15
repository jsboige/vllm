#!/usr/bin/env python3
"""Harnais voltron — preuve RESTREINTE du classify : `evidence_prefixes` (#663).

Mesure d'entrée (11/12, banc n° 8 de po-2026, 96 unités subject/diff) : la gate
du service accepte toute sous-chaîne de `data` ; celle du banc veut la ligne
dans le diff. Sur 78 réponses refusées par la gate du banc, 77 portaient une
ligne présente dans `data` et dans aucune ligne du diff — 53 la ligne
`Subject:`, 24 une phrase de la consigne. Le module pointeur numérotait TOUTES
les lignes de `data`, donc proposait à l'étape preuve des lignes qui ne
pouvaient pas être recevables.

Ces tests fixent la MÉCANIQUE du champ optionnel :

  1. seules les lignes de `data` commençant par l'un des préfixes sont
     numérotées à l'étape preuve ; le texte entier reste dans l'invite
     (contexte du verdict) ; la ligne pointée est servie telle quelle ;
  2. la gate exige l'ÉGALITÉ avec une ligne de preuve : une ligne hors preuve,
     ou une sous-chaîne d'une ligne de preuve, est refusée ;
  3. sans `evidence_prefixes`, rien ne change (sous-chaîne de `data`) ;
  4. un `data` sans ligne de preuve = reject à zéro appel modèle ; dans un lot,
     un résultat PAR élément, l'élément fautif seul est refusé ;
  5. une forme invalide est refusée avant toute exécution (un lot rend 400) ;
  6. l'invite de recopie (repli hub, second lecteur) porte la restriction ;
  7. un en-tête de diff unifié (`--- a/…`, `+++ b/…`) commence par `-` ou `+`
     sans être une ligne de preuve — ni numéroté, ni recevable par la gate
     (relecture #797, remarque 1 ; mesuré 12/12 : 262 en-têtes parmi les
     3 547 lignes `+`/`-` des 96 unités du banc n° 8) ;
  8. `evidence_prefixes` sur un autre type = refus AVANT exécution, zéro appel
     (un lot entier en 400) — jamais un champ ignoré en silence, qui laisse
     l'appelant croire à une preuve restreinte (remarque 3) ; `null` = absent ;
  9. à preuve restreinte, l'étape preuve ne numérote que les lignes qu'un gate
     peut accepter (≥ MIN_LIGNE_CLE caractères) — une ligne plus courte ne peut
     pas être choisie, donc n'est pas proposée (remarque 2).

Aucun moteur, aucun hub, aucun Docker : `chat` est remplacé par le routeur de
test_voltron_duo (journalise chaque appel).

Exécution : python -m pytest myia_vllm/scripts/testing/test_voltron_evidence.py -v
Preuve rouge : VOLTRON_SERVER_SRC=<serveur d'avant le champ> python test_voltron_evidence.py
  → les points 1, 2, 4 et 6 échouent (le champ était ignoré : toutes les lignes
  étaient proposées, la gate lisait `data` entier).
Preuve rouge de la PR de suivi : VOLTRON_SERVER_SRC=<serveur de main 2e8040789b>
  → les points 7, 8 et 9 échouent (l'en-tête était une preuve, le champ était
  ignoré hors classify, toute ligne de preuve était numérotée).
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import test_voltron_duo as vd  # noqa: E402  (harnais commun : routeur, patched…)
import test_voltron_fallback as vfb  # noqa: E402  (scratch)

DATA = ("You check that a commit subject describes the diff shown.\n"
        "Subject: docs(iteration-log): Swift alone scores 82/83\n"
        "Diff:\n"
        "diff --git a/NOTES.md b/NOTES.md\n"
        "index ecb95fd023..095b84fdd8 100644\n"
        "@@ -12,7 +12,9 @@ def gate(out):\n"
        "     objs = rb.extract_json_objs(out)\n"
        '-    ev = str(obj.get("ligne_cle", ""))\n'
        '+    ev = str(obj.get("ligne_cle", "")).strip()\n'
        "     if len(ev) < 8:\n"
        "x")
RETIREE = '-    ev = str(obj.get("ligne_cle", ""))'
AJOUTEE = '+    ev = str(obj.get("ligne_cle", "")).strip()'
SUJET = "Subject: docs(iteration-log): Swift alone scores 82/83"
CLASSES = ["match", "mismatch"]
PREFIXES = ["+", "-"]
PREFILL_CLASSE = '{"classe": "'
PREFILL_PREUVE = "LIGNE N° "
# même diff, précédé de ses en-têtes de fichiers (git format-patch, `diff -u`)
EN_TETES = ("--- a/voltron_harness_server.py", "+++ b/voltron_harness_server.py")
DIFF_AVEC_EN_TETES = (DATA.replace("@@ -12,7 +12,9 @@ def gate(out):\n",
                                    "%s\n%s\n@@ -12,7 +12,9 @@ def gate(out):\n" % EN_TETES))


def cls_task(**extra):
    return dict({"type": "classify", "data": DATA, "classes": CLASSES,
                 "evidence_prefixes": list(PREFIXES)}, **extra)


def pointe(*reponses):
    """Script moteur : classe juste, puis `reponses` pour les appels de preuve
    successifs (la dernière se répète)."""
    def script(n, call):
        if call["prefill"] == PREFILL_CLASSE:
            return 'match"}'
        return reponses[min(max(n - 2, 0), len(reponses) - 1)]
    return script


def preuves(router):
    return [c for c in router.of("engine") if c["prefill"] == PREFILL_PREUVE]


def numerotees(texte):
    return [ln for ln in texte.splitlines() if ln.partition("|")[0].isdigit()]


# ------------------------------------------------------------------ 1

def test_seules_les_lignes_de_preuve_sont_numerotees_et_le_texte_reste_la():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 2, res
        assert router.n == {"engine": 2}, router.n
        assert json.loads(res["answer"]) == {"classe": "match", "ligne_cle": AJOUTEE}, res

        texte = preuves(router)[0]["messages"][0]["content"]
        assert numerotees(texte) == ["1| " + RETIREE, "2| " + AJOUTEE], texte
        # la consigne, le sujet et l'en-tête de diff ne sont PAS des candidats
        for hors in ("| Subject:", "| diff --git", "| index ", "| @@ "):
            assert hors not in texte, texte
        # … mais le texte entier reste sous les yeux (le verdict de A porte sur lui)
        assert SUJET in texte and "index ecb95fd023" in texte, texte


def test_un_numero_hors_des_lignes_de_preuve_est_repare_puis_servi():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("9", "1"), vd.static(vd.CLS_GOOD),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 3, res
        assert json.loads(res["answer"])["ligne_cle"] == RETIREE, res
        assert "ne désigne pas une ligne valable" in preuves(router)[1]["messages"][0]["content"]


# ------------------------------------------------------------------ 2, 3

def test_la_gate_exige_egalite_avec_une_ligne_de_preuve():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        contract, prompt, gate, feedback, _ = mod.build_contract(cls_task())
        assert contract["evidence_prefixes"] == PREFIXES, contract
        attendue = {"classe": "mismatch", "ligne_cle": AJOUTEE}
        assert gate(json.dumps(attendue)) == (True, ""), gate(json.dumps(attendue))
        for hors in (SUJET, "diff --git a/NOTES.md b/NOTES.md",
                     AJOUTEE[1:], AJOUTEE + " ", AJOUTEE + " et du texte"):
            ok, detail = gate(json.dumps({"classe": "mismatch", "ligne_cle": hors}))
            assert ok is False and "lignes de preuve" in detail, (hors, ok, detail)
        # l'invite de recopie et son feedback portent la restriction (points 2 et 6)
        assert "commençant par « + », « - »" in prompt, prompt
        assert "recopiée entière" in prompt, prompt
        fb = feedback("x")
        assert "parmi les lignes commençant par « + », « - »" in fb, fb


def test_sans_evidence_prefixes_rien_ne_change():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        tache = cls_task()
        del tache["evidence_prefixes"]
        contract, prompt, gate, feedback, _ = mod.build_contract(tache)
        assert "evidence_prefixes" not in contract and "commençant par" not in prompt
        # la ligne du sujet était recevable avant : elle l'est toujours
        assert gate(json.dumps({"classe": "match", "ligne_cle": SUJET})) == (True, "")
        assert feedback("x").endswith("depuis le Texte."), feedback("x")
        router = vd.arm(mod, pointe("2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(tache)
        assert res["ok"] is True and res["turns"] == 2, res
        texte = preuves(router)[0]["messages"][0]["content"]
        # toutes les lignes de data sont numérotées, comme dans test_voltron_pointer
        assert numerotees(texte) == ["%d| %s" % (i, ln)
                                     for i, ln in enumerate(DATA.splitlines(), 1)], texte


# ------------------------------------------------------------------ 4

def test_data_sans_ligne_de_preuve_rejette_a_zero_appel():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("1"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data="Subject: seule la consigne\net rien d'autre\n"))
        assert res["ok"] is False and res["stage"] == "reject", res
        assert res["turns"] == 0 and res["answer"] == "", res
        assert "evidence_prefixes" in res["detail"], res
        assert router.n == {}, router.n


def test_le_lot_garde_un_resultat_par_element_et_ne_refuse_que_le_fautif():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        partage = {"type": "classify", "classes": CLASSES, "evidence_prefixes": PREFIXES}
        res = mod._run_batch(partage, [DATA, "Subject: aucune ligne de preuve ici\n"])
        assert res["n"] == 2 and len(res["results"]) == 2 and res["failed"] == [1], res
        premier, second = res["results"]
        assert premier["ok"] is True and premier["item"] == 0, premier
        assert json.loads(premier["answer"])["ligne_cle"] == AJOUTEE, premier
        assert second["ok"] is False and second["stage"] == "reject" and second["item"] == 1, second
        assert router.n == {"engine": 2}, router.n


# ------------------------------------------------------------------ 5

def test_une_forme_invalide_est_refusee_avant_toute_execution():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("1"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        for mauvaise in ("+", [], [""], ["x"] * (mod.MAX_EVIDENCE_PREFIXES + 1), ["ok", 3]):
            res = mod.run_task(cls_task(evidence_prefixes=mauvaise))
            assert res["ok"] is False and res["stage"] == "reject", (mauvaise, res)
            assert "evidence_prefixes" in res["detail"], (mauvaise, res)
        assert router.n == {}, router.n
        # le lot valide son contrat partagé par build_contract : même erreur, 400
        built = mod.build_contract({"type": "classify", "classes": CLASSES, "data": DATA,
                                    "evidence_prefixes": "+"})
        assert built[0] is None and "evidence_prefixes" in built[1], built


# ------------------------------------------------------------------ 7

def test_les_en_tetes_de_diff_ne_sont_pas_des_lignes_de_preuve():
    """Remarque 1 de la relecture #797 : `--- a/…` et `+++ b/…` commencent par
    `-`/`+` mais ne décrivent aucun changement — hors numérotation, hors gate."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        # les variantes que produit git (`/dev/null`, chemin cité, horodatage)
        for en_tete in ("--- a/x.py", "+++ b/x.py", "--- /dev/null", "+++ /dev/null",
                        '+++ "b/chemin avec espace.py"',
                        "--- a/x.py\t2026-12-12 10:00:00 +0000",
                        '+++ "b/a\\tb.py"\t2026-12-12 10:00:00.0 +0100'):
            lignes = mod.evidence_lines(en_tete + "\n+    preuve valable ici\n", PREFIXES)
            assert lignes == ["+    preuve valable ici"], (en_tete, lignes)
        # un contenu retiré de DEUX mots (`--- deux mots`) n'est pas un en-tête
        assert mod.evidence_lines("--- deux mots ici\n", PREFIXES) == ["--- deux mots ici"]

        router = vd.arm(mod, pointe("2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data=DIFF_AVEC_EN_TETES))
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 2, res
        assert json.loads(res["answer"]) == {"classe": "match", "ligne_cle": AJOUTEE}, res
        texte = preuves(router)[0]["messages"][0]["content"]
        assert numerotees(texte) == ["1| " + RETIREE, "2| " + AJOUTEE], texte
        for en_tete in EN_TETES:
            assert ("| " + en_tete) not in texte, texte
            # eux restent sous les yeux du modèle : le texte entier est dans l'invite
            assert en_tete in texte, texte

        # la gate : égalité avec une ligne de PREUVE — un en-tête la perd
        _, _, gate, _, _ = mod.build_contract(cls_task(data=DIFF_AVEC_EN_TETES))
        for en_tete in EN_TETES:
            ok, detail = gate(json.dumps({"classe": "match", "ligne_cle": en_tete}))
            assert ok is False and "lignes de preuve" in detail, (en_tete, ok, detail)


def test_un_data_dont_les_seuls_plus_moins_sont_des_en_tetes_rejette_a_zero_appel():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("1"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data="Subject: seul changement\n--- a/x.py\n+++ b/x.py\n"))
        assert res["ok"] is False and res["stage"] == "reject", res
        assert res["turns"] == 0 and res["answer"] == "", res
        assert "evidence_prefixes" in res["detail"], res
        assert router.n == {}, router.n


# ------------------------------------------------------------------ 8

def _lot(port, partage, items):
    """POST /v1/tasks → (code, corps). Un 400 est un HTTPError, pas un échec."""
    req = urllib.request.Request(
        "http://127.0.0.1:%d/v1/tasks" % port,
        data=json.dumps(dict(partage, items=items)).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def test_evidence_prefixes_hors_classify_est_refuse_avant_execution():
    """Remarque 3 de la relecture #797 : sur un autre type, le champ était
    ignoré — l'appelant croyait restreindre la preuve et recevait un verdict
    non contraint. Refus à zéro appel ; `null` reste « absent »."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, vd.static(vd.GOOD), vd.static(vd.GOOD), vd.static(vd.GOOD))
        taches = (
            {"type": "extract", "data": vd.DATA, "fields": ["modele", "date"]},
            {"type": "numbers", "data": vd.DATA, "numbers": [2026],
             "report_prompt": "Rédige le rapport"},
            {"type": "diff", "a": '{"x": 1}', "b": '{"x": 2}'},
        )
        for tache in taches:
            res = mod.run_task(dict(tache, evidence_prefixes=["+"]))
            assert res["ok"] is False and res["stage"] == "reject", (tache, res)
            assert res["turns"] == 0 and res["answer"] == "", (tache, res)
            assert "type=classify" in res["detail"], (tache, res)
        assert router.n == {}, router.n
        # /v1/tasks : 400 AVANT toute exécution — le lot entier, aucun appel
        mod.Handler.log_message = lambda self, fmt, *args: None
        srv = mod.ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            code, corps = _lot(srv.server_address[1],
                               {"type": "extract", "fields": ["modele", "date"],
                                "evidence_prefixes": ["+"]}, [vd.DATA])
        finally:
            srv.shutdown()
            srv.server_close()
        assert code == 400 and "type=classify" in corps["error"], (code, corps)
        assert router.n == {}, router.n
        # `null` = absent : le MÊME extract s'exécute (le contrôle passe)
        res = mod.run_task({"type": "extract", "data": vd.DATA,
                            "fields": ["modele", "date"], "evidence_prefixes": None})
        assert res["ok"] is True and res["stage"] == "a", res


# ------------------------------------------------------------------ 9

COURTE = "-x"  # ligne de preuve de 2 caractères : aucun gate ne l'accepte
AVEC_COURTES = (DATA.replace("@@ -12,7 +12,9 @@ def gate(out):\n",
                             "@@ -12,7 +12,9 @@ def gate(out):\n" + COURTE + "\n")
                .replace("     if len(ev) < 8:\n", "+\n     if len(ev) < 8:\n"))


def test_les_lignes_de_preuve_trop_courtes_ne_sont_pas_numerotees():
    """Remarque 2 de la relecture #797 : une ligne de preuve de moins de
    MIN_LIGNE_CLE caractères ne peut pas passer le gate — l'étape preuve ne la
    propose pas ; les N° portent sur les lignes recevables seules."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        assert mod.MIN_LIGNE_CLE == 8, mod.MIN_LIGNE_CLE  # le seuil du gate, un seul endroit
        router = vd.arm(mod, pointe("2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data=AVEC_COURTES))
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 2, res
        assert json.loads(res["answer"]) == {"classe": "match", "ligne_cle": AJOUTEE}, res
        texte = preuves(router)[0]["messages"][0]["content"]
        # `+` (1 car.) et `-x` (2 car.) sont des lignes de preuve, pas des N°
        assert numerotees(texte) == ["1| " + RETIREE, "2| " + AJOUTEE], texte
        for courte in ("| +\n", "| -x\n"):
            assert courte not in texte, (courte, texte)
        assert COURTE in texte and "\n+\n" in texte, texte  # …mais le texte reste entier
        # un N° qui ne peut désigner qu'une ligne courte (3) : hors numérotation
        router2 = vd.arm(mod, pointe("3", "2"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data=AVEC_COURTES))
        assert res["ok"] is True and res["turns"] == 3, res
        assert json.loads(res["answer"])["ligne_cle"] == AJOUTEE, res
        assert router2.n == {"engine": 3}, router2.n


def test_des_lignes_de_preuve_toutes_courtes_rejettent_a_zero_appel():
    """Aucun étage ne peut passer le gate (b et c recopient, même seuil) :
    rejet à zéro appel, pas une chaîne payée pour un verdict impossible."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("1"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(data="Subject: tout est court\n-x\n+ \n--- a/y.py\n"))
        assert res["ok"] is False and res["stage"] == "reject", res
        assert res["turns"] == 0 and res["answer"] == "", res
        assert "8 caractères" in res["detail"] and "evidence_prefixes" in res["detail"], res
        assert router.n == {}, router.n
        # la gate, elle, ne change pas : une ligne de preuve trop courte est refusée
        _, _, gate, _, _ = mod.build_contract(cls_task(data=AVEC_COURTES))
        ok, detail = gate(json.dumps({"classe": "match", "ligne_cle": COURTE}))
        assert ok is False and "<8 caractères" in detail, (ok, detail)
