"""QA-2 regression tests: damaged or hand-edited saves and codes must never stop the game, and two small layout
faults (the Governor's remark pushing the Travel buttons about; long numbers wider than a phone)."""
import json
import math

import pytest
from pagefiles import game_css

JUNK = [None, "x", "5", -1, 3.5, 1e308, 10 ** 30, float("nan"), float("inf"), [], ["x"], {}, {"a": 1}, True]

TOP_LEVEL = (
    "planet_state", "current_planet", "unlocked_bodies", "visited_bodies", "governor_priority", "governor_budget_pct",
    "governor_tick_count", "governor_purchase_count", "prestige_level", "total_ticks", "total_manual_clicks",
    "lifetime_resources_mined_by_click", "lifetime_resources_generated_by_automation", "lifetime_generators_built",
    "lifetime_recyclers_built", "lifetime_trade_routes_built", "lifetime_sky_cities_built", "research_progress",
    "manual_labor_hit",
)
WORLD_KEYS = (
    "resource_count", "generator_count", "recycler_count", "ecology_health", "terraform_progress",
    "governed_resource_generated", "trade_routes", "trade_destination", "governor_personality", "specialization",
    "player_actions",
)


def _play_on(game_env):
    """Ticks, opens every panel and reads every view, as a page would after a load; the save must stay plain JSON."""
    m = game_env.module
    for name in m.LIVE_NAMES:
        if name.endswith("_open"):
            setattr(m, name, True)
    m._full_render()
    for _ in range(11):
        m.tick()
    for view in m.views:
        m.ft_data(view)
    m.goals_json()
    m.build_share_card_text()
    m._mine("Earth")
    json.dumps(m.get_state(), allow_nan=False)


@pytest.mark.parametrize("key", TOP_LEVEL)
def test_a_wrong_value_in_a_save_never_stops_the_game(game_env, key):
    good = game_env.module.get_state()
    for junk in JUNK:
        data = json.loads(json.dumps(good))
        data[key] = junk
        assert game_env.module.load_state(data) is True
        game_env.module.tick()
    _play_on(game_env)


def test_wrong_values_inside_a_world_are_ignored_or_pulled_into_range(game_env):
    m = game_env.module
    good = m.get_state()
    for key in WORLD_KEYS:
        for junk in JUNK:
            data = json.loads(json.dumps(good))
            data["planet_state"]["Earth"][key] = junk
            m.load_state(data)
            m.tick()
    _play_on(game_env)
    state = m.planet_state["Earth"]
    assert math.isfinite(state["resource_count"]) and 0 <= state["ecology_health"] <= 100
    assert isinstance(state["generator_count"], int) and isinstance(state["trade_routes"], dict)


def test_a_save_with_an_unknown_world_does_not_add_one(game_env):
    m = game_env.module
    data = m.get_state()
    data["planet_state"]["Vulcan"] = 1
    m.load_state(data)
    assert "Vulcan" not in m.planet_state
    _play_on(game_env)


def test_lists_inside_a_save_may_hold_anything(game_env):
    m = game_env.module
    nested = [[1], {"a": 1}, "x", 1, None]
    data = m.get_state()
    data.update(ecology_low_seen=nested, ecology_zero_seen=nested, unlocked_bodies=nested, visited_bodies=nested)
    data["doctrine_rules"] = [{"planet": [], "cond": {}, "level": [], "action": {}}, {"planet": {}}]
    data["planet_state"]["Earth"]["added_by_hand"] = float("nan")
    assert m.load_state(data)
    assert m.doctrine_rules == [] and "added_by_hand" not in m.planet_state["Earth"]
    _play_on(game_env)


def test_something_that_is_not_a_save_leaves_the_game_alone(game_env):
    m = game_env.module
    m.planet_state["Earth"]["resource_count"] = 77.0
    for junk in (None, [], "x", 5):
        assert m.load_state(junk) is False
        assert m.load_save_state_json(json.dumps(junk)) is False
    assert m.planet_state["Earth"]["resource_count"] == 77.0


def test_thousands_of_buildings_can_still_be_priced(game_env):
    """Sandbox building is free, so the count can pass the point where 1.15 ** count stops fitting in a float."""
    m = game_env.module
    for key in ("generator_count", "recycler_count"):
        m.planet_state["Earth"][key] = 9000
    m.planet_state["Earth"]["trade_routes"] = {"Mars": 9000}
    m.planet_state["JupiterMoons"]["sky_city_count"] = 9000
    assert m.generator_cost("Earth") > 0 and m.recycler_cost("Earth") > 0
    assert m.trade_route_cost("Earth", "Mars") > 0
    assert m.sky_city_local_cost("JupiterMoons") > 0 and m.sky_city_mars_cost("JupiterMoons") > 0
    _play_on(game_env)


def test_a_huge_count_in_a_save_does_not_freeze_the_panels(game_env):
    m = game_env.module
    data = m.get_state()
    data["planet_state"]["Earth"].update(generator_count=10 ** 30, recycler_count=1e308, ecology_health=0)
    m.load_state(data)
    assert m.planet_state["Earth"]["generator_count"] == 10 ** 5
    _play_on(game_env)


def test_a_stats_code_cannot_leave_a_fraction_in_a_counter(game_env):
    m = game_env.module
    payload = {name: 0 for name in m._STATS_CODE_FIELDS}
    payload.update(total_ticks=1000.5, lifetime_generators_built=1e300, prestige_level=0)
    code = m.export_progress.encode_progress_code(payload, prefix=m.STATS_CODE_PREFIX)
    assert m.import_stats_code(code)[0]
    assert m.total_ticks == 1000 and isinstance(m.total_ticks, int)
    assert m.lifetime_generators_built == 10 ** 15
    _play_on(game_env)


def test_long_numbers_are_marked_so_a_phone_can_shrink_them(game_env):
    m = game_env.module
    element = game_env.elements["resource-count"]
    m.planet_state["Earth"]["resource_count"] = 123456789.0
    m.update_resource_display("Earth")
    assert element.classList.contains("resource-count--long")
    m.planet_state["Earth"]["resource_count"] = 5.0
    m.update_resource_display("Earth")
    assert not element.classList.contains("resource-count--long")
    assert ".resource-count--long" in game_css()


def test_the_governor_remark_keeps_room_for_two_lines():
    from pathlib import Path

    css = (Path(__file__).resolve().parent.parent / "ft.css").read_text(encoding="utf-8")
    assert "#ft-quip:not(:empty) { min-height:" in css


@pytest.mark.parametrize("home", ["mars", "venus"])
def test_a_start_away_from_earth_hides_earth_and_names_its_own_resource(game_env, home):
    m = game_env.module
    assert json.loads(m.ft_action("openings", "start", home))["ok"]
    world = m.HOME_STARTS[home]
    m._full_render()
    summary = game_env.elements[f"{home}-earth-summary"]
    assert summary.hidden
    assert game_env.elements["research-status"].innerText.startswith(f"Each node costs {m.PLANETS[world]['resource_name']};")
    m.unlocked_bodies.add("Earth")
    m.update_all_cross_summaries()
    assert not summary.hidden


def test_a_prestige_question_left_open_over_another_game_does_nothing(game_env, monkeypatch):
    m = game_env.module
    asked = []
    m._confirm_dialog_ask = lambda *args, **kwargs: asked.append(kwargs["on_confirm"])
    for planet in m.PLANETS:
        m.planet_state[planet]["terraform_progress"] = m.TERRAFORM_MAX
    m.on_prestige()
    m.planet_state["Mars"]["terraform_progress"] = 0.0  # a save was loaded while the question was up
    asked[0]()
    assert m.prestige_level == 0 and m.planet_state["Earth"]["terraform_progress"] == m.TERRAFORM_MAX
