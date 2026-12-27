"""QA-2: a hand-edited or damaged save must never leave the game unable to tick or redraw, and loading a save must not keep
trend lines from the game that was running before it."""
import copy
import json

import pytest

BAD_VALUES = [None, "x", -5, 10**400, float("nan"), float("inf"), True, [], [[1]], {}, {"a": []}, 1.5]


def _fresh(game_env):
    return json.loads(json.dumps(game_env.module.get_state()))


def _still_plays(game_env):
    game = game_env.module
    game_env.tick(3)
    game.te_snapshot("{}")
    state = game.get_state()
    json.dumps(state, allow_nan=False)
    return state


@pytest.mark.parametrize("value", BAD_VALUES, ids=lambda v: repr(v)[:12])
def test_any_top_level_field_can_be_junk(game_env, value):
    base = _fresh(game_env)
    for key in list(base) + ["guild", "weather", "charter", "ledger", "records", "exchange", "cartel", "meridian", "hub",
                             "captains", "blueprints", "expedition", "blackout", "album", "ghost", "legacy", "run_seed"]:
        data = copy.deepcopy(base)
        data[key] = value
        assert game_env.module.load_state(data) is True, key
        _still_plays(game_env)


@pytest.mark.parametrize("value", BAD_VALUES, ids=lambda v: repr(v)[:12])
def test_any_ship_colony_or_table_field_can_be_junk(game_env, value):
    base = _fresh(game_env)
    for field in base["ships"]["1"]:
        data = copy.deepcopy(base)
        data["ships"]["1"][field] = value
        assert game_env.module.load_state(data) is True, field
        game_env.load("1")
        game_env.depart("verdant", "1")
        _still_plays(game_env)
    for field in base["colony_states"]["aurum"]:
        data = copy.deepcopy(base)
        data["colony_states"]["aurum"][field] = value
        game_env.module.load_state(data)
        _still_plays(game_env)
    for table in ("market_multiplier", "market_crash_ever", "good_profit_total", "good_trip_count",
                  "good_profit_recent", "price_history", "need_history"):
        data = copy.deepcopy(base)
        data[table] = {"ore": value, "aurum": value, "nonsense": value}
        game_env.module.load_state(data)
        _still_plays(game_env)


def test_nested_junk_inside_the_guild_and_weather_is_refused_not_crashing(game_env):
    base = _fresh(game_env)
    base["guild"] = {"state": "active", "good": "ore", "destination": ["ferrum"], "units": 10, "delivered": 0,
                     "ticks_left": 5, "reward": 1}
    base["weather"] = {"enabled": True, "n": 1, "event": {"good": "ore", "kind": [1], "style": 0, "wait": 0,
                                                          "left": 1, "dur": 5}}
    assert game_env.module.load_state(base) is True
    assert game_env.module.guild_state == "none"
    assert game_env.module.weather_event is None


def test_a_non_save_changes_nothing(game_env):
    before = _fresh(game_env)
    for junk in (None, [], "save", 7):
        assert game_env.module.load_state(junk) is False
    assert _fresh(game_env) == before


def test_cargo_is_only_kept_when_both_halves_make_sense(game_env):
    base = _fresh(game_env)
    for good, qty in (("unobtainium", 5), ("ore", -3), (None, 9), ("ore", "9")):
        base["ships"]["1"].update(cargo_good=good, cargo_qty=qty)
        game_env.module.load_state(copy.deepcopy(base))
        ship = game_env.ship("1")
        assert (ship.cargo_good, ship.cargo_qty) == (None, 0), (good, qty)
    base["ships"]["1"].update(cargo_good="ore", cargo_qty=7)
    game_env.module.load_state(base)
    assert (game_env.ship("1").cargo_good, game_env.ship("1").cargo_qty) == ("ore", 7)


def test_an_over_long_or_blank_ship_name_is_cut_or_restored(game_env):
    base = _fresh(game_env)
    base["ships"]["1"]["name"] = "n" * 500
    base["ships"]["2"]["name"] = "   "
    game_env.module.load_state(base)
    assert game_env.ship("1").name == "n" * 24
    assert game_env.ship("2").name == "Ship 2"


def test_a_good_save_loads_back_unchanged(game_env):
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(40)
    before = _fresh(game_env)
    game_env.module.load_state(copy.deepcopy(before))
    assert _fresh(game_env) == before


def test_an_earlier_save_does_not_keep_the_later_games_trend_lines(game_env):
    early = _fresh(game_env)
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(10)
    assert game_env.module.good_profit_recent and game_env.module.need_history
    game_env.module.load_state(early)
    assert game_env.module.good_profit_recent == {}
    assert game_env.module.need_history == {}
    assert all(values == [] for values in game_env.module.price_history.values())


def test_a_charter_renewal_starts_without_the_old_trend_lines(game_env):
    game = game_env.module
    game_env.load("1")
    game_env.depart("ferrum", "1")
    game_env.tick(10)
    game.endgame_reached = True
    assert game.found_new_corporation() is True
    assert game.good_profit_recent == {} and game.need_history == {}


def test_junk_in_this_browsers_route_and_priority_choices_is_ignored(game_env):
    game = game_env.module
    for junk in ('{"assigned": ["x"], "priority": 7}', '{"priority": {"1": {"a": 1}}}', '{"assigned": {"1": [{}, {}]}}'):
        assert json.loads(game.te_snapshot(junk))["ships"]
    assert json.loads(game.te_do("next", '{"ship": "1", "assigned": [{}, 2]}'))["to"]
    assert json.loads(game.te_do("send_all", '{"assigned": [1], "priority": "high"}'))["sent"] == []
