"""R4-PX-23: understood messages turn over tiles of a mural."""
import json

import game
import room_mural as m


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def mural():
    return call(action="room", room="mural")["room"]


def test_each_different_understood_message_is_one_tile():
    assert mural()["open"] == []
    call(action="speak", marks="1111")                    # not understood
    call(action="next_scene")
    good = call(action="open")["scenes"][0]["marks"]
    call(action="speak", marks=good)
    call(action="speak", marks=good)
    assert len(mural()["open"]) == 1 and mural()["cards"] == [{"number": 1, "planet": "Planet 1"}]


def test_the_picture_fills_up_is_kept_and_survives_a_save():
    assert sorted(m.ORDER) == list(range(m.TILES))
    game.state.spoken = []
    game.state.compound_spoken = ["ko", "mo", "mu", "to", "ku", "tu"]
    assert len(mural()["open"]) == 6
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    game.state.compound_spoken = []                       # the sent log rolls over; the postcards stay
    assert len(mural()["open"]) == 6
    call(action="reset")
    game.load_state({"rooms": {"mural": {"cards": ["9:x", 4, "1:0001", "1:0001"]}}})
    assert game.get_state()["rooms"]["mural"] == {"cards": ["1:0001"]}
