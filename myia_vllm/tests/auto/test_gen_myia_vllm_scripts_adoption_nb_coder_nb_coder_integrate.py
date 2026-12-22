"""Unit tests of `myia_vllm/scripts/adoption/nb_coder/nb_coder_integrate.py`, written by a local model, kept by execution.

A test is here because it passes on the code of commit 51d5140b65 and fails on at
least one modified version of the function it covers. The figure next to each
function is the share of its modified versions that these tests detect.
A failure means the behaviour changed: if that is what you wanted, update or
delete the test. Generator: jsboige/vllm, myia_vllm/scripts/adoption/mini_tests.
"""

import importlib.util
import json
import pytest
import sys
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent / "../../scripts/adoption/nb_coder/nb_coder_integrate.py").resolve()


def _load():
    if str(SOURCE.parent) not in sys.path:
        sys.path.insert(0, str(SOURCE.parent))
    spec = importlib.util.spec_from_file_location("gen_nb_coder_integrate", SOURCE)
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


# _conformance_summary: 5 of 5 modified versions detected
@pytest.fixture
def plan() -> dict:
    return {
        "path": "file.txt",
        "text": "keep me",
        "entry": "ignored",
        "version": "1",
        "name": "n",
        "score": 42,
    }


def test_conformance_summary_filters_exactly_the_three_reserved_keys(plan):
    assert mod._conformance_summary(plan) == {
        "version": "1",
        "name": "n",
        "score": 42,
    }


def test_conformance_summary_keeps_empty_plan() -> dict:
    assert mod._conformance_summary({}) == {}


# _csharp_gap: 11 of 13 modified versions detected
@pytest.fixture
def cs_code():
    return {0, 1, 2}


def test_csharp_gap_missing_code_cell_returns_structure_mismatch(cs_code):
    result = mod._csharp_gap(5, "txt", "got", "ref", cs_code)
    assert result == (
        "Le carnet C# n'a pas de cellule de code à l'index 5 "
        "(structure de cellules différente du jumeau Python)"
    )


def test_csharp_gap_empty_output_cell_returns_no_output(cs_code):
    result = mod._csharp_gap(0, "", "got", "ref", cs_code)
    assert result == "La cellule C# 0 ne porte pas de sortie"


def test_csharp_gap_none_cs_got_returns_missing_anchors(cs_code):
    result = mod._csharp_gap(0, "txt", None, "ref", cs_code)
    assert result == (
        "La cellule C# 0 n'imprime pas les lignes-ancres de durée "
        "du segment Python"
    )


def test_csharp_gap_real_difference_reports_first_diff(cs_code):
    got = "a « (Gale-Shapley) »\n"
    ref = "a « (Gale-Shapley, twin C# »)\n"
    result = mod._csharp_gap(0, "txt", got, ref, cs_code)
    assert result == (
        "La cellule C# 0 diffère du texte Python "
        "(ligne 1 : « a « (Gale-Shapley) » » contre "
        "« a « (Gale-Shapley, twin C# ») » côté Python)"
    )


def test_csharp_gap_crlf_boundary_at_diff_window_uses_dotnet_note(cs_code):
    got = "a" + "0" * 59 + " « (Gale-Shapley) »\r\n"
    ref = "a" + "0" * 59 + " « (Gale-Shapley) »\n"
    result = mod._csharp_gap(0, "txt", got, ref, cs_code)
    assert result == (
        "La cellule C# 0 ne diffère du Python que par ses fins de "
        "ligne CRLF (noyau .NET)"
    )


# _durations_only_diff: 8 of 9 modified versions detected
def test_durations_only_diff_normalizes_crlf_and_cr() -> None:
    assert mod._durations_only_diff("1.8\r\n2.8", "1.8\n2.8") is True
    assert mod._durations_only_diff("1.8\r2.8", "1.8\n2.8") is True
    assert mod._durations_only_diff("\r\n\r", " \n  \n ") is True
    assert mod._durations_only_diff("1.8\r\r2.8", "1.8\n\n2.8") is True


def test_durations_only_diff_mask_is_per_line() -> None:
    assert mod._durations_only_diff("1.0\n2.0", "9.9\n3.0") is True
    assert mod._durations_only_diff("1.0\n2.0", "9.9\n3.0\n") is False
    assert mod._durations_only_diff("1.0\n2.0", "9.9\n3.0\n\n") is False
    assert mod._durations_only_diff("1.0\n2.0", "9.9\n3.0\n\n\n") is False


# _extract: 5 of 5 modified versions detected
def test_extract_no_match_returns_none():
    assert mod._extract("nothing", r"missing") is None


def test_extract_first_group_overrides_group_zero_when_grouped():
    assert mod._extract("x", r"(x)") == "x"
    assert mod._extract("x", r"x") == "x"


# _family_label: 11 of 12 modified versions detected
@pytest.fixture
def md_cells():
    return [{"cell_type": "markdown", "source": "[Version C#](base-CSharp.ipynb)"}]


def test_ignores_non_markdown_cells(md_cells):
    cells = [
        {"cell_type": "code", "source": "[jumeau C#](base-CSharp.ipynb)"},
        {"cell_type": "markdown", "source": "[twin C#](base-CSharp.ipynb)"},
    ]
    assert mod._family_label(cells, "base", "rust") == "twin rust"


def test_mirror_accepts_family_links_with_deep_path_prefixes():
    cells = [{"cell_type": "markdown", "source": "[Version C#](a/b/c/d/base-CSharp.ipynb)"}]
    assert mod._family_label(cells, "base", "rust") == "Version rust"


# _has_nav_head: 4 of 4 modified versions detected
def test_has_nav_head_does_not_match_star_inside_title() -> None:
    assert mod._has_nav_head("**navi*tion**") is False


def test_has_nav_head_does_not_match_star_inside_title_false() -> None:
    assert mod._has_nav_head("**nav**ig**ation**") is False


# _label_lines: 15 of 16 modified versions detected
def test_label_lines_duration_lines_are_ignored():
    assert mod._label_lines("Resolu en 1.72 ms") == {}
    assert mod._label_lines("Temps total : 22.33 ms") == {}
    assert mod._label_lines("OK : True\nResolu en 1.72 ms") == {"OK :": "True"}


def test_label_lines_value_must_contain_a_number_or_literal():
    assert mod._label_lines("OK : True") == {"OK :": "True"}
    assert mod._label_lines("OK : false") == {"OK :": "false"}
    assert mod._label_lines("Valeur : None") == {"Valeur :": "None"}
    assert mod._label_lines("Num : 42") == {"Num :": "42"}
    assert mod._label_lines("Num : 3.14") == {"Num :": "3.14"}
    assert mod._label_lines("Dic : {1: 2}") == {"Dic :": "{1: 2}"}
    assert mod._label_lines("Num : True de Coûts contrastés") == {}


# _list_item_end: 13 of 13 modified versions detected
@pytest.fixture
def lines():
    return [
        "- alpha",
        "  continuation",
        "    nested",
        "  still here",
        "- beta",
        "plain",
    ]


def test_list_item_end_includes_indented_continuations_until_next_bullet(lines):
    assert mod._list_item_end(lines, 0) == 3


def test_list_item_end_includes_one_space_continuation():
    assert mod._list_item_end(["- item", " only"], 0) == 1


# _nav_edge_exists: 24 of 27 modified versions detected
def cell(text):
    return {"cell_type": "markdown", "source": text}


def test_markdown_cell_matches_cell_level_navigation_keyword_without_link_text_or_line_marker():
    cells = [cell("This is the navigation to the next notebook.\n[my_notebook.ipynb](./my_notebook.ipynb)")]
    assert mod._nav_edge_exists(cells, "my_notebook.ipynb")


def test_markdown_cell_cell_navigation_keyword_is_case_insensitive():
    cells = [
        {
            "cell_type": "markdown",
            "source": "[here](./target)",
        }
    ]
    assert mod._nav_edge_exists(cells, "target") is False
    cells[0]["source"] = "Navigation: [here](./target)"
    assert mod._nav_edge_exists(cells, "target") is True
    cells[0]["source"] = "NAVIGATION: [here](./target)"
    assert mod._nav_edge_exists(cells, "target") is True


def test_markdown_cell_scans_all_link_targets_in_cell():
    cells = [
        {
            "cell_type": "markdown",
            "source": "[old](./a) [next](./target)",
        }
    ]
    assert mod._nav_edge_exists(cells, "target") is True
    assert mod._nav_edge_exists(cells, "a") is True


# _nav_label: 11 of 11 modified versions detected
def test_nav_label_bare_language_returns_language():
    assert mod._nav_label("| [Python](url)", "cell", "Rust") == "Rust"


def test_nav_label_no_link_falls_back_to_cell_twin_word():
    assert mod._nav_label("| link |", "This twin is C#.", "Rust") == "twin Rust"


def test_nav_label_no_link_without_twin_uses_jumeau_default():
    assert mod._nav_label("| link |", "The cell is C#.", "Rust") == "jumeau Rust"


def test_nav_label_label_word_with_extra_word_falls_back_to_title():
    assert mod._nav_label("| [Complexity-06 C#](url)", "cell", "Rust") == "Complexity-06 Rust"


# _segments: 34 of 37 modified versions detected
def test_empty_between_anchors_is_skipped():
    text = "before\nResolu en 1 ms\n\nResolu en 2 ms\nafter"
    assert [s["text"] for s in mod._segments(text)] == ["before", "after"]
    assert len(mod._segments(text)) == 2


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "  hello  ",
            [
                {
                    "pattern": r"\A\s*(.*?)\s*\Z",
                    "text": "hello",
                    "durations": 0,
                }
            ],
        ),
        (
            "",
            [
                {
                    "pattern": r"\A\s*(.*?)\s*\Z",
                    "text": "",
                    "durations": 0,
                }
            ],
        ),
    ],
)
def test_no_duration_returns_single_pattern_and_strips_text(text, expected):
    assert mod._segments(text) == expected


def test_crlf_anchor_lines_are_stripped_before_template_build():
    text = "before\r\nResolu en 1.72 ms\r\nafter"
    segs = mod._segments(text)
    assert [s["text"] for s in segs] == ["before", "after"]
    assert segs[0]["pattern"] == (
        r"\A\s*(.*?)\s*"
        r"(?m:^Resolu\ en\ \d+(?:[.,]\d+)?\ ms\r?$)"
    )
    assert segs[1]["pattern"] == (
        r"\A(?:.*?)(?m:^Resolu\ en\ \d+(?:[.,]\d+)?\ ms\r?$)\s*(.*?)\s*\Z"
    )


# _spec_absent_reason: 9 of 11 modified versions detected
@pytest.fixture
def row():
    return {"tolerance": "1ms", "compare": "value"}


def test_other_kind_with_compare_trailing_whitespace(row):
    row["compare"] = "value  "
    reason = mod._spec_absent_reason("invariants", 7, row, "spec")
    assert reason == "contrat a invariants declare par la spec (spec, Tolerances, cellule 7) : value"


def test_duration_with_spec_ref(row):
    reason = mod._spec_absent_reason("duration", 7, row, "spec")
    assert reason == "durees en presence seule (spec spec, Tolerances, cellule 7) : 1ms"


# _table_block: 20 of 22 modified versions detected
def test_table_block_requires_contiguous_pipe_rows():
    lines = [
        "| A | B |",
        "plain text",
        "|---|---|",
    ]
    assert mod._table_block(lines, 0) is None
    assert mod._table_block(lines, 2) == (2, 2)


def test_table_block_counts_columns_from_separator_not_header_r2():
    lines = ["| A | B | C |", "|---|---|---|", "| 1 | 2 | 3 |"]
    assert mod._table_block(lines, 1) == (2, 3)


def test_table_block_walks_to_start_when_previous_row_is_not_a_pipe_row():
    lines = ["| A | B |", "plain", "| --- | --- |", "| 1 | 2 |"]
    assert mod._table_block(lines, 3) == (3, 2)


def test_table_block_strips_crlf_from_separator_before_matching():
    lines = ["| --- | --- |\r\n", "| 1 | 2 |"]
    assert mod._table_block(lines, 1) == (1, 2)


# _table_nav_row: 16 of 23 modified versions detected
def _call(bar_row, n_cols=4, label="notebook", stem="nb",
          new_name="nb.ipynb", lang="fr", origin=False):
    return mod._table_nav_row(bar_row, n_cols, label, stem,
                              new_name, lang, origin)


@pytest.fixture
def call():
    def _call(bar_row, n_cols=4, label="notebook", stem="nb",
              new_name="nb.ipynb", lang="fr", origin=False):
        return mod._table_nav_row(bar_row, n_cols, label, stem,
                                  new_name, lang, origin)
    return _call


def test_table_nav_row_when_no_link_column_falls_back_to_zero():
    bar_row = "| Name | Notes |"
    result = mod._table_nav_row(
        bar_row,
        n_cols=2,
        label="notebook",
        stem="nb",
        new_name="nb.ipynb",
        lang="fr",
        origin=True,
    )
    assert result == (
        "| [→ nb](nb.ipynb) | carnet d'origine, en fr |\n"
    )


def test_table_nav_row_empty_input_fallback(call):
    result = call("", n_cols=1)
    assert result == (
        "| [→ nb](nb.ipynb) |\n"
    )


# _window: 7 of 9 modified versions detected
def test_window_start_boundary_does_not_add_prefix() -> None:
    # start == 0: the first ellipsis is suppressed by the `if start` condition.
    assert mod._window("abcdefghij", 0) == "abcdefghij"


def test_window_nonzero_start_adds_prefix_ellipsis() -> None:
    line = "abcdefghijklmnopqrstuvwxyz"
    assert mod._window(line, 1) == "…bcdefghijklmnopqrstuvwxyz"


# rich_output_cells: 11 of 11 modified versions detected
@pytest.fixture
def notebook(tmp_path: Path) -> Path:
    return tmp_path / "notebook.ipynb"


def write_notebook(notebook: Path, notebook_data: dict) -> None:
    notebook.write_text(json.dumps(notebook_data), encoding="utf-8")


def test_rich_output_cells_returns_png_figure_cell_index(notebook: Path) -> None:
    write_notebook(
        notebook,
        {
            "cells": [
                {
                    "cell_type": "code",
                    "outputs": [
                        {
                            "output_type": "display_data",
                            "data": {
                                "text/plain": "<Figure size 640x480 with 1 Axes>",
                                "image/png": "base64",
                            },
                        }
                    ],
                }
            ],
        },
    )

    assert mod.rich_output_cells(notebook) == {0}


def test_rich_output_cells_returns_jpeg_svg_html_and_plotly_indexes(notebook: Path) -> None:
    write_notebook(
        notebook,
        {
            "cells": [
                {
                    "cell_type": "code",
                    "outputs": [
                        {"output_type": "display_data", "data": {"image/jpeg": "foo"}}
                    ],
                },
                {
                    "cell_type": "code",
                    "outputs": [
                        {"output_type": "display_data", "data": {"image/svg+xml": "foo"}}
                    ],
                },
                {
                    "cell_type": "code",
                    "outputs": [
                        {"output_type": "display_data", "data": {"text/html": "<table>"}}
                    ],
                },
                {
                    "cell_type": "code",
                    "outputs": [
                        {
                            "output_type": "display_data",
                            "data": {
                                "application/vnd.plotly.v1+json": "foo"
                            },
                        }
                    ],
                },
                {
                    "cell_type": "code",
                    "outputs": [
                        {
                            "output_type": "display_data",
                            "data": {"image/gif": "not-rich"},
                        }
                    ],
                },
            ],
        },
    )

    assert mod.rich_output_cells(notebook) == {0, 1, 2, 3}


# split_port_name: 6 of 6 modified versions detected
def test_split_port_name_empty_language_segment_is_not_matched():
    assert mod.split_port_name("port-.ipynb") == ("port-", "Rust")


def test_split_port_name_rust_suffix_is_trimmed():
    assert mod.split_port_name("port-Rust.ipynb") == ("port", "Rust")


# twin_display_lang: 5 of 5 modified versions detected
@pytest.mark.parametrize(
    "nb_rel,expected",
    [
        ("foo-CSharp.ipynb", "C#"),
        ("foo-CSharp.ipynb", "C#"),
        ("ANALYSE-08-CSharp.ipynb", "C#"),
        ("foo-Rust.ipynb", "Rust"),
        ("ANALYSE-08-Rust.ipynb", "Rust"),
        ("foo-CSharp.ipynb", "C#"),
        ("foo-Rust.ipynb", "Rust"),
        ("foo.ipynb", "Python"),
        ("ANALYSE-08-Ramsey-VdW.ipynb", "Python"),
        ("ANALYSE-08-Ramsey-VdW.ipynb", "Python"),
        ("ANALYSE-08-Ramsey-VdW.ipynb", "Python"),
    ],
)
def test_twin_display_lang(nb_rel: str, expected: str) -> None:
    assert mod.twin_display_lang(nb_rel) == expected


def test_twin_display_lang_empty_string_returns_python() -> None:
    assert mod.twin_display_lang("") == "Python"
