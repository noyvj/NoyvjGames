"""Golden tests of the flow rule and the voices' judging rules on small hand-made valleys."""

import model

FORK = {"order": ("spring", "f1", "end"), "next": {"spring": "f1", "f1": "end"}, "supply": 20, "dry": 10, "budget": 10,
        "channels": (("a", "f1", "town", 8, 3), ("b", "f1", "farm", 20, 4)), "parts": (("filter", "filter", 2), ("wellt", "well", "town", 3, 2, 4)),
        "needs": {"town": 8, "farm": 9}}

SIDE = {"order": ("spring", "f1", "j", "marsh", "end"), "next": {"spring": "f1", "f1": "marsh", "j": "marsh", "marsh": "end"},
        "supply": 20, "dry": 10, "budget": 20,
        "channels": (("m", "f1", "j", 20, 2), ("a", "j", "town", 20, 2), ("c", "marsh", "farm2", 20, 2)),
        "parts": (("res", "reservoir", "f1", 4, 6, 5), ("wellf", "well", "farm", 2, 3, 3)), "needs": {"town": 5, "farm": 5, "wild": 8, "down": 6}}


def flows(valley, buy, dials, year="normal"):
    return model.flow(valley, buy, dials, year)


def test_water_no_channel_takes_stays_in_the_river():
    arrived, taken = flows(FORK, [], {})
    assert arrived["end"] == 20 and taken == {"river:spring": 20, "river:f1": 20}


def test_a_share_is_rounded_down_and_the_rest_flows_on():
    arrived, taken = flows(FORK, ["a", "b"], {"a": 30, "b": 30})
    assert (taken["a"], taken["b"], arrived["end"]) == (6, 6, 8)
    assert flows(dict(FORK, supply=19), ["a"], {"a": 30})[1]["a"] == 5


def test_a_channel_never_carries_more_than_it_holds():
    arrived, taken = flows(FORK, ["a"], {"a": 100})
    assert taken["a"] == 8 and arrived["end"] == 12


def test_dials_of_channels_not_bought_move_nothing():
    assert flows(FORK, [], {"a": 100})[0]["end"] == 20


def test_a_side_pool_gives_back_what_it_does_not_use():
    arrived, taken = flows(SIDE, ["m", "a"], {"m": 50, "a": 30})
    assert taken["m"] == 10 and taken["a"] == 3 and taken["river:j"] == 7
    assert arrived["marsh"] == 10 + 7 and arrived["end"] == 17


def test_a_reservoir_holds_back_in_a_normal_year_and_adds_in_a_dry_one():
    assert flows(SIDE, ["res"], {}, "normal")[0]["marsh"] == 16
    assert flows(SIDE, ["res"], {}, "dry")[0]["marsh"] == 16
    assert flows(SIDE, [], {}, "dry")[0]["marsh"] == 10


def test_town_water_is_clean_only_through_the_filter_or_from_a_well():
    arrived = flows(FORK, ["a"], {"a": 40})[0]
    assert model.measure(FORK, "town", ["a"], arrived) == 0
    assert model.measure(FORK, "town", ["a", "filter"], arrived) == 8
    assert model.measure(FORK, "town", ["a", "wellt"], arrived) == 3


def test_wells_draw_the_marsh_down():
    arrived = flows(SIDE, ["wellf"], {})[0]
    assert model.measure(SIDE, "wild", ["wellf"], arrived) == 17
    assert model.measure(SIDE, "farm", ["wellf"], arrived) == 2


def test_levels_and_the_near_band():
    assert model.near(8) == 6 and model.near(4) == 3 and model.near(3) == 2
    assert [model.level(FORK, "town", n) for n in (8, 7, 6, 5)] == [2, 1, 1, 0]


def test_the_clerk_wants_a_tenth_left_over():
    assert [model.level(FORK, "clerk", n) for n in (9, 10, 11)] == [2, 1, 0]
    assert model.limit(10) == 15 and model.spare(11) == 2


def test_clean_drops_what_cannot_be_and_caps_each_fork():
    plan = model.clean(FORK, {"buy": ["a", "b", "b", "zz", 3], "dials": {"a": 70, "b": 75, "zz": 10}})
    assert plan == {"buy": ["a", "b"], "dials": {"a": 70, "b": 30}}
    assert model.clean(FORK, {"buy": ["a"], "dials": {"a": True}})["dials"] == {"a": 0}
    assert model.clean(FORK, "junk") == {"buy": [], "dials": {}}
    assert model.cost(FORK, model.clean(dict(FORK, budget=4), {"buy": ["a", "b", "filter"]})["buy"]) <= 6


def test_stamps_are_nested():
    empty = model.judge(FORK, {"buy": [], "dials": {}})
    assert empty["stamp"] == model.NOTHING and model.badge(empty["voices"]["town"]) == model.TROUBLED
    plan = {"buy": ["a", "b", "filter"], "dials": {"a": 40, "b": 50}}
    result = model.judge(FORK, plan)
    assert result["voices"]["town"] == {"have": 8, "dry_have": 4, "normal": 2, "dry": 0}
    assert result["stamp"] == model.SETTLED and model.badge(result["voices"]["town"]) == model.WARY
