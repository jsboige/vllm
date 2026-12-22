"""Unit tests of `myia_vllm/scripts/adoption/mini_tests/blocks.py`, written by a local model, kept by execution.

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
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/mini_tests/blocks.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_blocks", SOURCE)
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


# bound_names: 7 of 7 modified versions detected
def test_bound_names_async_function_def_returns_single_name():
    node = ast.parse("async def f(): pass").body[0]
    assert mod.bound_names(node) == ["f"]


def test_bound_names_handles_unsupported_and_assignment_nodes():
    assert mod.bound_names(ast.parse("pass").body[0]) == []
    assert mod.bound_names(ast.parse("1 + 1").body[0]) == []
    assert mod.bound_names(ast.parse("a = 1\nb = 2").body[1]) == ["b"]


# constant_path: 17 of 21 modified versions detected
def call(func, *args):
    return ast.Call(func=func, args=args, keywords=[])


def call_2(func, *args, **kwargs):
    return ast.Call(func=func, args=args, keywords=kwargs.get("keywords", []))


def const(value):
    return ast.Constant(value=value)


def name(id):
    return ast.Name(id=id, ctx=ast.Load())


def attr(value, attr_name):
    return ast.Attribute(value=value, attr=attr_name)


def test_constant_path_rejects_invalid_or_nested_calls():
    assert mod.constant_path(ast.Name(id="open", ctx=ast.Load())) is False
    assert mod.constant_path(call(call(ast.Name(id="open", ctx=ast.Load()), "x"), "y")) is False
    assert mod.constant_path(ast.Constant(value="x")) is False


def test_constant_path_accepts_open_and_rejects_print():
    assert mod.constant_path(call_2(name("open"), const("x"), keywords=[ast.keyword(arg="mode", value=const("r"))])) is True
    assert mod.constant_path(call_2(name("print"), const("x"))) is False


def test_constant_path_accepts_path_with_keyword_argument():
    node = call_2(
        attr(call_2(name("Path"), keywords=[ast.keyword(arg="name", value=const("x"))]), "touch"),
    )
    assert mod.constant_path(node) is True


# import_refusal: 12 of 13 modified versions detected
def make_import_3(names, func=False):
    stmt = ast.Import(names=[ast.alias(name) for name in names])
    if not func:
        return stmt
    return ast.FunctionDef(
        name="f",
        args=ast.arguments(
            posonlyargs=[],
            args=[],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[],
            kwarg=None,
        ),
        body=[stmt],
        returns=None,
    )


def test_from_import_of_allowed_module_is_accepted():
    node = ast.ImportFrom(
        module="pytest",
        names=[ast.alias("raises", asname=None)],
        level=0,
    )
    assert mod.import_refusal(node) is None


def test_import_refusal_of_allowed_root_with_forbidden_leaf_is_refused():
    node = make_import_3(["pytest.skip"])
    assert mod.import_refusal(node) == "import of pytest, skip"


# without_broken: 13 of 13 modified versions detected
def test_without_broken_empty_input_has_no_errors():
    kept, errors = mod.without_broken("")

    assert kept == ""
    assert errors == []


def test_without_broken_isolates_one_broken_block():
    code = "def good():\n    return 1\n\nbad = (\n\n"

    kept, errors = mod.without_broken(code)

    assert kept == "\ndef good():\n    return 1\n"
    assert errors == ["block: syntax error: '(' was never closed"]


def test_without_broken_error_name_uses_async_function_name():
    code = "async def async_name(\n\n"

    kept, errors = mod.without_broken(code)

    assert kept == ""
    assert errors == ["async_name: syntax error: '(' was never closed"]
