"""R4-PS-6 sitting goals, PS-8 suggestions, PS-13 goals list and PS-20 rescue plan."""
import json


def test_sitting_goals_count_from_when_you_pick(game_env):
    m = game_env.module
    m.lifetime_generators_built = 50
    m.ft_action("sitting", "start", "quick")
    goals = json.loads(m.ft_data("sitting"))["goals"]
    assert [g["have"] for g in goals] == [0, 0, 0]
    m.lifetime_generators_built = 55
    m.lifetime_recyclers_built = 2
    m.lifetime_resources_mined_by_click = 300.0
    assert json.loads(m.ft_data("sitting"))["won"] is True


def test_goals_overlay_lists_what_is_next_and_suggestion_names_a_step(game_env):
    m = game_env.module
    data = json.loads(m.ft_data("goals"))
    assert data["next"][0]["text"] == "Build your first Auto-Miner on Earth"
    assert json.loads(m.ft_data("suggest"))["text"].startswith("Earth: Mine")


def test_the_rescue_plan_has_three_steps_and_leaves_when_recovered(game_env):
    m = game_env.module
    assert json.loads(m.ft_data("greenshoot"))["plan"] is None
    game_env.earth.update(generator_count=4, ecology_health=0.0, resource_count=0)
    plan = json.loads(m.ft_data("greenshoot"))["plan"]
    assert plan["name"] == "Plan Greenshoot" and len(plan["steps"]) == 3 and "Build 3 Recyclers" in plan["steps"][1]["text"]
    game_env.earth.update(recycler_count=3, ecology_health=5.0)
    assert json.loads(m.ft_data("greenshoot"))["plan"] is not None
    game_env.earth["ecology_health"] = 12.0
    assert json.loads(m.ft_data("greenshoot"))["plan"] is None
