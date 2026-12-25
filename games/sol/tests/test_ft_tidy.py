"""R4-PS-29 tidy base."""
import json


def test_like_beside_like_adds_at_most_five_percent_within_what_you_own(game_env):
    m = game_env.module
    game_env.earth.update(generator_count=4, recycler_count=0)
    for cell in (0, 1, 2, 3, 4):
        m.ft_action("tidy", "tap", f"Earth:{cell}")
    assert m.grid_of("Earth").count("m") == 4 and m.factor("yield", "Earth") == 1.05
    saved = m.get_state()
    m.load_state(saved)
    assert m.get_state()["bases"] == saved["bases"]
    game_env.earth["generator_count"] = 0
    assert m.bonus("Earth") == 0 and "m" not in m.grid_of("Earth")
    assert json.loads(m.ft_data("tidy"))["worlds"][0]["pieces"] == 0
