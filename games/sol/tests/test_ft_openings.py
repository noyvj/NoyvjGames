"""R4-SO-11 Mars start and R4-PS-9 express opening."""
import json


def _buy_all_of_level_one(game_env, m, purse):
    order = [n["id"] for n in m.RESEARCH_NODES if n["tier"] == 0]
    for node in order:
        m.planet_state[purse]["resource_count"] = 100_000
        assert m.research_node_action(node), node


def test_mars_start_has_a_kit_pays_research_in_ice_and_reaches_earth_with_level_one(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("openings", "start", "mars"))["ok"]
    assert m.current_planet == "Mars" and m.planet_state["Mars"]["generator_count"] == 1
    assert m._travel_to("Earth") is False and [p for p in m._overview_planets()] == ["Mars"]
    game_env.earth["resource_count"] = 0
    _buy_all_of_level_one(game_env, m, "Mars")
    assert {"Earth", "Moon", "Mars"} <= m.unlocked_bodies and m._travel_to("Earth") is True
    data = m.get_state()
    assert data["opening"] == "mars"
    m.load_state(data)
    assert m.home_world() == "Mars"


def test_quick_start_is_cheaper_at_level_one_only_and_coaches(game_env):
    m = game_env.module
    node = m.RESEARCH_NODE_BY_ID["survey"]
    normal = m.research_node_cost(node)
    assert json.loads(m.ft_action("openings", "start", "express"))["ok"]
    assert m.research_node_cost(node) == 5 and normal == 20
    assert m.research_node_cost(m.RESEARCH_NODE_BY_ID["far_survey"]) == 100
    assert "Auto-Miner" in m.coach_step()


def test_an_opening_is_refused_once_play_has_begun(game_env):
    m = game_env.module
    game_env.earth["resource_count"] = 1
    assert json.loads(m.ft_action("openings", "start", "mars"))["ok"] is False
    assert "opening" not in m.get_state()
