"""R4-PS-1 relief requests."""
import json


def test_a_request_waits_then_thanks_you_with_a_lasting_perk(game_env):
    m = game_env.module
    m.runstate.unlocked_bodies = {"Mars"}
    assert [r["id"] for r in json.loads(m.ft_data("relief"))["waiting"]] == ["tharsis", "shackleton"]
    assert json.loads(m.ft_action("relief", "send", "tharsis"))["ok"] is False
    game_env.earth["resource_count"] = 120
    assert json.loads(m.ft_action("relief", "send", "tharsis"))["ok"]
    assert m.factor("restore", "Earth") == 1.03 and game_env.earth["resource_count"] == 0
    assert any("square spaceship" in line for line in m.story_log_lines())
    data = m.get_state()
    m.load_state(data)
    assert m.get_state()["relief_done"] == ["tharsis"]
