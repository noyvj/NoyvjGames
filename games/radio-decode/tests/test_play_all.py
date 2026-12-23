"""Every one of the fifty messages can be decoded through the engine's own actions, the bands open in order and the save holds it all."""

import json

import game
import messages
from helpers import fresh, h, solve
from shared_state import state_problems


def test_fifty_messages_in_order_and_bands_open_at_six():
    fresh()
    assert messages.TOTAL == 50 and [len(b["messages"]) for b in messages.BANDS] == [10] * 5
    for band in range(5):
        if band:
            assert h("band", band=band + 1)["ok"], band
        if band < 4:
            assert not h("band", band=band + 2)["ok"]
        for msg in messages.in_band(band):
            v = solve(msg["id"])
            assert v["verdict"]["kind"] == "filed", (msg["id"], v["message"])
    state = game.get_state()
    assert not state_problems(state) and len(state["filed"]) == 50
    json.dumps(state)
    game.game.__init__()
    game.load_state(state)
    assert game.get_state() == state
    assert h("next")["ok"] is False


def test_bands_two_to_five_are_shut_at_the_start():
    fresh()
    for band in (2, 3, 4, 5):
        assert not h("band", band=band)["ok"]
    assert not h("jump", id="d01")["ok"]
    assert h("next")["bench"]["id"] == "n01"
