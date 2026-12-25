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
