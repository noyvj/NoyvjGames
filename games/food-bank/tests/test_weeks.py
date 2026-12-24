"""The 36 weeks are fair: the planner finds a Full week within the money in every one, its cost is the stored par, the stored plan is valid, the
obvious cheapest-first plan fails in the starred weeks, no donation is unusable, and nothing is random or timed."""

import re
from pathlib import Path

import pytest

import foods
import households
import model
import plan as planner
import weeks

GAME_DIR = Path(__file__).resolve().parent.parent
BANNED = ("poor", "needy", "unfortunate", "victim", "suffer", "pity", "charity case", "struggling", "helpless", "desperate", "lazy", "starving",
          "less fortunate", "handout")


def test_there_are_36_weeks_in_six_seasons():
    assert weeks.TOTAL == 36 and [len(s["weeks"]) for s in weeks.SEASONS] == [6] * 6
    assert len(set(weeks.ORDER)) == 36
    assert [len(s["weeks"][0]["families"]) for s in weeks.SEASONS] == [3, 4, 4, 4, 5, 6]


@pytest.mark.parametrize("wid", weeks.ORDER)
def test_the_stored_plan_is_a_full_week_at_par_within_the_money(wid):
    week = weeks.BY_ID[wid]
    assert model.problem(week, week["plan"]) == ""
    result = model.judge(week, week["plan"])
    assert result["stamp"] == model.PAR and result["cost"] == week["par"] <= sum(week["income"])


@pytest.mark.parametrize("wid", weeks.ORDER)
def test_the_planner_agrees_that_par_is_the_cheapest_full_week(wid):
    week = weeks.BY_ID[wid]
    cost, plan = planner.solve(week)
    assert cost == week["par"]
    assert model.judge(week, plan)["stamp"] == model.PAR


def test_the_obvious_plan_fails_in_every_starred_week():
    starred = [w for w in weeks.ALL if w["starred"]]
    assert len(starred) >= 18
    for week in starred:
        plan = model.greedy(week)
        assert model.SHORT in model.judge(week, plan)["status"].values(), week["id"]


def test_every_donated_lot_can_be_used_by_somebody():
    for week in weeks.ALL:
        for food, qty, arrive, until in week["lots"]:
            assert qty >= 1 and 1 <= arrive <= until <= 7, (week["id"], food)
            assert any(any(arrive <= d <= until for d in f["days"]) and not foods.blocked(households.BY_ID[f["id"]], foods.BY_ID[food])
                       for f in week["families"]), (week["id"], food)


def test_week_data_is_well_formed():
    for week in weeks.ALL:
        ids = [f["id"] for f in week["families"]]
        assert len(ids) == len(set(ids)) and set(ids) <= set(households.BY_ID)
        assert len(week["income"]) == 7 and week["income"][0] > 0
        assert week["volunteer"] in [v["id"] for v in households.VOLUNTEERS]
        for f in week["families"]:
            assert f["days"] and set(f["days"].values()) <= {"van", "collect"} and set(f["wants"]) <= set(foods.WANT_NAMES)


def test_every_household_comes_round_often_enough_for_all_its_notes():
    seen = {h["id"]: 0 for h in households.HOUSEHOLDS}
    for week in weeks.ALL:
        for family in week["families"]:
            seen[family["id"]] += 1
    assert min(seen.values()) >= households.NOTE_AT[-1]
    assert len(households.PEOPLE) == 24


def test_respectful_words_only():
    text = " ".join((GAME_DIR / name).read_text(encoding="utf-8") for name in ("households.py", "weeks.py", "info.py", "voices.py")
                    if (GAME_DIR / name).exists()).lower()
    for word in BANNED:
        assert not re.search(r"\b%s\b" % word, text), word


def test_no_clock_and_no_chance_in_the_game():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(random|time|datetime|secrets)\b", text, re.M), path.name
