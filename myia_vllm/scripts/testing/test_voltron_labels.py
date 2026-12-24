#!/usr/bin/env python3
"""Harnais voltron — libellés de classe aux accents et à la casse près.

Mesuré le 24/12 sous charge (#624) : la taxonomie de l'appelant dit
`reclamation`, le 1.7B répond « réclamation », le gate refusait une réponse
juste. Le service rend désormais le libellé DE L'APPELANT quand un seul
correspond ; le gate, lui, reste strict (classe ∈ taxonomie).

Aucun moteur, aucun hub : `chat` est remplacé par le routeur de
test_voltron_duo.

Exécution : python -m pytest myia_vllm/scripts/testing/test_voltron_labels.py -v
Preuve rouge : VOLTRON_SERVER_SRC=<serveur d'avant, à côté de real_task_bench.py>
"""
import json
import tempfile

import pytest

from test_voltron_duo import Router, always_fail, arm, load_module, static

LIGNE = "Nous contestons la facture du mois de novembre."
DATA = "Ticket TIC-4201\n" + LIGNE


@pytest.fixture()
def mod():
    with tempfile.TemporaryDirectory() as scratch:
        yield load_module(scratch)


def stage_a(label):
    """Moteur factice : `label` à l'étape classe, ligne 2 à l'étape preuve."""
    def script(n, call):
        if call["prefill"] == '{"classe": "':
            return label + '"}'
        return "2"
    return script


def task(classes, cap=None):
    t = {"type": "classify", "classes": classes, "data": DATA}
    if cap:
        t["max_stage"] = cap
    return t


def answer(res):
    return json.loads(res["answer"])


@pytest.mark.parametrize("dit, classes, attendu", [
    ("réclamation", ["incident", "reclamation"], "reclamation"),
    ("Reclamation", ["incident", "réclamation"], "réclamation"),
    (" INCIDENT ", ["incident", "reclamation"], "incident"),
])
def test_stage_a_rend_le_libelle_de_l_appelant(mod, dit, classes, attendu):
    router = arm(mod, stage_a(dit), static(""), static(""))
    res = mod.run_task(task(classes, cap="a"))
    assert (res["ok"], res["stage"], res["turns"]) == (True, "a", 2), res
    assert answer(res) == {"classe": attendu, "ligne_cle": LIGNE}
    # l'étape preuve parle au modèle avec le libellé de l'appelant
    assert f"classe {attendu}." in router.of("engine")[1]["messages"][0]["content"]


def test_libelle_ambigu_reste_refuse(mod):
    arm(mod, stage_a("COTE"), static(""), static(""))
    res = mod.run_task(task(["cote", "côté"], cap="a"))
    assert res["ok"] is False and "hors taxonomie" in res["detail"], res


def test_classe_absente_reste_refusee(mod):
    arm(mod, stage_a("facturation"), static(""), static(""))
    res = mod.run_task(task(["incident", "reclamation"], cap="a"))
    assert res["ok"] is False and "hors taxonomie" in res["detail"], res


@pytest.mark.parametrize("etage", ["b", "c"])
def test_etages_hub_rendent_le_libelle_de_l_appelant(mod, etage):
    brut = json.dumps({"classe": "Réclamation", "ligne_cle": LIGNE}, ensure_ascii=False)
    duo = static(brut if etage == "b" else "rien")
    arm(mod, always_fail, duo, static(brut))
    res = mod.run_task(task(["incident", "reclamation"]))
    assert (res["ok"], res["stage"]) == (True, etage), res
    assert answer(res) == {"classe": "reclamation", "ligne_cle": LIGNE}


def test_repli_hub_rend_le_libelle_de_l_appelant(mod):
    mod.fallback_ready = lambda: True
    mod.ask_fallback = lambda prompt: json.dumps(
        {"classe": "réclamation", "ligne_cle": LIGNE}, ensure_ascii=False)
    contract = {"data": DATA, "classes": ["reclamation"]}

    def gate(out):
        return json.loads(out)["classe"] in contract["classes"], "hors taxonomie"

    res, note = mod._hub_fallback(contract, "p", gate, 0.0, 1, "coupure")
    assert note == "" and answer(res)["classe"] == "reclamation", (res, note)


def test_reponse_deja_exacte_non_reecrite(mod):
    brut = 'voici : {"classe": "incident", "ligne_cle": "x"}'
    assert mod.canon_reponse(brut, ["incident"]) == brut
    assert mod.canon_classe(3, ["incident"]) == 3
    assert isinstance(Router, type)
