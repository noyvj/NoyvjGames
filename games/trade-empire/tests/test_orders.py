"""trade_orders.py: the orders the chart, the Desktop tools and the phone tools give (no page needed)."""
import json


def orders(game_env):
    import trade_orders

    return trade_orders


def snapshot(game_env, **extra):
    return json.loads(game_env.module.te_snapshot(json.dumps(extra)))


def test_sending_a_ship_loads_it_and_departs(game_env):
    result = orders(game_env).send_ship("1", "ferrum")
    ship = game_env.ship("1")
    assert ship.in_transit and ship.destination == "ferrum" and ship.cargo_good == "ore"
    assert result["name"] == "Ship 1" and result["needed"] is True and result["credits"] > 0


def test_a_ship_that_cannot_leave_is_not_sent(game_env):
    api = orders(game_env)
    assert api.send_ship("1", "aurum") is None  # already there
    assert api.send_ship("5", "ferrum") is None  # not bought
    assert api.send_ship("1", "kepler_a") is None  # not reachable yet
    game_env.ship("1").automated = True
    assert api.send_ship("1", "ferrum") is None


def test_the_estimate_matches_what_the_trip_then_pays(game_env):
    preview = orders(game_env).send_ship("1", "ferrum")
    before = game_env.total_profit
    game_env.tick(preview["ticks"])
    assert game_env.total_profit - before == preview["credits"]


def test_the_session_keeps_each_trip_and_route_total_and_loading_clears_them(game_env):
    api = orders(game_env)
    preview = api.send_ship("1", "ferrum")
    game_env.tick(preview["ticks"])
    assert api.trip_log["1"][-1]["to"] == "ferrum"
    assert api.route_totals[("aurum", "ferrum")] == {"trips": 1, "total": preview["credits"], "last": preview["credits"]}
    assert snapshot(game_env)["totals"][0]["from"] == "aurum"
    game_env.module.load_state(json.loads(json.dumps(game_env.module.get_state())))
    assert api.trip_log == {} and api.route_totals == {}


def test_the_snapshot_describes_colonies_ships_and_lines(game_env):
    snap = snapshot(game_env)
    assert [c["id"] for c in snap["colonies"]] == ["aurum", "verdant", "ferrum", "cryo", "helion"]
    assert [s["id"] for s in snap["ships"]] == ["1", "2", "3", "4"]
    assert {"from": "aurum", "to": "ferrum"}.items() <= snap["lanes"][0].items()
    assert snap["slotsMax"] == 2 and snap["nextNeed"]["pct"] == 50
