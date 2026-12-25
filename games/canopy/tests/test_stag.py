"""R4-PC-19: the stag's posture follows the state of the forest."""
import json


def test_mood_follows_the_forest(game_env):
    m = game_env.module
    assert m.stag_mood() == "calm" and json.loads(m.stag_json())["on"] is False
    m.plots[0].biodiversity = m.BIODIVERSITY_WILDLIFE_THRESHOLD
    assert m.stag_mood() == "proud"
    for plot in m.plots[:12]:
        plot.state = m.BARE
    assert m.stag_mood() == "sad"
    m.set_stag(True)
    state = json.loads(m.stag_json())
    assert state["on"] and state["seen"] == 1
