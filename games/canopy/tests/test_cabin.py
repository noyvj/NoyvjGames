"""R4-PC-20: things found, made and solved can be put up in the cabin."""
import json


def test_placing_moving_and_taking_down(game_env):
    m = game_env.module
    assert m.cabin_place("mantel", "Fly agaric") is False
    game_env.local_storage.setItem(m.FINDS_STORAGE_KEY, json.dumps({"found": 2}))
    assert m.cabin_place("mantel", "Fly agaric") is True and m.cabin_place("roof", "Fly agaric") is False
    assert m.cabin_place("shelf", "Fly agaric") is True
    assert m.cabin_placed() == {"shelf": "Fly agaric"}
    assert m.cabin_place("shelf", "") is True and m.cabin_placed() == {}
    for point in m.PANELS[1][5][1:]:
        m.panel_open(1) if point == m.PANELS[1][5][1] else None
        m.panel_step(point)
    assert m.PANEL_GIFTS[1] in [i["name"] for i in json.loads(m.cabin_json())["items"]]
