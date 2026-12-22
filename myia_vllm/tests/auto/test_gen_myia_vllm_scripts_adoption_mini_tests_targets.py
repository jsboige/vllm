"""Unit tests of `myia_vllm/scripts/adoption/mini_tests/targets.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import ast
import importlib.util
import pytest
import sys
import types
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/mini_tests/targets.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_targets", SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mod = _load()


@pytest.fixture(autouse=True)
def _module_as_loaded():
    """What a test replaces in the module does not outlive the test."""
    before = dict(vars(mod))
    yield
    vars(mod).clear()
    vars(mod).update(before)


# imported_modules: 12 of 12 modified versions detected
@pytest.fixture
def mod_ast():
    mod.ast = types.SimpleNamespace(Import=ast.Import, ImportFrom=ast.ImportFrom)
    return mod


def test_imported_modules_regular_imports(mod_ast):
    tree = ast.parse("import torch\nimport torch.nn\nimport os.path")
    assert mod.imported_modules(tree) == {"torch", "os"}


def test_imported_modules_mixed_and_duplicate_names(mod_ast):
    tree = ast.parse(
        "import torch\n"
        "import torch.nn\n"
        "from . import helper\n"
        "from .sub import helper\n"
        "from package.module import fn\n"
        "import os.path"
    )
    assert mod.imported_modules(tree) == {"torch", ".", "package", "os"}


# is_test_file: 8 of 8 modified versions detected
@pytest.fixture
def root(tmp_path):
    return tmp_path / "src" / "pkg"


def test_is_test_file_prefixed_name(root):
    path = root / "test_foo.py"
    assert mod.is_test_file(path) is True


def test_is_test_file_suffix_name(root):
    path = root / "foo_test.py"
    assert mod.is_test_file(path) is True


def test_is_test_file_tests_directory(root):
    path = root / "tests" / "helpers.py"
    assert mod.is_test_file(path) is True


def test_is_test_file_boundary_exact_conftest(root):
    path = root / "conftest.py"
    assert mod.is_test_file(path) is True
    path = root / "conftest.py.bak"
    assert mod.is_test_file(path) is False
