"""R4-PC-2: the Night Forest look and its eight animals."""
import json


def test_meeting_animals_only_at_night(game_env):
    m = game_env.module
    assert len(m.NIGHT_ANIMALS) == 8 and len({n for _i, n in m.NIGHT_ANIMALS}) == 8
    m.plots[1].biodiversity = m.BIODIVERSITY_WILDLIFE_THRESHOLD
    game_env.select(1)
    assert m.night_seen() == [] and m.night_log_line() == ""
    m.set_night(True)
    game_env.select(1)
    assert m.night_seen() == [m.NIGHT_ANIMALS[1]]
    assert "Night animals (1/8): \U0001F987 bat" in m.night_log_line()
    state = json.loads(m.night_json())
    assert state["on"] and sum(a["seen"] for a in state["animals"]) == 1
    m.render()
