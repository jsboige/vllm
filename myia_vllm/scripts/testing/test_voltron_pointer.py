#!/usr/bin/env python3
"""Harnais voltron — preuve par POINTEUR de l'étape preuve du classify (#663).

Mesure d'entrée (10/12, banc n° 8 de po-2026, 96 unités subject/diff rejouées
sans hub sur le module servi) : 43/96 unités échouent au gate sur `ligne_cle`
et sur aucune classe — 15 réponses < 8 caractères (numéros de ligne, fragments
de hunk), 28 lignes « presque verbatim » (numéro collé, marqueur altéré,
troncature). L'étape demandait une RECOPIE. Variante pré-enregistrée avant code
(#663, commentaire du 11/12), puis mesurée : 96/96 unités gatées, 192 appels
moteur au lieu de 288, verdicts identiques à l'unité près (61/96).

Ces tests fixent la MÉCANIQUE :

  1. le texte est présenté numéroté (`N| ligne`) et l'ancre est `LIGNE N° ` ;
  2. le N° rendu désigne une ligne et le harnais la sert TELLE QUELLE
     (marqueur, indentation) : verbatim par construction, gate inchangé ;
  3. un N° noyé dans du texte est lu (premier entier) ;
  4. un N° hors du texte, ou une réponse sans chiffre, n'extrait rien :
     réparation dirigée, puis échec lisible de l'étage a ;
  5. une ligne trop courte est le seul échec possible côté harnais : le
     message de réparation le dit, et une seconde pointée suffit.

Aucun moteur, aucun hub, aucun Docker : `chat` est remplacé par le routeur de
test_voltron_duo (journalise chaque appel).

Exécution : python -m pytest myia_vllm/scripts/testing/test_voltron_pointer.py -v
Preuve rouge : VOLTRON_SERVER_SRC=<serveur d'avant le pointeur> python test_voltron_pointer.py
  → les points 1 à 5 échouent (l'ancienne étape recopiait).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import test_voltron_duo as vd  # noqa: E402  (harnais commun : routeur, patched…)
import test_voltron_fallback as vfb  # noqa: E402  (scratch)

DIFF = ('@@ -12,7 +12,9 @@ def gate(out):\n'
        '     objs = rb.extract_json_objs(out)\n'
        '-    ev = str(obj.get("ligne_cle", ""))\n'
        '+    ev = str(obj.get("ligne_cle", "")).strip()\n'
        '     if len(ev) < 8:\n'
        'x\n'
        '         return False')
LINES = DIFF.splitlines()
CLASSES = ["panne", "réseau"]
PREFILL_CLASSE = '{"classe": "'
PREFILL_PREUVE = "LIGNE N° "
GATE_A_LIGNE = "ligne_cle introuvable mot pour mot dans le texte (ou <8 caractères)"
NOTE_A = "plafond max_stage='a' demandé : second lecteur et coordinateur non appelés"


def cls_task(**extra):
    return dict({"type": "classify", "data": DIFF, "classes": CLASSES}, **extra)


def pointe(*reponses):
    """Script moteur : classe juste, puis `reponses` pour les appels de preuve
    successifs (la dernière se répète)."""
    def script(n, call):
        if call["prefill"] == PREFILL_CLASSE:
            return 'panne"}'
        return reponses[min(max(n - 2, 0), len(reponses) - 1)]
    return script


def preuves(router):
    return [c for c in router.of("engine") if c["prefill"] == PREFILL_PREUVE]


def contenu(appel):
    return appel["messages"][0]["content"]


# ------------------------------------------------------------------ 1, 2

def test_le_numero_rendu_est_servi_comme_la_ligne_telle_quelle():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("4"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 2, res
        assert router.n == {"engine": 2}, router.n
        # marqueur « + » et indentation conservés : la ligne du texte, pas une copie
        attendue = '+    ev = str(obj.get("ligne_cle", "")).strip()'
        assert LINES[3] == attendue
        assert json.loads(res["answer"]) == {"classe": "panne", "ligne_cle": attendue}, res

        appel = preuves(router)[0]
        assert appel["prefill"] == PREFILL_PREUVE and appel["max_tokens"] == 8, appel
        numerotees = [ln for ln in contenu(appel).splitlines()
                      if ln.partition("|")[0].isdigit()]
        assert numerotees == ["%d| %s" % (i, ln) for i, ln in enumerate(LINES, 1)]


def test_la_ligne_retiree_garde_son_marqueur_moins():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("3"), vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["turns"] == 2, res
        assert json.loads(res["answer"])["ligne_cle"] == LINES[2], res


# ------------------------------------------------------------------ 3

def test_un_numero_noye_dans_du_texte_est_lu():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("4 (la ligne modifiée)"), vd.static(vd.CLS_GOOD),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["turns"] == 2, res
        assert json.loads(res["answer"])["ligne_cle"] == LINES[3], res


# ------------------------------------------------------------------ 4

def test_numero_hors_du_texte_repare_puis_servi():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("99", "5"), vd.static(vd.CLS_GOOD),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task())
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 3, res
        assert router.n == {"engine": 3}, router.n
        assert json.loads(res["answer"])["ligne_cle"] == LINES[4], res
        assert "ne désigne pas une ligne valable" in contenu(preuves(router)[1])


def test_reponse_sans_chiffre_echec_lisible_de_l_etape_a():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("aucune idée"), vd.static(vd.CLS_GOOD),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(max_stage="a"))
        assert res["ok"] is False and res["stage"] == "a", res
        assert res["turns"] == 4 and router.n == {"engine": 4}, (res, router.n)
        assert GATE_A_LIGNE in res["detail"] and NOTE_A in res["detail"], res
        assert json.loads(res["answer"]) == {"classe": "panne", "ligne_cle": ""}, res


# ------------------------------------------------------------------ 5

def test_ligne_trop_courte_message_cible_puis_deuxieme_pointee():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, pointe("6", "2"), vd.static(vd.CLS_GOOD),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(cls_task(max_stage="a"))
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 3, res
        assert router.n == {"engine": 3}, router.n
        assert json.loads(res["answer"])["ligne_cle"] == LINES[1], res
        # le message de réparation parle de N°, jamais de « JSON corrigé » ni de recopie
        reparation = contenu(preuves(router)[1])
        assert "au moins 8 caractères" in reparation, reparation
        assert "le N° d'une autre ligne" in reparation, reparation
        assert "JSON corrigé" not in reparation and "recopiée" not in reparation, reparation
