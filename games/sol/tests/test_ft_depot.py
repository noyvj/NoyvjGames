"""R4-SO-2 orbital depot."""
import json


def _two_worlds(m):
    m.runstate.unlocked_bodies = {"Mars"}


def test_park_on_one_world_draw_on_another_at_seventy_percent(game_env):
    m = game_env.module
    game_env.earth["resource_count"] = 100
    assert json.loads(m.ft_action("depot", "park", "Earth:50"))["ok"] is False
    _two_worlds(m)
    assert json.loads(m.ft_action("depot", "park", "Earth:50"))["ok"] is True
    assert game_env.earth["resource_count"] == 50 and m.get_state()["depot_cargo"] == 35.0
    m.ft_action("depot", "draw", "Mars:all")
    assert m.planet_state["Mars"]["resource_count"] == 35.0 and "depot_cargo" not in m.get_state()


def test_the_cap_holds_and_doubles(game_env):
    m = game_env.module
    _two_worlds(m)
    game_env.earth["resource_count"] = 1000
    m.ft_action("depot", "park", "Earth:all")
    assert m.get_state()["depot_cargo"] == 200.0 and game_env.earth["resource_count"] == 1000 - 286
    m.ft_action("depot", "upgrade", "")
    assert m.depot_cap() == 400
