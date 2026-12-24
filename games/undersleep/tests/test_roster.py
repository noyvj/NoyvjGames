"""Six characters, each with their own days, home and habits."""

import json

import game
import people


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def live(days):
    out = None
    for _ in range(days):
        out = call(action="run")
        if out["pending"]:
            out = call(action="choose", i=0)
    return out


def test_everyone_has_their_own_day_and_room():
    call(action="reset")
    rooms, plans = set(), set()
    for char in people.ORDER:
        out = call(action="set_character", id=char)
        assert out["ok"] and out["who"]["id"] == char and out["day"] == 1
        rooms.add(out["room"])
        plans.add(json.dumps([(b["kind"], b["start"]) for b in out["blocks"]]))
        assert live(3)["day"] == 4
    assert len(rooms) == len(people.ORDER) and len(plans) >= 4
    assert call(action="set_character", id="you")["day"] == 4


def test_characters_differ_and_switching_survives_a_save():
    call(action="reset")
    call(action="set_character", id="teddy")
    live(2)
    state = json.loads(json.dumps(game.get_state()))
    game.load_state(state)
    out = call(action="open")
    assert out["who"]["name"] == "Teddy" and out["day"] == 3
    assert json.loads(json.dumps(game.get_state())) == state
