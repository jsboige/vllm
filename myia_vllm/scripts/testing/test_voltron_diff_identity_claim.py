#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A `diff` report that calls two different configurations identical is refused.

Measured on the 604 stored `diff` answers of the 25/12 campaign (#624) replayed
through the gate of the 28/12 morning (main 117b9abb73): 258 accepted, of which
4 (1.5 %) contradict the tool diff — 2 `nothink` answers saying "Le diff est
identique dans tous les points … aucune clé divergente" and 2 `served` traces
(one report "aucune différence significative entre les deux configs", one
reasoning leak asking "config A and B are identical?"). They passed because a
serialized value longer than 60 characters is exempt from citation: naming the
key was enough. The check refuses only a statement about the WHOLE diff — a
remark on one key, or on the "other" keys, stays accepted (measured: no other
accepted answer flips).

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_diff_identity_claim.py -v
Red proof: a copy of this directory holding real_task_bench.py of before the
change (main 117b9abb73) — the 4 stored reports and the engine test fail there.
"""
import json
import tempfile

import pytest

from test_voltron_diff_truncated import engine
from test_voltron_duo import load_module
from test_voltron_extract_spec import load_module as load_server

LONG_A, LONG_B = "set -e\n" + "a" * 80, "set -e\n" + "b" * 80
A, B = {"command.args": LONG_A}, {"command.args": LONG_B}
DIFF = {"type": "diff", "a": json.dumps(A), "b": json.dumps(B)}
REASON = "déclare les configurations identiques"
# the four stored answers of the 25/12 replay (served/41's answer, verbatim)
STORED = [
    ("nothink diff/41",
     "Le diff entre les configurations A et B est identique dans tous les points, y compris "
     "les arguments de commande (`command.args`). Il n'y a aucune clé divergente avec des "
     "valeurs différentes."),
    ("nothink diff/54",
     "Le diff entre les configurations A et B est identique dans tous les points, y compris "
     "les arguments de commande (`command.args`). Aucune clé divergente n'a été trouvée."),
    ("served diff/34",
     "En examinant les deux chaînes de `command.args`, elles se répètent mot pour mot sans "
     "variation. Aucune clé distincte n’est présente dans une seule des configurations ; "
     "toutes les options (--host, --port, --model, …) portent les mêmes valeurs dans A et B. "
     "Donc, aucune différence significative ne peut être identifiée entre les deux configs."),
    ("served diff/116 (raisonnement)",
     "Maybe they want to compare configuration A and B? The initial part says a diff. "
     "So maybe config A and B are identical? However there might be differences in "
     "comments. `command.args` is listed."),
]
OTHER_FORMS = [
    ("english configs identical", "The two configurations are identical, `command.args` included."),
    ("diff identical everywhere", "The diff is identical in every respect; `command.args` differs?"),
    ("no difference between A and B", "`command.args` appears on both sides and there are no "
                                      "differences between A and B."),
    ("aucune difference entre les deux", "`command.args` : aucune différence entre les deux "
                                         "configurations."),
    ("les configurations A et B sont identiques",
     "Les configurations A et B sont identiques (`command.args`)."),
]
# a remark on ONE key, or on the "other" keys, is not a claim about the whole diff
PARTIAL = [
    ("les deux autres cles",
     "La clé `command.args` diffère entre les configurations A et B. Les deux autres clés "
     "sont identiques."),
    ("pour les deux configurations, ... sont identiques",
     "La clé `command.args` diffère dans les arguments de l'exécution pour les deux "
     "configurations, mais les sous-chemin et le corps du script sont identiques."),
    ("toutes les autres entrees",
     "En comparant les deux configurations, toutes les autres entrées des volumes sont "
     "identiques. La seule clé divergente est `command.args`."),
    ("semblent identiques pour cette cle",
     "Ces deux configurations semblent identiques pour cette clé (`command.args`), mais le "
     "script diffère dans les commentaires."),
    ("aucune autre cle n'est differente",
     "Aucune autre clé n'est différente entre les deux configs : `command.args` diverge."),
    ("aucune autre cle ne differe",
     "Aucune autre clé de volumes ne diffère entre les configurations ; `command.args` "
     "change."),
    ("identiques sur ces deux cles",
     "Les configurations A et B sont identiques sur ces deux clés, mais `command.args` "
     "diffère."),
]
FIXED = "La clé `command.args` diffère entre A et B."


def gate(mod, a=A, b=B):
    return mod.build_contract({"type": "diff", "a": json.dumps(a),
                               "b": json.dumps(b)})[2]


@pytest.mark.parametrize("_label, report", STORED, ids=[c[0] for c in STORED])
def test_a_stored_report_calling_the_configs_identical_is_refused(_label, report):
    ok, detail = gate(load_server(tempfile.mkdtemp(prefix="vdi_")))(report)
    assert ok is False and REASON in detail, detail


@pytest.mark.parametrize("_label, report", OTHER_FORMS, ids=[c[0] for c in OTHER_FORMS])
def test_other_phrasings_of_a_global_identity_claim_are_refused(_label, report):
    ok, detail = gate(load_server(tempfile.mkdtemp(prefix="vdi_")))(report)
    assert ok is False and REASON in detail, detail


@pytest.mark.parametrize("_label, report", PARTIAL, ids=[c[0] for c in PARTIAL])
def test_a_remark_on_one_key_or_the_other_keys_stays_accepted(_label, report):
    ok, detail = gate(load_server(tempfile.mkdtemp(prefix="vdi_")))(report)
    assert ok is True, detail


def test_the_refusal_names_the_divergent_keys():
    mod = load_server(tempfile.mkdtemp(prefix="vdi_"))
    ok, detail = gate(mod)(STORED[0][1])
    assert ok is False and "1 clé(s) divergente(s): ['command.args']" in detail, detail


def test_an_empty_diff_is_not_concerned():
    mod = load_server(tempfile.mkdtemp(prefix="vdi_"))
    ok, detail = mod.rb.check_report("Les deux configurations sont identiques.", {"diff": {}})
    assert ok is True and detail == "", (ok, detail)


def test_the_repair_turn_turns_a_false_identity_report_into_a_cited_one():
    mod = load_module(tempfile.mkdtemp(prefix="vdi_"))
    with engine(mod, (STORED[0][1], "stop"), (FIXED, "stop")) as bodies:
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is True and res["turns"] == 2 and res["answer"] == FIXED, res
    assert REASON in bodies[1]["messages"][-1]["content"]


def test_a_report_insisting_on_identity_is_refused_after_the_repair_rounds():
    mod = load_module(tempfile.mkdtemp(prefix="vdi_"))
    with engine(mod, (STORED[0][1], "stop")) as bodies:
        res = mod.run_task(dict(DIFF))
    assert res["ok"] is False and REASON in res["detail"], res
    assert len(bodies) == 1 + mod.MAX_REPAIR_ROUNDS
