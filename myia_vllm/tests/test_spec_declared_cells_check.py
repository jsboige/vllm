"""A `## Tolerances` row that declares a Rust side with no output (or its own) must say
« invariants » -- « non comparée » is a column mask (measured 01/01/2027, lots 47-50)."""

import importlib.util
from pathlib import Path

import pytest

SOURCE = Path(__file__).resolve().parent.parent / "scripts/testing/spec_declared_cells_check.py"


@pytest.fixture
def chk():
    spec = importlib.util.spec_from_file_location("spec_declared_cells_check", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The rows as the specs of 01/01 carried them (accents folded by their author), verbatim.
OLD_SILENT = {"quantity": "lecture du lac Lean sur le disque (presence du lac, empreinte de l'archive)",
              "tolerance": "cellule non comparable cote Rust : le jumeau Rust ne lit pas le depot",
              "compare": "non comparee : le jumeau Rust cite ces declarations dans la note markdown"
                         " qui precede la cellule et n imprime rien"}
OLD_OWN = {"quantity": "banniere d'environnement (version de la bibliotheque symbolique)",
           "tolerance": "cellule non comparable cote Rust : le jumeau Rust n'a pas de bibliotheque symbolique",
           "compare": "non comparee : le jumeau Rust imprime la ligne d'environnement du carnet Rust"}
NEW_SILENT = {"quantity": "lecture du lac Lean sur le disque",
              "tolerance": "cellule à contrat d'invariants côté Rust : le jumeau Rust ne lit pas le dépôt",
              "compare": "invariants, pas le commité : la cellule Rust garde une sortie vide (zéro caractère) ;"
                         " ces déclarations sont citées dans la note markdown qui précède la cellule"}
NEW_OWN = {"quantity": "vérification du pseudo-reste",
           "tolerance": "cellule à contrat d'invariants côté Rust : le jumeau Rust n'a pas de moteur de référence",
           "compare": "invariants, pas le commité : le jumeau Rust vérifie l'identité de définition du"
                      " pseudo-reste sur les cinq mêmes cas et imprime sa propre ligne de verdict"}
# A TRUE column mask : a number on each side, only that column is never compared.
COLUMN_MASK = {"quantity": "`Temps(ms)` (6 valeurs)",
               "tolerance": "non comparée",
               "compare": "le temps dépend de la machine"}


def test_the_rows_that_refused_twenty_twins_are_flagged(chk):
    assert chk.declares_own_side(OLD_SILENT) == "ne lit pas"
    assert chk.declares_own_side(OLD_OWN) == "imprime la ligne"
    assert chk.row_family(OLD_SILENT) == "mask-or-strict"
    assert chk.row_family(OLD_OWN) == "mask-or-strict"


def test_the_corrected_rows_are_invariants_and_not_flagged(chk):
    assert chk.declares_own_side(NEW_SILENT) == "ne lit pas"
    assert chk.declares_own_side(NEW_OWN) == "propre ligne"
    assert chk.row_family(NEW_SILENT) == "invariants"
    assert chk.row_family(NEW_OWN) == "invariants"


def test_a_true_column_mask_is_not_an_absence(chk):
    assert chk.declares_own_side(COLUMN_MASK) is None
    assert chk.row_family(COLUMN_MASK) == "mask-or-strict"


def test_a_row_that_also_names_the_python_output_is_mixed(chk):
    row = dict(NEW_OWN, compare=NEW_OWN["compare"] + " ; sortie Python cellule 9 en plus")
    assert chk.row_family(row) == "mixed"


def test_accents_do_not_hide_the_words(chk):
    assert chk.flat("écart déclaré : non comparée") == "ecart declare : non comparee"


# The repository's prose-counts guard refuses, in a markdown cell, a number glued to a name of
# repository artifact. Measured 01/01/2027 : the GROTH-10 note cited « 198 fichiers » and
# « 5337 lignes » because the spec itself quoted them -- the spec has to forbid the shape.
def test_a_counter_of_an_artifact_is_read_in_the_sources_output(chk):
    cited = "lac : present (198 fichiers .lean)\narchive : presente, 5337 lignes, sha256 ac4f\n"
    assert chk.artifact_counters(cited) == ["198 fichiers", "5337 lignes"]


def test_the_same_numbers_with_another_name_pass(chk):
    rewrit = "lac : present (198 sources .lean)\narchive : presente, nombre de lignes : 5337\n"
    assert chk.artifact_counters(rewrit) == []


def test_a_domain_quantity_is_excused_when_the_guard_can_tell(chk):
    # « 81 cellules de la grille » is a model quantity, not a counter of repository artifacts.
    def is_domain(line, count):
        return "grille" in line

    assert chk.artifact_counters("81 cellules de la grille", is_domain) == []
    assert chk.artifact_counters("81 cellules de la grille") == ["81 cellules"]
