"""R4-PC-14: the data behind the 3D view."""
import json


def test_it_lists_every_plot_with_its_shape(game_env):
    m = game_env.module
    game_env.select(2)
    m.plots[3].ticks_intact = m.MATURITY_TICKS * 2
    data = json.loads(m.view3d_json())
    assert data["cols"] == m.GRID_COLS and len(data["plots"]) == len(m.plots) and data["selected"] == 2
    assert data["plots"][3]["grown"] == 1.0 and data["plots"][0]["state"] == "preserved"
