"""The rules: what each diet and kitchen refuses (table tests), donated stock and dates, money by day, the van and the three results."""

import pytest

import foods
import households
import model


def house(**over):
    base = {"diets": (), "cooker": True, "fridge": True}
    base.update(over)
    return base


@pytest.mark.parametrize("diet,refused,allowed", [
    ("nut", ("pbutter",), ("beans", "rice")),
    ("vegetarian", ("tuna", "ham", "chicken", "halalchicken"), ("cheese", "eggs", "lentils")),
    ("halal", ("ham", "chicken"), ("halalchicken", "tuna", "beans")),
    ("dairy", ("milk", "yoghurt", "cheese", "biscuits"), ("soymilk", "hummus")),
    ("gluten", ("pasta", "bread", "cereal", "oats", "biscuits"), ("rice", "gfpasta", "ricecakes", "potatoes")),
])
def test_each_diet_refuses_the_right_foods(diet, refused, allowed):
    for food in refused:
        why = foods.blocked(house(diets=(diet,)), foods.BY_ID[food])
        assert why.startswith(foods.BY_ID[food]["name"]), (diet, food)
        assert foods.is_diet_block(house(diets=(diet,)), foods.BY_ID[food])
    for food in allowed:
        assert foods.blocked(house(diets=(diet,)), foods.BY_ID[food]) == "", (diet, food)


def test_a_home_without_a_fridge_or_cooker_gets_only_what_it_can_use():
    assert "fridge" in foods.blocked(house(fridge=False), foods.BY_ID["cheese"])
    assert "cooker" in foods.blocked(house(cooker=False), foods.BY_ID["rice"])
    assert foods.blocked(house(fridge=False, cooker=False), foods.BY_ID["beans"]) == ""
    assert not foods.is_diet_block(house(fridge=False), foods.BY_ID["cheese"])


def test_every_marked_food_says_its_mark_in_a_shape_and_a_word():
    for food in foods.FOODS:
        chips = foods.chips(food)
        assert all(c["shape"] and c["word"] for c in chips)
        assert {c["key"] for c in chips} >= set(food["marks"])
    assert len({f["id"] for f in foods.FOODS}) == len(foods.FOODS)


def test_every_household_could_in_principle_be_fed():
    for h in households.HOUSEHOLDS:
        allowed = [f for f in foods.FOODS if not foods.blocked(h, f)]
        for group in foods.CORE:
            assert any(f["group"] == group for f in allowed), (h["id"], group)


def week(**over):
    base = {"lots": [("beans", 2, 3, 4), ("beans", 1, 1, 7)], "income": [3, 0, 0, 0, 0, 0, 0], "van": 1, "par": 1,
            "families": [{"id": "okafor", "need": {"staple": 1, "protein": 1, "veg": 1}, "wants": ["lunch"], "days": {2: "van", 3: "van"}},
                         {"id": "haddad", "need": {"staple": 1, "protein": 1, "veg": 1}, "wants": [], "days": {3: "van", 5: "collect"}}]}
    base.update(over)
    return base


def test_donations_are_used_only_while_in_date_and_the_soonest_to_go_first():
    w = week()
    used = model.allocate(w, {"okafor": {"day": 3, "items": ["beans", "beans", "beans", "beans"]}})
    assert [lot for _f, lot in used["boxes"]["okafor"]] == [0, 0, 1, None]
    assert used["spend"][2] == 1 and used["left"] == [0, 0]
    early = model.allocate(w, {"okafor": {"day": 2, "items": ["beans", "beans"]}})
    assert [lot for _f, lot in early["boxes"]["okafor"]] == [1, None], "the day-3 lot has not arrived on day 2"


def test_money_carries_over_but_never_runs_ahead():
    w = week(lots=[], income=[1, 0, 2, 0, 0, 0, 0])
    assert model.problem(w, {"okafor": {"day": 3, "items": ["beans", "carrots", "rice"]}}) == ""
    assert "money by Tuesday" in model.problem(w, {"okafor": {"day": 2, "items": ["beans", "carrots"]}})


def test_the_van_takes_only_so_many_and_collection_needs_no_van():
    w = week(income=[20, 0, 0, 0, 0, 0, 0])
    both = {"okafor": {"day": 3, "items": []}, "haddad": {"day": 3, "items": []}}
    assert "van is full" in model.problem(w, both)
    both["haddad"]["day"] = 5
    assert model.problem(w, both) == ""
    assert "cannot be reached" in model.problem(w, {"haddad": {"day": 2, "items": []}})


def test_short_mostly_met_and_the_stamps():
    w = week(income=[20, 0, 0, 0, 0, 0, 0], par=4)
    family = w["families"][0]
    assert model.status(family, None) == model.SHORT
    assert model.status(family, {"items": ["beans", "rice"]}) == model.SHORT
    assert model.status(family, {"items": ["beans", "rice", "carrots"]}) == model.MOSTLY
    assert model.status(family, {"items": ["beans", "rice", "apples"]}) == model.MET
    plan = {"okafor": {"day": 3, "items": ["beans", "rice", "carrots"]}, "haddad": {"day": 3, "items": []}}
    assert model.judge(w, plan)["stamp"] == model.NONE
    plan = {"okafor": {"day": 3, "items": ["beans", "rice", "carrots"]}, "haddad": {"day": 5, "items": ["beans", "rice", "carrots"]}}
    assert model.judge(w, plan)["stamp"] == model.COVERED
    plan["okafor"]["items"][2] = "apples"
    assert model.judge(w, plan)["stamp"] in (model.FULL, model.PAR)


def test_clean_drops_what_the_rules_refuse_one_piece_at_a_time():
    w = week(income=[5, 0, 0, 0, 0, 0, 0])
    saved = {"okafor": {"day": 3, "items": ["rice", "nothing", 7, "chicken", "chicken", "rice"]}, "haddad": {"day": 9, "items": []}, "zz": {}}
    assert model.clean(w, saved) == {"okafor": {"day": 3, "items": ["rice", "chicken"]}}
    for junk in (None, 4, "x", [], {"okafor": 3}, {"okafor": {"day": True, "items": []}}, {"okafor": {"day": 3, "items": "rice"}}):
        assert model.clean(w, junk) in ({}, {"okafor": {"day": 3, "items": []}})
