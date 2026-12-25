"""R4-PC-12: three neighbouring farmers, a practice board each and a plain checklist. Nothing is penalised."""

import json

# square index = row * 6 + column, row 0 is the north edge
PLANS = {
    "maren": {i: "tree" for i in range(6)},
    "tobiah": {i: "hedge" for i in (4, 10, 22, 28)},
    "ines": {i: "hedge" for i in (20, 14, 8)},
}


def _plant(m, farm_id, plan):
    for index, plant in plan.items():
        for _ in range(("tree", "hedge").index(plant) + 1):
            assert m.farm_tap(farm_id, index)


def test_there_are_three_farmers_each_with_a_reason_and_a_checklist(game_env):
    data = json.loads(game_env.module.farmers_json())
    assert [f["id"] for f in data["farmers"]] == ["maren", "tobiah", "ines"]
    for farm in data["farmers"]:
        assert farm["request"] and farm["reason"].endswith(".") and len(farm["checks"]) >= 3
        assert len(farm["squares"]) == 30 and not farm["met"]


def test_every_farmers_request_can_be_met_and_counts(game_env):
    m = game_env.module
    for farm_id, plan in PLANS.items():
        _plant(m, farm_id, plan)
        assert all(met for _line, met in m.farm_checks(farm_id)), (farm_id, m.farm_checks(farm_id))
    assert json.loads(m.farmers_json())["suited"] == 3


def test_a_tap_cycles_and_fixed_squares_stay_as_they_are(game_env):
    m = game_env.module
    for expected in ("tree", "hedge", None):
        m.farm_tap("maren", 0)
        assert m.farm_plan("maren").get(0) == expected
    assert not m.farm_tap("maren", 15) and not m.farm_tap("ines", 0) and not m.farm_tap("nobody", 0)
    assert not m.farm_tap("maren", 99)


def test_the_boards_never_touch_the_forest_or_the_save(game_env):
    m = game_env.module
    before = json.dumps(m.get_state())
    _plant(m, "maren", PLANS["maren"])
    assert json.dumps(m.get_state()) == before
    assert m.farm_clear("maren") and m.farm_plan("maren") == {}
    assert json.loads(m.farmers_json())["suited"] == 1  # once planned stays counted
