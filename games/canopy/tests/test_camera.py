"""R4-PC-23: photographing animals on plots that have wildlife."""
import json


def test_a_centred_shot_gets_three_stars_and_fills_the_album(game_env):
    m = game_env.module
    assert m.camera_snap(0, 150, 100) == -1  # no wildlife yet
    m.plots[0].biodiversity = m.BIODIVERSITY_WILDLIFE_THRESHOLD
    state = json.loads(m.camera_json(0))
    assert state["plots"] == [0] and state["animal"] == "owl"
    assert m.camera_snap(0, state["x"] + 200, state["y"]) == 0 and json.loads(m.camera_json(0))["photos"] == 0
    assert m.camera_snap(0, state["x"], state["y"]) == 3
    state = json.loads(m.camera_json(0))
    assert state["photos"] == 1 and state["album"][0]["stars"] == 3
    assert m.camera_snap(0, state["x"] + 60, state["y"]) == 1
    assert json.loads(m.camera_json(0))["album"][0]["stars"] == 3
