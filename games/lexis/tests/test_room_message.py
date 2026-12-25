"""R4-PX-12: a message made of known signs, carried by a short code."""
import json

import game
import room_message as m


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")
    game.state.contact["pulse"] = True


def room(**more):
    return call(action="room", room="message", **more)


def test_every_line_has_a_code_and_a_changed_code_is_refused():
    for i in range(len(m.CATALOG)):
        assert m.decode(m.encode([i])) == [i]
    code = m.encode([0, 17, 30])
    assert m.decode(code.lower()) == [0, 17, 30]
    swapped = code[:-1] + ("A" if code[-1] != "A" else "B")
    for bad in (swapped, code[:-2], "M-", "hello", "M-" + "A" * 20, ""):
        assert m.decode(bad) is None, bad


def test_only_known_signs_can_be_put_in():
    choices = room()["room"]["choices"]
    assert {c["planet"] for c in choices} == {"Planet 1"} and len(choices) == 10
    assert room(op="make", lines=[12])["result"] is None
    made = room(op="make", lines=[3, 8])["result"]
    assert made["made"].startswith("M-") and len(made["lines"]) == 2


def test_reading_shows_signs_first_and_meanings_only_for_known_worlds():
    code = m.encode([3, 10])
    plain = room(op="read", code=code)["result"]
    assert len(plain["lines"]) == 2 and not any("meaning" in x for x in plain["lines"])
    shown = room(op="read", code=code, reveal=True)["result"]["lines"]
    assert shown[0]["meaning"] == "3 lamps" and shown[1]["meaning"].startswith("Make contact")
    assert "error" in room(op="read", code="M-nonsense")["result"]
    assert game.get_state()["rooms"]["message"] == {"done": [code]}
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert game.get_state()["rooms"]["message"] == {"done": [code]}
