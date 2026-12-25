"""R4-SO-15 world themes."""
import json


def test_a_finished_world_unlocks_its_theme_for_good(game_env):
    m = game_env.module
    assert not any(t["open"] for t in json.loads(m.ft_data("themes"))["themes"])
    m.planet_state["Mars"]["terraform_progress"] = 100.0
    m.run_ticks()
    assert m.get_state()["themes_unlocked"] == ["Mars"]
    data = m.get_state()
    data["planet_state"]["Mars"]["terraform_progress"] = 0.0
    m.load_state(data)
    m.run_ticks()
    assert [t["key"] for t in json.loads(m.ft_data("themes"))["themes"] if t["open"]] == ["Mars"]
