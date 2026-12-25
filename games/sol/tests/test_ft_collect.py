"""The collections: wonders (R4-PS-2)."""
import json


def test_forty_sights_open_by_deeds_and_stay(game_env):
    m = game_env.module
    data = json.loads(m.ft_data("wonders"))
    assert data["total"] == 40 and data["found"] == 1  # Earth is visited from the start
    game_env.earth.update(generator_count=5, recycler_count=3, terraform_progress=100.0)
    assert json.loads(m.ft_data("wonders"))["found"] == 5
    game_env.earth.update(generator_count=0, recycler_count=0, terraform_progress=0.0)
    assert json.loads(m.ft_data("wonders"))["found"] == 5 and len(m.get_state()["wonders"]) == 5


def test_style_goals_stick_and_a_full_list_earns_the_badge(game_env):
    m = game_env.module
    m.total_manual_clicks = 1200
    m.lifetime_resources_mined_by_click = 900.0
    m.best_click_streak = 25
    m.manual_labor_hit = True
    for planet in ("Earth", "Mars", "Moon"):
        m.planet_state[planet]["player_actions"] = 12
    styles = {s["id"]: s for s in json.loads(m.ft_data("styles"))["styles"]}
    assert styles["miner"]["earned"] and not styles["trader"]["earned"]
    m.total_manual_clicks = 0
    assert {s["id"]: s for s in json.loads(m.ft_data("styles"))["styles"]}["miner"]["earned"]


def test_a_plaque_is_earned_at_each_named_size_and_kept(game_env):
    m = game_env.module
    assert json.loads(m.ft_data("shelf"))["earned"] == []
    m.lifetime_resources_generated_by_automation = 2.5e6
    assert [p["name"] for p in json.loads(m.ft_data("shelf"))["earned"]] == ["Thousand", "Million"]
    m.lifetime_resources_generated_by_automation = 0
    assert json.loads(m.ft_data("shelf"))["next"]["name"] == "Billion"


def test_riddle_achievements_are_earned_by_the_place_and_stay(game_env):
    m = game_env.module
    assert not [a for a in m.achievement_ids_earned() if a.startswith("riddle_")]
    m.planet_state["Mars"]["terraform_progress"] = 60.0
    assert "riddle_great_mountain" in m.achievement_ids_earned()
    m.planet_state["Mars"]["terraform_progress"] = 0.0
    assert "riddle_great_mountain" in m.achievement_ids_earned()
    assert all("?" != e["description"] and len(e["description"]) > 20 for e in m.ACHIEVEMENTS)


def test_album_stickers_for_buildings_routes_and_ships_stay(game_env):
    m = game_env.module
    total = json.loads(m.ft_data("album"))["total"]
    assert total == 8 * 11 + len(m.GAS_GIANT_BODIES)
    m.runstate.unlocked_bodies = {"Mars"}
    game_env.earth.update(generator_count=1, resource_count=100)
    game_env.earth["trade_routes"]["Mars"] = 1
    m.ft_action("depot", "park", "Earth:10")
    game_env.earth["resource_count"] = 120
    m.ft_action("relief", "send", "tharsis")
    data = json.loads(m.ft_data("album"))
    assert data["found"] == 4  # miner, route, depot ship, relief ship
    game_env.earth.update(generator_count=0, trade_routes={})
    assert json.loads(m.ft_data("album"))["found"] == 4


def test_recipe_steps_are_made_in_order_and_ticked(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("recipes", "make", "fuel"))["ok"] is False
    m.runstate.unlocked_bodies = {"Mars"}
    m.planet_state["Mars"]["resource_count"] = 150
    assert json.loads(m.ft_action("recipes", "make", "fuel"))["message"] == "Made: Water."
    assert json.loads(m.ft_action("recipes", "make", "fuel"))["ok"]
    assert json.loads(m.ft_data("recipes"))["made"] == 1 and m.planet_state["Mars"]["resource_count"] == 0


def test_nothing_is_recorded_or_spent_while_the_worlds_are_a_copy(game_env):
    m = game_env.module
    m.runstate._scarcity = {"date": "2026-10-03"}
    game_env.earth.update(generator_count=12, recycler_count=8, terraform_progress=100.0, resource_count=1000)
    m.run_ticks()
    for feature in ("wonders", "album", "shelf", "styles", "mastery", "robots", "tales"):
        m.ft_data(feature)
    assert json.loads(m.ft_action("mastery", "take", "drill1"))["ok"] is False
    m.runstate._scarcity = None
    game_env.earth.update(generator_count=0, recycler_count=0, terraform_progress=0.0, resource_count=0)
    data = m.get_state()
    assert not {"tales", "stickers", "robot_log", "riddles_solved", "mastery_nodes"} & set(data)
