#!/usr/bin/env python3
"""Harnais voltron — plafond d'étage (`max_stage`, #663).

Mesure d'entrée (09/12, banc n° 8 de po-2026, 96 unités rejouées sans hub sur le
module servi) : 43 unités sur 96 échouent à l'étape « recopier la ligne » du
contrat classify (0 échec de classe), et sur ce lot la chaîne a→b→c part au
second lecteur (b) puis, quand b échoue aussi, au coordinateur (c). Le banc
n'utilise QUE la réponse du petit modèle : les 8 réponses venues du Swift
partagé (ai-01) étaient payées pour être écartées, et une réponse d'étage c ne
porte même pas le motif de gate de l'étage a. Ces tests fixent la mécanique :

  1. sans `max_stage`, la chaîne est exactement celle d'avant (a→b→c) ;
  2. `max_stage: "a"` = moteur local SEUL : aucun appel hub, `stage` "a", le
     motif de gate de l'étage a ET le brouillon (`answer`) sont rendus ;
  3. un succès de l'étage a n'est pas modifié par le plafond (ni detail, ni tours) ;
  4. `max_stage: "b"` = local + second lecteur, jamais le coordinateur : les deux
     motifs (gate de a, échec de b) restent lisibles ;
  5. une valeur invalide est un `reject` à zéro appel modèle — et un HTTP 400
     AVANT exécution sur un lot /v1/tasks ; dans un job /v1/jobs le job est
     accepté et la tâche fautive devient un résultat `reject` (les autres
     avancent) ;
  6. un plafond ferme le repli "a→hub" (l'appelant a demandé des modèles
     précis) : coupure de transport → échec transitoire, jamais un modèle non
     demandé — sur le chemin résilient COMME dans un job en engine_outage ;
  7. le contrat déclare le champ (schéma de /v1/task, hérité par /v1/tasks ;
     `plafond_etage` dans /v1/capabilities).

Aucun moteur, aucun hub, aucun Docker : `chat` est remplacé par le routeur de
test_voltron_duo (journalise chaque appel).

Exécution : python -m pytest myia_vllm/scripts/testing/test_voltron_stage_cap.py -v
Preuve rouge : VOLTRON_SERVER_SRC=<serveur d'avant le plafond, à côté de
real_task_bench.py> python test_voltron_stage_cap.py
  → les points 2, 4, 5, 6, 7 échouent (la tâche plafonnée part au hub et rend
    "b"/"c", la valeur invalide est ignorée, le repli s'ouvre) ; 1 et 3 passent.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import test_voltron_duo as vd  # noqa: E402  (harnais commun : routeur, patched…)
import test_voltron_fallback as vfb  # noqa: E402  (arm_fb, moteur_muet, scratch)

FB = vfb.FB
GATE_A_LIGNE = "ligne_cle introuvable mot pour mot dans le texte (ou <8 caractères)"
GATE_A_JSON = "aucun objet JSON parsable dans la réponse"
NOTE_A = "plafond max_stage='a' demandé : second lecteur et coordinateur non appelés"
NOTE_B = "plafond max_stage='b' demandé : coordinateur non appelé"


def proof_fail(n, call):
    """Étape classe juste, étape preuve fausse — le mécanisme mesuré sur les
    diffs : la classe est formée, la preuve n'est pas servie. Depuis le
    pointeur (#663), l'étape preuve rend un N° : ici, hors du texte."""
    if call["prefill"] == '{"classe": "':
        return 'panne"}'
    return "99"


BAD_LIGNE = ""  # un N° hors du texte n'extrait aucune ligne : brouillon vide


# ------------------------------------------------------------------ 1

def test_sans_plafond_la_chaine_est_celle_davant():
    """Contrôle : aux mêmes scripts, la tâche NON plafonnée paie b puis c."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, proof_fail, vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task())
        assert res["ok"] is True and res["stage"] == "b" and res["turns"] == 5, res
        assert router.n == {"engine": 4, "duo": 1}, router.calls
        assert "plafond" not in res["detail"], res

        router = vd.arm(mod, proof_fail, vd.static("aucun JSON ici"),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task())
        assert res["ok"] is True and res["stage"] == "c" and res["turns"] == 6, res
        assert router.n == {"engine": 4, "duo": 1, "coord": 1}, router.calls
        assert "plafond" not in res["detail"], res


# ------------------------------------------------------------------ 2

def test_plafond_a_moteur_local_seul():
    """`max_stage: "a"` : b et c ne sont pas appelés, et l'échec de a est
    ACTIONNABLE (motif du gate + brouillon), là où un échec d'étage c les perd."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, proof_fail, vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task(max_stage="a"))
        assert res["ok"] is False and res["stage"] == "a", res
        assert res["turns"] == 4 and router.n == {"engine": 4}, router.calls
        assert GATE_A_LIGNE in res["detail"], res
        assert NOTE_A in res["detail"], res
        assert "échoué" not in res["detail"], "aucune trace d'un lecteur du hub"
        draft = json.loads(res["answer"])
        assert draft == {"classe": "panne", "ligne_cle": BAD_LIGNE}, draft

        # même plafond par le point d'entrée direct de classify
        router = vd.arm(mod, proof_fail, vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_classify(vd.classify_task(max_stage="a"))
        assert res["stage"] == "a" and router.n == {"engine": 4}, (res, router.calls)

        # extract : le brouillon livré est la complétion de a, non gatée
        router = vd.arm(mod, vd.always_fail, vd.static(vd.GOOD), vd.static(vd.GOOD))
        res = mod.run_task(dict(vd.extract_task(), max_stage="a"))
        assert res["ok"] is False and res["stage"] == "a" and res["turns"] == 3, res
        assert router.n == {"engine": 3}, router.calls
        assert GATE_A_JSON in res["detail"] and NOTE_A in res["detail"], res
        assert res["answer"] == "je ne sais pas du tout", res


# ------------------------------------------------------------------ 3

def test_plafond_a_sur_un_succes_ne_change_rien():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, vd.static(vd.GOOD), vd.static(vd.GOOD), vd.static(vd.GOOD))
        res = mod.run_task(dict(vd.extract_task(), max_stage="a"))
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 1, res
        assert res["detail"] == "" and router.n == {"engine": 1}, (res, router.calls)

        good_cls = lambda n, c: 'panne"}' if n == 1 else "2"  # noqa: E731
        router = vd.arm(mod, good_cls, vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task(max_stage="a"))
        assert res["ok"] is True and res["stage"] == "a" and res["turns"] == 2, res
        assert res["detail"] == "" and router.n == {"engine": 2}, (res, router.calls)
        draft = json.loads(res["answer"])
        assert draft["ligne_cle"] == "  FileNotFoundError: le disque est plein", draft


# ------------------------------------------------------------------ 4

def test_plafond_b_deux_motifs_et_jamais_le_coordinateur():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, proof_fail, vd.static("aucun JSON ici"),
                        vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task(max_stage="b"))
        assert res["ok"] is False and res["stage"] == "b", res
        assert res["turns"] == 5 and router.n == {"engine": 4, "duo": 1}, router.calls
        assert GATE_A_LIGNE in res["detail"], f"le motif de a reste lisible : {res}"
        assert f"second lecteur {vd.DUO} échoué" in res["detail"], res
        assert NOTE_B in res["detail"] and "coordinateur hub échoué" not in res["detail"], res

        # b passe : le plafond n'a rien coûté, le coordinateur reste muet
        router = vd.arm(mod, proof_fail, vd.static(vd.CLS_GOOD), vd.static(vd.CLS_GOOD))
        res = mod.run_task(vd.classify_task(max_stage="b"))
        assert res["ok"] is True and res["stage"] == "b" and res["turns"] == 5, res
        assert res["detail"] == "" and router.n == {"engine": 4, "duo": 1}, (res, router.calls)

        # extract aussi : deux motifs, aucun coordinateur
        router = vd.arm(mod, vd.always_fail, vd.static(GATE_A_JSON),
                        vd.static(vd.GOOD))
        res = mod.run_task(dict(vd.extract_task(), max_stage="b"))
        assert res["ok"] is False and res["stage"] == "b" and res["turns"] == 4, res
        assert router.n == {"engine": 3, "duo": 1}, router.calls
        assert GATE_A_JSON in res["detail"] and NOTE_B in res["detail"], res


# ------------------------------------------------------------------ 5

def test_plafond_invalide_est_un_reject_sans_appel():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        for bad in ("c", "A", "", "ab", 1, True, ["a"], {"a": 1}):
            router = vd.arm(mod, vd.static(vd.GOOD), vd.static(vd.GOOD),
                            vd.static(vd.GOOD))
            res = mod.run_task(dict(vd.classify_task(), max_stage=bad))
            assert res["stage"] == "reject" and res["ok"] is False, (bad, res)
            assert res["turns"] == 0 and res["answer"] == "", (bad, res)
            assert res["detail"].startswith("max_stage:"), (bad, res)
            assert router.calls == [], (bad, router.calls)
            res = mod.run_classify(dict(vd.classify_task(), max_stage=bad))
            assert res["stage"] == "reject" and router.calls == [], (bad, res)


def test_lot_plafond_invalide_400_avant_execution():
    """Le lot valide AVANT d'exécuter : un plafond invalide ne doit pas coûter
    un seul appel modèle sur 32 éléments."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, vd.static(vd.GOOD), vd.static(vd.GOOD), vd.static(vd.GOOD))
        mod.Handler.log_message = lambda self, fmt, *args: None
        srv = mod.ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            port = srv.server_address[1]
            lot = {"type": "extract", "fields": ["modele", "date"],
                   "items": [vd.DATA, vd.DATA], "max_stage": "z"}
            try:
                vd._post(port, "/v1/tasks", lot)
            except urllib.error.HTTPError as exc:
                assert exc.code == 400, exc.code
                body = json.load(exc)
                assert "max_stage" in json.dumps(body), body
            else:
                raise AssertionError("plafond invalide : lot accepté")
            assert router.calls == [], router.calls

            # plafond VALIDE porté par le lot : chaque élément est plafonné
            lot = {"type": "extract", "fields": ["modele", "date"],
                   "items": [vd.DATA, vd.DATA], "max_stage": "a"}
            router = vd.arm(mod, vd.always_fail, vd.static(vd.GOOD), vd.static(vd.GOOD))
            res = vd._post(port, "/v1/tasks", lot)
            assert [r["stage"] for r in res["results"]] == ["a", "a"], res
            assert res["failed"] == [0, 1] and res["ok"] is False, res
            assert router.n == {"engine": 6}, router.calls
            for r in res["results"]:
                assert NOTE_A in r["detail"], r
        finally:
            srv.shutdown()
            srv.server_close()


def test_job_plafond_invalide_est_un_reject_dans_le_job():
    """Point 5, forme JOB (mesuré 10/12 : un lot /v1/tasks vaut 400, un job
    /v1/jobs vaut 200). Le job n'est pas validé avant exécution : il est
    ACCEPTÉ, la tâche au plafond invalide devient un résultat `reject` à zéro
    appel modèle et les tâches valides avancent (« une tâche ne tue JAMAIS le
    job »). Un job accepté ne dit donc pas que tout a tourné."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vd.arm(mod, vd.static(vd.GOOD), vd.static(vd.GOOD),
                        vd.static(vd.GOOD))
        mod.Handler.log_message = lambda self, fmt, *args: None
        srv = mod.ThreadingHTTPServer(("127.0.0.1", 0), mod.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            port = srv.server_address[1]
            tasks = [dict(vd.extract_task(), max_stage="z"),
                     dict(vd.extract_task(), max_stage="a"),
                     vd.extract_task()]
            job = vd._post(port, "/v1/jobs", {"name": "plafond-invalide",
                                              "tasks": tasks})
            for _ in range(200):
                if mod._jobs[job["job_id"]]["status"] == "done":
                    break
                time.sleep(0.05)
            st = mod._jobs[job["job_id"]]
            assert job["total"] == 3 and st["status"] == "done", (job, st)
            assert st["done"] == 3 and len(st["results"]) == 3, st
            by_task = {r["task"]: r for r in st["results"]}
            rej = by_task[0]
            assert rej["stage"] == "reject" and rej["ok"] is False, rej
            assert rej["turns"] == 0 and rej["answer"] == "", rej
            assert rej["detail"].startswith("max_stage:"), rej
            for i in (1, 2):
                assert by_task[i]["stage"] == "a" and by_task[i]["ok"] is True, \
                    by_task[i]
            # le reject n'a rien coûté : 2 tâches exécutées = 2 appels moteur
            assert router.n == {"engine": 2}, router.calls
            # hors sonde, le reject compte comme un échec, jamais une réussite
            u = vd.read_usage(mod)
            assert u["jobs_total"] == 1 and u["tasks_total"] == 3, u
            assert u["ok"] == 2, u
            assert u["by_stage"]["reject"] == {"n": 1, "ok": 0}, u
        finally:
            srv.shutdown()
            srv.server_close()


# ------------------------------------------------------------------ 6

def test_plafond_ferme_le_repli_a_hub_chemin_resilient():
    """Coupure de transport : le repli reste armé (VOLTRON_FALLBACK_MODEL) mais
    un plafond l'interdit — échec transitoire, à re-POSTer."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vfb.arm_fb(mod, vfb.dying, vd.static(vd.GOOD))
        with vfb.moteur_muet(mod) as waits:
            res = mod._run_sync(dict(vd.extract_task(), max_stage="a"), "test: ")
        assert res["ok"] is False and res["stage"] == "engine-error", res
        assert res["transient"] is True, res
        assert "repli hub non tenté : plafond max_stage='a' demandé" in res["detail"], res
        assert router.n == {"engine": 1} and len(waits) == 1, (router.calls, waits)

        # ni même demandé explicitement : le plafond gagne
        with vd.patched(mod, "engine_healthy", lambda timeout=2: False):
            res = mod.run_task(dict(vd.classify_task(), max_stage="a"),
                               allow_hub_fallback=True)
        assert res["stage"] == "engine-down" and res["transient"] is True, res
        assert "fallback" not in router.n, router.calls
        assert "repli hub non tenté : plafond max_stage='a' demandé" in res["detail"], res


def test_plafond_dans_un_job_en_engine_outage_pas_de_repli():
    """Le chemin job (`_run_tasks.one`) : moteur déjà constaté muet, repli armé,
    tâche plafonnée → la tâche n'est pas lancée au hub, son motif le dit."""
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        router = vfb.arm_fb(mod, vfb.dying, vd.static(vd.GOOD))
        mod.engine_healthy = lambda timeout=2: False
        jid = "job-test-cap"
        tasks = [dict(vd.extract_task(), max_stage="a")]
        mod._jobs[jid] = {"status": "running", "name": "cap", "total": 1, "done": 0,
                          "results": [], "tasks": tasks, "probe": True, "caller": "test"}
        mod._jobs[jid]["engine_outage"] = True
        with vfb.moteur_muet(mod) as waits:
            mod._run_tasks(jid, [(0, tasks[0])], count_usage=False)
        r = mod._jobs[jid]["results"][0]
        assert r["stage"] == "engine-down" and r["transient"] is True, r
        assert "plafond max_stage='a' demandé : repli hub non tenté" in r["detail"], r
        assert router.calls == [] and waits == [], (router.calls, waits)
        assert mod._jobs[jid].get("fallback_used") is None, "le budget du job n'est pas consommé"


# ------------------------------------------------------------------ 7

def test_le_contrat_declare_le_plafond():
    with vfb.scratch() as d:
        mod = vd.load_module(d)
        task_props = mod._TASK_SCHEMA["properties"]
        assert task_props["max_stage"]["enum"] == ["a", "b"], task_props["max_stage"]
        assert "max_stage" in mod._TASKS_SCHEMA["properties"], "hérité par le lot"
        assert "max_stage" in mod._RESULT_SCHEMA["properties"]["detail"]["description"]
        assert "max_stage" in mod.CAPABILITIES["chain"]
        assert "plafond_etage" in mod.CAPABILITIES, "le contrat est découvrable"
        assert mod._stage_cap({}) == (None, "")
        assert mod._stage_cap({"max_stage": "a"}) == ("a", "")
        assert mod._stage_cap({"max_stage": "c"})[0] is None
        assert mod._stage_cap({"max_stage": "c"})[1]
        # les trois formes du refus sont découvrables SANS lire la doc
        texte = mod.CAPABILITIES["plafond_etage"]
        for attendu in ("/v1/task", "/v1/tasks", "/v1/jobs", "ACCEPTÉ"):
            assert attendu in texte, (attendu, texte)
        assert "max_stage invalide" in \
            mod.CAPABILITIES["endpoints"]["POST /v1/jobs"]["_"]


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))
