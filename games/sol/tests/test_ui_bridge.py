"""sol_ui.py: the snapshot the extra page scripts read (Desktop tools, phone views)."""
import json


def test_income_sources_add_up_to_what_a_tick_produces(game_env):
    game = game_env.module
    mars = game.planet_state["Mars"]
    mars["generator_count"] = 7
    mars["ecology_health"] = 8.0  # inside the low-ecology penalty
    game.researched_nodes.update(n["id"] for n in game.RESEARCH_NODES if n["tier"] == 0)
    expected = sum(value for _label, value in game.income_sources("Mars"))
    before = mars["resource_count"]
    game._simulate_planet("Mars", 0.0)
    assert abs((mars["resource_count"] - before) * 10 - expected) < 1e-6
    assert any(label == "Ecology penalty" and value < 0 for label, value in game.income_sources("Mars"))


def test_snapshot_lists_worlds_in_unlock_order_and_changes_nothing(game_env):
    game = game_env.module
    before = game.get_state()
    data = json.loads(game.ui_data_json())
    assert [w["key"] for w in data["worlds"]][:3] == ["Earth", "Moon", "Mars"]
    assert data["worlds"][0]["unlocked"] and not data["worlds"][1]["unlocked"]
    assert data["goal"]["label"] and data["finished"] == 0
    assert game.get_state() == before


def test_travel_refuses_a_locked_world(game_env):
    game = game_env.module
    assert game.ui_travel("Mars") is False
    assert game.current_planet == "Earth"
    game.unlocked_bodies.add("Mars")
    assert game.ui_travel("Mars") is True
    assert game.current_planet == "Mars"


def test_a_pinned_step_is_added_once_and_can_be_removed(game_env):
    game = game_env.module
    assert game.ui_plan_step("Research: Better Drills") is True
    assert game.ui_plan_step("Research: Better Drills") is False
    assert [s["text"] for s in game.build_plan] == ["Research: Better Drills"]
    assert game.ui_plan_remove("Research: Better Drills") is True
    assert game.build_plan == []


def test_chains_for_an_action_match_its_world(game_env):
    game = game_env.module
    mars = json.loads(game.ui_chains_for("gen", "Mars"))
    ids = [game.CHAINS[i]["id"] for i in mars]
    assert "mars_landing" in ids and "spin_up" not in ids
