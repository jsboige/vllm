#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate of the `numbers` contract on unit-glued numbers, as real logs write them.

Measured on 2026-12-24 with windows of the seat logs (#624): the gate refused
correct values copied from `0.84s` / `126car`, and never looked at an invented
number carrying a unit.

Run: python -m pytest myia_vllm/scripts/testing/test_voltron_numbers_gate.py -v
"""
import os
import tempfile

from test_voltron_extract_spec import load_module

DATA = ("[2026-12-24T06:29:04Z] GEN OK 0.84s stage=a answer=126car. http=200\n"
        "model Qwen3-9B, 16GB, job fable51, version v0.32.0")


def gate(wanted, data=DATA):
    mod = load_module(tempfile.mkdtemp(prefix="vhs_"))
    built = mod.build_contract({"type": "numbers", "data": data,
                                "report_prompt": "x", "numbers": wanted})
    return built[2]


def test_correct_value_of_a_unit_glued_number_is_accepted():
    assert gate(["0.84"])("Latence 0.84, code 200.") == (True, "")
    assert gate(["126"])("Longueur 126 pour le code 200.") == (True, "")
    assert gate(["16"])("Il y a 16 gigas, latence 0.84s.") == (True, "")


def test_invented_number_carrying_a_unit_is_refused():
    for invented in ("9999ms", "77s", "42GB", "5x"):
        ok, why = gate(["200"])(f"Code 200 apres {invented}.")
        assert ok is False, invented
        assert "invent" in why, why


def test_digits_inside_an_identifier_are_still_not_numbers():
    # « 51 » of fable51 stays unusable as a recited value, as before
    ok, why = gate(["200"])("Code 200, on en compte 51.")
    assert ok is False and "51" in why, why
    # and naming the identifier itself invents nothing
    assert gate(["200"])("Code 200 pour fable51.") == (True, "")


def test_ordinals_are_not_checked():
    assert gate(["200"])("Le 1er essai et la 2e sonde rendent 200.") == (True, "")


def test_decimal_fragments_are_not_independent_numbers():
    for value in ("84", "0", "0.8"):
        ok, _ = gate(["200"])(f"Code 200, latence {value}.")
        assert not ok, value
    for value in ("84", "0"):
        ok, _ = gate([value])("Latence 0.84s.")
        assert not ok, value
    assert gate(["0.84"])("Latence 0.84s.") == (True, "")
    assert gate(["1,25"], "Valeur 1,25s")("Valeur 1,25s.") == (True, "")


def test_decimal_comma_and_point_are_the_same_number():
    # a French report writes 0,84 for a log that says 0.84s
    assert gate(["0.84"])("Latence 0,84 s.") == (True, "")
    assert gate(["0,84"])("Latence 0.84s.") == (True, "")


def test_unspaced_list_is_read_item_by_item():
    data = "ids 1,2,3 code 200"
    assert gate(["2"], data)("Code 200, ids 1, 2 et 3.") == (True, "")
    assert gate(["200"], data)("Code 200, ids 1,2,3.") == (True, "")
    ok, why = gate(["200"], data)("Code 200, id 4.")
    assert ok is False and "4" in why, why


def test_missing_wanted_number_is_still_refused():
    ok, why = gate(["126"])("Code 200.")
    assert ok is False and "126" in why, why
