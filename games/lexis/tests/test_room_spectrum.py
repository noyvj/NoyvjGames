"""R4-PX-15: every light signal has exactly one reading."""
import json

import game
import room_spectrum as s


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_every_signal_has_exactly_one_reading():
    for lines, sending, shift, moving in s.SIGNALS:
        assert s.explains(lines, sending, shift), (lines, sending)
        assert s.readings(lines, moving) == [tuple(sorted(sending))], (lines, s.readings(lines, moving))
        assert moving or shift == 0


def test_the_card_is_sorted_visible_light():
    for _name, lines in s.ELEMENTS.values():
        assert list(lines) == sorted(lines) and all(400 <= x <= 720 for x in lines)
    for lines, *_rest in s.SIGNALS:
        assert all(400 <= x <= 720 for x in lines)


def test_naming_counts_and_only_the_exact_set_finishes():
    game.state.contact["pulse"] = True
    room = call(action="room", room="spectrum")["room"]
    assert "answer" not in room["signals"][0] and len(room["card"]) == 6
    part = call(action="room", room="spectrum", op="name", signal="signal4", elements=["He", "H", "junk"])
    assert part["result"] == {"signal": "signal4", "right": 1, "wrong": 1, "missing": 1}
    assert "rooms" not in game.get_state()
    done = call(action="room", room="spectrum", op="name", signal="signal4", elements=["Li", "He"])
    assert done["room"]["signals"][3]["answer"] == ["helium", "lithium"]
