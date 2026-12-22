"""Unit tests of `myia_vllm/scripts/adoption/mini_tests/mutate.py`, written by a local model, kept by execution.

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

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/mini_tests/mutate.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_mutate", SOURCE)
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


# _diff: 9 of 9 modified versions detected
def test_diff_empty_after_with_before():
    assert mod._diff("a\nb", "") == ("a", "")


def test_diff_extra_lines_before_shared_lines_r1():
    assert mod._diff("a\nb\nc", "a\nb") == ("c", "<removed>")


# _docstring_node: 5 of 5 modified versions detected
def test_docstring_node_returns_none_for_empty_body():
    func = ast.FunctionDef(
        name="f",
        args=ast.arguments(args=[], vararg=None, kwonlyargs=[],
                           kwarg=None, defaults=None),
        body=[],
        decorator_list=[],
    )
    assert mod._docstring_node(func) is None


def test_docstring_node_accepts_any_string_value():
    func = ast.FunctionDef(
        name="f",
        args=ast.arguments(args=[], vararg=None, kwonlyargs=[],
                           kwarg=None, defaults=None),
        body=[
            ast.Expr(value=ast.Constant(value="")),
        ],
        decorator_list=[],
    )
    assert mod._docstring_node(func) is func.body[0].value


# _is_text: 5 of 5 modified versions detected
@pytest.mark.parametrize(
    "node",
    [
        ast.JoinedStr(value=[]),
        ast.JoinedStr(value=[ast.Constant(value="hello")]),
        ast.Constant(value="plain string"),
        ast.Constant(value=b"bytes"),
        ast.Constant(value=b"bytes with spaces"),
    ],
)
def test_is_text_accepts_joined_strings_and_str_or_bytes_constants(node):
    assert mod._is_text(node) is True


def test_is_text_rejects_empty_list_like_constants():
    assert mod._is_text(ast.Constant(value=[])) is False
    assert mod._is_text(ast.Constant(value=())) is False


# _sites: 25 of 40 modified versions detected
def make_func(body, args=None, returns=None, docstring=None):
    args = args if args is not None else ast.arguments(
        posonlyargs=[],
        args=[],
        vararg=None,
        kwonlyargs=[],
        kw_defaults=[],
        kwarg=None,
    )
    func = ast.FunctionDef(
        name="f",
        args=args,
        body=body,
        returns=returns,
    )
    if docstring is not None:
        body.insert(0, ast.Expr(value=ast.Constant(value=docstring)))
    return func


def make_func_2(body, args=None, returns=None, docstring=None):
    args = args if args is not None else ast.arguments(
        posonlyargs=[],
        args=[],
        vararg=None,
        kwonlyargs=[],
        kw_defaults=[],
        kwarg=None,
    )
    func = ast.FunctionDef(name="f", args=args, body=body, returns=returns)
    if docstring is not None:
        body.insert(0, ast.Expr(value=ast.Constant(value=docstring)))
    return func


def test_signature_defaults_skipped_body_return_included():
    func = make_func(
        body=[
            ast.Return(value=ast.Name(id="x", ctx=ast.Load())),
        ],
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(arg="x", annotation=ast.Name(id="x", ctx=ast.Load()))],
            vararg=None,
            kwonlyargs=[],
            kw_defaults=[ast.Constant(value=1)],
            kwarg=None,
        ),
        returns=ast.Name(id="x", ctx=ast.Load()),
    )
    sites = mod._sites(func)
    assert sites == [("return", 2, None)]


def test_compare_ops_each_produce_one_site():
    func = make_func(
        body=[
            ast.Expr(
                value=ast.Compare(
                    left=ast.Name(id="x", ctx=ast.Load()),
                    ops=[
                        ast.Lt(),
                        ast.LtE(),
                        ast.Gt(),
                        ast.GtE(),
                        ast.Eq(),
                        ast.NotEq(),
                        ast.In(),
                        ast.NotIn(),
                        ast.Is(),
                        ast.IsNot(),
                    ],
                    comparators=[ast.Name(id="y", ctx=ast.Load())],
                )
            )
        ]
    )
    sites = mod._sites(func)
    assert sites == [("compare", 3, i) for i in range(10)]


def test_docstring_and_fstring_constants_excluded():
    func = make_func(
        body=[
            ast.Expr(
                value=ast.JoinedStr(
                    values=[
                        ast.Constant(value="doc"),
                        ast.FormattedValue(
                            value=ast.Name(id="x", ctx=ast.Load()),
                            conversion=-1,
                        ),
                    ]
                )
            )
        ],
        docstring="doc",
    )
    assert mod._sites(func) == []


def test_binop_text_side_is_ignored():
    func = make_func_2(
        body=[
            ast.Expr(
                value=ast.BinOp(
                    left=ast.Name(id="x", ctx=ast.Load()),
                    op=ast.Add(),
                    right=ast.Constant(value=""),
                )
            )
        ]
    )
    assert mod._sites(func) == []
