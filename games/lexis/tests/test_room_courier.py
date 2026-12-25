"""R4-PX-8: the silent courier answers only in signs, and more as you learn."""
import json

import game
import room_courier as c
from bridge import Stock, react as react_bridge
from compound import Tray, react as react_compound
from pulse import PULSE
from world import Station, react as react_pulse


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_every_answer_is_a_real_message_of_that_world():
    for _key, _label, replies in c.VISITS:
        assert react_pulse(replies[0][0], Station(0, "shut"), PULSE).understood
        assert react_compound(replies[1][0], Tray()).understood
        assert react_bridge(replies[2][0], Stock()).understood


def test_its_answers_grow_with_contact_and_are_never_translated():
    game.state.contact["pulse"] = True
    out = call(action="room", room="courier", op="visit", visit="greet")
    greet = out["room"]["visits"][0]
    assert [r["stage"] for r in greet["replies"]] == [1] and not greet["new"]
    assert set(greet["replies"][0]) == {"words", "move", "stage"}
    game.state.contact["bridge"] = True
    assert call(action="room", room="courier")["room"]["visits"][0]["new"]
    out = call(action="room", room="courier", op="visit", visit="greet")
    assert [r["stage"] for r in out["room"]["visits"][0]["replies"]] == [1, 3]
    assert sorted(game.get_state()["rooms"]["courier"]["done"]) == ["greet:bridge", "greet:pulse"]


def test_junk_is_ignored():
    game.state.contact["pulse"] = True
    assert call(action="room", room="courier", op="visit", visit="zzz")["result"] is None
    assert "rooms" not in game.get_state()
