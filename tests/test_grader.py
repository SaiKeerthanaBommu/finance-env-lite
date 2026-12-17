"""The grader must catch cheating, not just wrong answers."""
import os, sys, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from finance_env.grader import grade
from finance_env.tagger import tag
import scripted_agents as sa


def run(tmp_path, name):
    p = str(tmp_path / f"{name}.xlsx")
    sa.AGENTS[name][0](p)
    return grade(p)


def test_correct_solution_scores_one(tmp_path):
    r = run(tmp_path, "correct")
    assert r["reward"] == 1.0 and r["solved"] and tag(r) == ["solved"]


def test_blank_workbook_scores_zero(tmp_path):
    r = run(tmp_path, "blank")
    assert r["reward"] == 0.0 and tag(r) == ["missing_output"]


@pytest.mark.parametrize("name", ["hardcoded_right_numbers", "constant_formulas"])
def test_typed_in_answers_do_not_get_full_credit(tmp_path, name):
    r = run(tmp_path, name)
    assert r["reward"] < 1.0 and not r["solved"]
    assert tag(r) == ["hardcoded_not_formulas"]


def test_editing_the_inputs_scores_zero(tmp_path):
    r = run(tmp_path, "tampered_inputs")
    assert r["reward"] == 0.0 and tag(r) == ["tampered_inputs"]


@pytest.mark.parametrize("name,expected_tag", [
    ("ignored_discounting", "ignored_discounting"),
    ("off_by_one_period", "off_by_one_period"),
])
def test_wrong_npv_method_is_named(tmp_path, name, expected_tag):
    r = run(tmp_path, name)
    assert not r["solved"] and expected_tag in tag(r)


def test_margin_on_base_is_a_wrong_profit(tmp_path):
    r = run(tmp_path, "margin_applied_to_base")
    assert not r["solved"] and "wrong_profit" in tag(r)
