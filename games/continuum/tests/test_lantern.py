"""R4-PO-1: the lantern keeper's walk (the first-person drawing is checked in a browser)."""
import json

import lantern


def _do(env, action, arg=""):
    return json.loads(env.module.lantern_do(action, arg))


def test_the_streets_are_joined_and_callers_stand_in_them():
    open_cells = [(x, y) for y in range(lantern.SIZE) for x in range(lantern.SIZE) if not lantern.is_wall(x, y)]
    for cell in open_cells:
        assert cell == lantern.STORE or lantern.path(lantern.STORE, cell)
    for season in range(1, 60):
        people = lantern.residents(season, "tribal")
        assert people == lantern.residents(season, "tribal")
        assert len({(p["x"], p["y"]) for p in people}) == lantern.PER_SEASON
        assert all(not lantern.is_wall(p["x"], p["y"]) and p["need"] in lantern.SUPPLIES for p in people)


def test_a_delivery_takes_supplies_lifts_a_stat_and_happens_once(game_env):
    m = game_env.module
    m.state.resources.update(food=40.0, materials=40.0, tools=1.0, knowledge=0.0)
    state = _do(game_env, "open")
    assert not state["blocked"] and len(state["people"]) == 3
    person = state["people"][0]
    assert _do(game_env, "take", person["need"])["carry"] == person["need"]
    assert _do(game_env, "walk", "0")["player"]["x"] == person["x"]
    assert "not saved" not in json.dumps(m.get_state())
    before = dict(m.state.resources), m.state.land_health
    state = _do(game_env, "give")
    assert state["people"][0]["done"] and state["carry"] is None and state["visits"] == 1
    assert "thanks you" in state["message"]
    assert (dict(m.state.resources), m.state.land_health) != before
    assert "waiting" in _do(game_env, "give")["message"]
    assert m.get_state()["ui"]["lantern"]["done"] == [0]
    m.load_state(m.get_state())
    assert _do(game_env, "open")["people"][0]["done"]


def test_moving_is_step_by_step_and_walls_stop_you(game_env):
    _do(game_env, "open")
    _do(game_env, "walk", "store")
    state = _do(game_env, "left")
    start = state["player"]
    for _ in range(4):
        if "wall" in state["where"]:
            break
        state = _do(game_env, "right")
    moved = _do(game_env, "forward")
    assert "wall" in moved["message"] or moved["player"] != start
    assert _do(game_env, "take", "bread")["carry"] in ("bread", None)


def test_the_clock_pauses_while_out_and_comes_back(game_env):
    m = game_env.module
    m.set_speed(2)
    _do(game_env, "open")
    assert m.sim_speed == 0
    _do(game_env, "close")
    assert m.sim_speed == 2


def test_new_season_new_callers_and_a_bad_record_is_ignored(game_env):
    ui = {"lantern": {"season": 1, "done": [0, 1, 9, "2", True], "visits": -4}}
    assert lantern.record(ui, 1) == {"season": 1, "done": [0, 1], "visits": 0}
    assert lantern.record(ui, 2)["done"] == []
    assert lantern.record({"lantern": 5}, 1)["done"] == []


def test_deliveries_rest_in_a_sprint(game_env):
    m = game_env.module
    m.sprint_start("tribal")
    state = _do(game_env, "take", "bread")
    assert state["blocked"] and state["carry"] is None
