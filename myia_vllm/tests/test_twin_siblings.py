"""Test du detecteur de jumeaux deja presents (variantes de suffixe), d'après le cas mesuré du 02/01/2027."""
import importlib.util
import sys
from pathlib import Path

import pytest

CHEMIN = Path(__file__).resolve().parents[1] / "scripts" / "testing" / "twin_siblings.py"
spec = importlib.util.spec_from_file_location("twin_siblings", CHEMIN)
mod = importlib.util.module_from_spec(spec)
sys.modules["twin_siblings"] = mod
spec.loader.exec_module(mod)

NOMS = [
    "MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-Python.ipynb",
    "MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp.ipynb",
    "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Python.ipynb",
    "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb",
    "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-CSharp.ipynb",
    "MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-from-scratch-CSharp.ipynb",
]


def test_le_suffixe_from_scratch_est_un_jumeau():
    f = mod.freres(NOMS, "GameTheory-04l-Complexite-PPAD")
    assert f.get("csharp") == ["MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-From-Scratch-CSharp.ipynb"]
    assert f.get("python") == ["MyIA.AI.Notebooks/GameTheory/GameTheory-04l-Complexite-PPAD-Python.ipynb"]
    assert not f.get("rust")


def test_la_casse_du_suffixe_est_ignoree_mais_pas_celle_du_nom():
    f = mod.freres(NOMS, "Fallacy-01-taxonomy-intro")
    assert len(f["csharp"]) == 2
    assert f["rust"] == ["MyIA.AI.Notebooks/GenAI/FallacyDetection/Fallacy-01-taxonomy-intro-Rust.ipynb"]


def test_un_prefixe_different_n_est_pas_un_jumeau():
    f = mod.freres(NOMS, "GameTheory-04l-Complexite-PPADX")
    assert not f.get("csharp")
    assert not f.get("python")
