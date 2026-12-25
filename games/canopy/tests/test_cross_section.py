"""R4-PC-30: the view under a plot follows the plot's real state."""
import json


def test_it_reads_the_plot_and_counts_looks(game_env):
    m = game_env.module
    m.plots[2].ticks_intact = m.SEASON_CYCLE_TICKS * 12
    data = json.loads(m.cross_section_json(2))
    assert data["depth"] == 4 and data["looked"] == 1 and [l["code"] for l in data["layers"]] == list("OAEBCR")
    game_env.select(0)
    game_env.clear()
    data = json.loads(m.cross_section_json(0))
    assert data["depth"] == 0 and "Nothing stands here" in data["notes"][0] and data["looked"] == 2
    assert m.cross_section_json(999) == ""
    assert len(json.loads(m.plot_views_json())["plots"]) == len(m.plots)
