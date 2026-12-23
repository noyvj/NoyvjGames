"""GC-3: the optional daily dispatch puzzle: a tap-to-order merit queue that can lose up to 10% of a round's revenue."""
import copy

from .test_compare_runs import _Click


def _quiet(state):
    state.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0)


def _grid(game_env, on=True):
    s = game_env.state
    s.plant_counts.update({"coal": 3, "solar": 3, "nuclear": 1, "battery": 1})
    s.funds = 1000
    if on:
        s.toggle_dispatch()
    return s


def _queue(state, *keys):
    for key in keys:
        assert state.dispatch_add(key)


def _revenue(state):
    state = copy.deepcopy(state)
    _quiet(state)
    return state.last_round_recap["base_revenue"]


def test_off_by_default_and_nothing_is_saved_or_changed(game_env):
    g = game_env.module
    s = game_env.state
    assert s.dispatch_on is False and not s.dispatch_add("coal") and not s.dispatch_skip()
    assert not [k for k in g.get_state() if k.startswith("dispatch")]
    g.render()
    assert game_env.elements["dispatch-summary"].innerText == "Daily dispatch puzzle"


def test_cheapest_first_earns_full_revenue_and_the_reverse_loses_ten_percent(game_env):
    s = _grid(game_env)
    full = _revenue(s)
    good = copy.deepcopy(s)
    _queue(good, "solar", "nuclear", "coal", "battery")
    assert good.dispatch_loss() == 0 and _revenue(good) == full
    bad = copy.deepcopy(s)
    _queue(bad, "battery", "coal", "nuclear", "solar")
    assert round(bad.dispatch_loss(), 3) == 0.10
    assert round(_revenue(bad), 6) == round(full * 0.9, 6)
    half = copy.deepcopy(s)
    _queue(half, "nuclear", "solar", "coal", "battery")  # one pair of six is wrong
    assert round(half.dispatch_loss(), 4) == round(0.10 / 6, 4)


def test_a_part_queue_or_a_skip_changes_nothing(game_env):
    s = _grid(game_env)
    full = _revenue(s)
    part = copy.deepcopy(s)
    _queue(part, "battery", "coal")
    assert part.dispatch_loss() is None and _revenue(part) == full
    skipped = copy.deepcopy(s)
    _queue(skipped, "battery")
    assert skipped.dispatch_skip() and skipped.dispatch_skipped() and _revenue(skipped) == full


def test_solved_rounds_are_counted_and_the_queue_is_for_one_round_only(game_env):
    s = _grid(game_env)
    _queue(s, "solar", "nuclear", "coal", "battery")
    _quiet(s)
    assert s.dispatch_solved == 1 and "full revenue" in s.dispatch_message
    assert s.dispatch_queue() == [] and s.dispatch_loss() is None
    assert s.dispatch_repeat() and s.dispatch_complete() and s.dispatch_loss() == 0
    _quiet(s)
    assert s.dispatch_solved == 2


def test_carbon_pricing_makes_coal_dearer_than_gas(game_env):
    s = _grid(game_env)
    s.plant_counts.update({"nuclear": 0, "solar": 0, "battery": 0, "gas": 2})
    _queue(s, "coal", "gas")
    assert s.dispatch_loss() == 0
    s.active_policy = {"type": "carbon_pricing", "rounds_left": 3}
    assert round(s.dispatch_loss(), 3) == 0.10
    assert s.dispatch_cost("coal") == 5


def test_undo_clear_and_retiring_a_queued_plant(game_env):
    s = _grid(game_env)
    _queue(s, "solar", "coal")
    assert not s.dispatch_add("coal") and not s.dispatch_add("gas")
    assert s.dispatch_undo() and s.dispatch_queue() == ["solar"]
    assert s.dispatch_undo() and not s.dispatch_skipped() and not s.dispatch_undo()
    _queue(s, "solar", "coal")
    s.plant_counts["coal"] = 0
    assert s.dispatch_queue() == ["solar"]
    s.dispatch_clear()
    assert s.dispatch_queue() == []


def test_the_day_stack_fills_demand_in_queue_order(game_env):
    g = game_env.module
    s = _grid(game_env)
    bands, demand = g.day_stack(s, ["solar", "coal"])
    assert len(demand) == 24 and max(demand) <= s.demand
    solar, coal = bands[0][1], bands[1][1]
    assert solar[0] == 0 and solar[12] > 0  # none at midnight
    assert all(solar[h] <= coal[h] <= demand[h] + 1e-9 for h in range(24))
    battery = g.day_stack(s, ["battery"])[0][0][1]
    assert battery[19] > 0 and battery[3] == 0


def test_saves_round_trip_and_bad_values_are_cleaned(game_env):
    g = game_env.module
    s = _grid(game_env)
    _queue(s, "solar", "coal")
    saved = copy.deepcopy(g.get_state())
    g.load_state(saved)
    assert game_env.state.dispatch_on and game_env.state.dispatch_queue() == ["solar", "coal"]
    saved["dispatch_order"] = ["solar", "solar", "bogus", 3, "coal"]
    saved["dispatch_on"] = "yes"
    g.load_state(saved)
    assert game_env.state.dispatch_order == ["solar", "coal"] and game_env.state.dispatch_on is False


def test_the_panel_taps_into_a_queue(game_env):
    g = game_env.module
    s = _grid(game_env, on=False)
    g.render()
    body = game_env.elements["dispatch-body"]
    body.dispatch("click", _Click("toggle"))
    assert s.dispatch_on and "Coal (cost 3)" in body.innerHTML and "<polyline" in body.innerHTML
    for key in ("solar", "nuclear", "coal", "battery"):
        body.dispatch("click", _Click(f"add-{key}"))
    assert "Cheapest first: full revenue" in body.innerHTML and body.innerHTML.count("<polygon") == 4
    body.dispatch("click", _Click("undo"))
    assert "Queue so far" in body.innerHTML
    body.dispatch("click", _Click("skip"))
    assert "Skipped this round" in body.innerHTML
    body.dispatch("click", _Click("unknown"))
    assert game_env.elements["dispatch-summary"].innerText == "Daily dispatch puzzle: 0 solved"
