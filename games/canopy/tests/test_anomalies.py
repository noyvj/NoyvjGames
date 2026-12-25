"""R4-PC-29: each pair of pictures differs in exactly one place."""
import json


def test_exactly_one_place_differs_and_every_kind_turns_up(game_env):
    m = game_env.module
    seen = set()
    for number in range(1, 150):
        before, now, place, change = m.anomaly_scene(number)
        assert [i for i in range(m.SCENE_PLACES) if before[i] != now[i]] == [place], (number, change)
        seen.add(change)
    assert seen == set(m.ANOMALY_TYPES)


def test_finding_it_files_it(game_env):
    m = game_env.module
    _before, _now, place, _change = m.anomaly_scene(1)
    wrong = (place + 1) % m.SCENE_PLACES
    assert m.anomaly_pick(wrong) is False and json.loads(m.anomaly_json())["tried"] == [wrong]
    assert m.anomaly_pick(place) is True and m.anomaly_pick(place) is False
    state = json.loads(m.anomaly_json())
    assert state["solved"] == 1 and sum(c["filed"] for c in state["catalogue"]) == 1
    m.anomaly_next()
    assert json.loads(m.anomaly_json())["number"] == 2
