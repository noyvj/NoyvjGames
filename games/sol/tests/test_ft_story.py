"""R4-PS-1 relief requests."""
import json


def test_a_request_waits_then_thanks_you_with_a_lasting_perk(game_env):
    m = game_env.module
    m.runstate.unlocked_bodies = {"Mars"}
    assert [r["id"] for r in json.loads(m.ft_data("relief"))["waiting"]] == ["tharsis"]
    assert json.loads(m.ft_action("relief", "send", "tharsis"))["ok"] is False
    game_env.earth["resource_count"] = 120
    assert json.loads(m.ft_action("relief", "send", "tharsis"))["ok"]
    assert m.factor("restore", "Earth") == 1.03 and game_env.earth["resource_count"] == 0
    assert any("square spaceship" in line for line in m.story_log_lines())
    data = m.get_state()
    m.load_state(data)
    assert m.get_state()["relief_done"] == ["tharsis"]


def test_robot_logs_fill_in_as_you_play_and_remember_the_mistake(game_env):
    m = game_env.module
    data = json.loads(m.ft_data("robots"))
    assert data["found"] == 1 and "backwards" in data["robots"][0]["log"][0]
    game_env.earth.update(generator_count=1, recycler_count=1)
    data = json.loads(m.ft_data("robots"))
    assert data["found"] == 3 and "Recycler is the right way round" in data["robots"][0]["log"][1]
    saved = m.get_state()
    m.load_state(saved)
    assert m.get_state()["robot_log"] == ["Earth:arrive", "Earth:gen", "Earth:rec"]
