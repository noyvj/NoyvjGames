"""Milestone 1: the checker, the units and every sheet's proofs. The same tests run over every sheet as more stages are added."""

import re
from fractions import Fraction

import pytest

import catalog
import check
import units

ALL = catalog.ALL + catalog.REAL
IDS = [s["id"] for s in ALL]


def test_stages_hold_eight_sheets_each_with_unique_ids():
    assert len(IDS) == len(set(IDS))
    for stage in range(len(catalog.STAGES)):
        assert [s["number"] for s in catalog.in_stage(stage)] == list(range(1, catalog.PER_STAGE + 1))


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_the_hand_worked_answer_matches_the_exact_formula(sheet):
    if sheet["kind"] == "number":
        exact = catalog.solve(sheet)
        literal = Fraction(sheet["answer"])
        assert check.text_of(exact, sheet["places"]) == sheet["answer"]
        assert check.judge_number(exact, sheet["places"], sheet["answer"])[0] == "right", literal
    else:
        values = catalog.option_values(sheet)
        labels = [o[0] for o in sheet["options"]]
        assert labels[catalog.winner(sheet)] == sheet["answer"]
        assert sorted(values).count(values[catalog.winner(sheet)]) == 1, "the best option is not unique"
        assert 3 <= len(sheet["options"]) <= 5 and len(labels) == len(set(labels))


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_the_method_ends_at_the_answer(sheet):
    assert 3 <= len(sheet["method"]) <= 5
    assert sheet["answer"] in sheet["method"][-1].replace(",", "").replace("  ", " "), sheet["method"][-1]


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_the_answer_depends_only_on_the_listed_numbers_and_uses_every_one(sheet):
    keys = [g[0] for g in sheet["givens"]]
    assert len(keys) == len(set(keys))
    exprs = [sheet["expr"]] if sheet["kind"] == "number" else [o[1] for o in sheet["options"]]
    used = set().union(*[check.names(e) for e in exprs])
    assert used <= set(keys), "reads a number the sheet does not give"
    assert set(keys) - used == set(sheet["decoys"]), "unused data that is not marked as a decoy"


@pytest.mark.parametrize("sheet", [s for s in ALL if s["kind"] == "number"], ids=[s["id"] for s in ALL if s["kind"] == "number"])
def test_changing_a_used_number_changes_the_answer(sheet):
    """A symbolic dependency check by nudging: except for table rows, every used number matters."""
    exact = catalog.solve(sheet)
    # the rows of a table() lookup (keys k1, f1, ...) only matter when picked, so they are left out
    skip = {g[0] for g in sheet["givens"] if re.match(r"^[kf]\d$", g[0])} if "table(" in sheet["expr"] else set()
    for key, _label, value, _unit in sheet["givens"]:
        if key in sheet["decoys"] or key in skip:
            continue
        try:
            other = check.solve_expr(sheet["expr"], sheet["givens"], sheet["unit"], override={key: str(Fraction(value) * Fraction(5, 4) + 1)})
        except check.BadExpr:
            continue                        # a table lookup with no row for the nudged value still shows the number matters
        assert other != exact, key


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_mixed_units_are_explained_on_the_sheet(sheet):
    codes = [g[3] for g in sheet["givens"] if g[0] not in sheet["decoys"]]
    codes += [sheet["unit"]] if sheet["kind"] == "number" else []
    text = " ".join(sheet["reminders"]).lower()
    for base in ("mass", "length", "time"):
        seen = {units.parts(c)[base] for c in codes if base in units.parts(c)}
        if len(seen) > 1:
            for code in seen:
                assert units.UNITS[code][0] in text or units.UNITS[code][1] in text, "%s: no reminder about %s" % (sheet["id"], code)


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_answer_format_and_rounding(sheet):
    if sheet["kind"] != "number":
        return
    exact = catalog.solve(sheet)
    assert sheet["places"] in (0, 1, 2)
    if not check.terminates(exact, sheet["places"]):
        assert "decimal place" in sheet["ask"] or "whole number" in sheet["ask"], "a rounded answer must say how to round"
        half = Fraction(1, 2 * 10 ** sheet["places"])
        assert abs(exact - check.rounded(exact, sheet["places"])) < half, "the exact value sits on a half: ambiguous"
    assert sheet["unit"] in units.UNITS and all(g[3] in units.UNITS for g in sheet["givens"])


@pytest.mark.parametrize("sheet", ALL, ids=IDS)
def test_texts_are_short_and_complete(sheet):
    assert sheet["title"] and len(sheet["story"]) < 200 and sheet["ask"].endswith("?")
    assert sheet["nudge"] and sheet["first"] and sheet["scene"]


def test_wrong_and_unread_answers():
    assert check.judge_number(Fraction(45), 0, "45")[0] == "right"
    assert check.judge_number(Fraction(45), 0, "44.6")[0] == "wrong", "a whole-number answer is not loosened"
    assert check.judge_number(Fraction(45), 0, " 45.0 ")[0] == "right"
    assert check.judge_number(Fraction(42704), 0, "42,704")[0] == "right"
    assert check.judge_number(Fraction(460, 3), 1, "153.3")[0] == "right"
    assert check.judge_number(Fraction(460, 3), 1, "153.4")[0] == "wrong"
    for bad in ("", "abc", "1,5", "4 5 x", "1e3", "9" * 100, None):
        assert check.judge_number(Fraction(45), 0, bad)[0] == "unread", bad


def test_the_checker_refuses_anything_but_arithmetic_and_matches_units():
    env = {"a": units.quantity("3", "km"), "b": units.quantity("2", "s")}
    for bad in ("__import__('os')", "a.value", "a ** 2", "[a]", "a if b else a"):
        with pytest.raises(check.BadExpr):
            check.evaluate(bad, env)
    with pytest.raises(units.UnitError):
        check.evaluate("a + b", env)
    with pytest.raises(units.UnitError):
        check.solve_expr("a / b", [("a", "", "3", "km"), ("b", "", "2", "s")], "km")
    assert check.solve_expr("a / b", [("a", "", "3", "km"), ("b", "", "2", "s")], "m/s") == 1500
    assert check.rounded(Fraction(5, 2), 0) == 3 and check.text_of(Fraction(3, 2), 2) == "1.5"
    assert units.with_word("1", "kg") == "1 kilogram" and units.with_word("45", "kg") == "45 kilograms"
