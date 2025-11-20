import re
from src.latex_editor import FinalLaTeXEditor


def test_rule1_author_formatting():
    editor = FinalLaTeXEditor(verbose=False)
    text = r"\\author[Alice,Bob]{Alice,Bob}"
    result = editor.rule1_author_formatting(text)
    assert result == r"\\author[Alice and Bob]{Alice and Bob}"
    assert any(c['rule'] == 1 for c in editor.changes)


def test_rule2_title_capitalization():
    editor = FinalLaTeXEditor(verbose=False)
    text = r"\\title{an example of long title to test wrapping behavior maybe}"
    result = editor.rule2_title_capitalization(text)
    expected = r"\\title{\hyphenpenalty=10000 \exhyphenpenalty=10000 An Example of Long Title to Test Wrapping Behavior Maybe}"
    assert result == expected


def test_rule3_address_capitalization():
    editor = FinalLaTeXEditor(verbose=False)
    text = r"\\address{dept of math, usa\\\\ institute of science, china}"
    result = editor.rule3_address_capitalization(text)
    expected = "\\\\address{Dept of Math, Usa;\\\\\nInstitute of Science, China.}"
    assert result == expected


def test_rule4_limits_in_inline():
    editor = FinalLaTeXEditor(verbose=False)
    text = "Let $\\sum\\limits_{i}$ be."
    result = editor.rule4_limits_in_inline(text)
    assert "$\\sum_{i}$" in result


def test_rule5_equation_references():
    editor = FinalLaTeXEditor(verbose=False)
    text = "equation (1.2) and equations (1.3) and (1.4)"
    result = editor.rule5_equation_references(text)
    assert "Eq. (1.2)" in result
    assert "Eqs. (1.3) and (1.4)" in result


def test_rule6_upright_references_in_italic():
    editor = FinalLaTeXEditor(verbose=False)
    text = r"\\begin{theorem}(i) holds\\end{theorem}"
    result = editor.rule6_upright_references_in_italic(text)
    assert "\\textup{(i)}" in result


def test_rule7_standardize_ie_eg():
    editor = FinalLaTeXEditor(verbose=False)
    text = "We use i.e. for example and e.g. more."
    result = editor.rule7_standardize_ie_eg(text)
    assert "i.e.," in result and "e.g.," in result


def test_rule8_consecutive_variables():
    editor = FinalLaTeXEditor(verbose=False)
    text = "x_1, x_2, x_3, ..., x_5"
    result = editor.rule8_consecutive_variables(text)
    assert "x_1,...,x_5" in result


def test_rule9_pluralize_environment_refs():
    editor = FinalLaTeXEditor(verbose=False)
    text = "Lemma 1.1 and Lemma 1.2"
    result = editor.rule9_pluralize_environment_refs(text)
    assert result == "Lemmas 1.1 and 1.2"


def test_rule10_unify_citations():
    editor = FinalLaTeXEditor(verbose=False)
    text = "See [1], [2], [3] and also \\cite{a} and \\cite{b}."
    result = editor.rule10_unify_citations(text)
    assert "[1-3]" in result
    assert "\\cite{a,b}" in result


def test_rule11_lhs_rhs():
    editor = FinalLaTeXEditor(verbose=False)
    text = "left-hand-side equals right-hand-side"
    result = editor.rule11_lhs_rhs(text)
    assert "LHS" in result and "RHS" in result


def test_rule12_theorem_citations():
    editor = FinalLaTeXEditor(verbose=False)
    text = r"\\begin{theorem}{\\cite{a}}\\label{t1}Text\\end{theorem}"
    result = editor.rule12_theorem_citations(text)
    assert r"\\begin{theorem}[\hspace{1pt}\cite{a}]\\label{t1}" in result
