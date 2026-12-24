"""R4-PX-21: two lines for a returning player."""
import json

import game
from pulse import say_door, say_lamps


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_a_new_player_gets_no_recap():
    assert call(action="recap")["recap"] == []


def test_the_recap_names_the_last_transmission_and_the_next_goal():
    for _ in range(2):
        call(action="next_scene")
    lines = call(action="recap")["recap"]
    assert len(lines) == 2 and "after transmission 2" in lines[0] and "2 lamps are lit" in lines[0]
    assert lines[1].startswith("Next: Planet 1.")


def test_it_follows_the_planet_and_changes_nothing():
    call(action="next_scene")
    call(action="speak", marks=say_door("open"))
    call(action="speak", marks=say_lamps(5))
    before = game.get_state()
    assert "not yet received" in call(action="recap", planet="compound")["recap"][0]
    call(action="next_scene", planet="compound")
    assert "small water" in call(action="recap", planet="compound")["recap"][0]
    call(action="next_scene", planet="bridge")
    assert "big water" in call(action="recap", planet="bridge")["recap"][0]
    assert call(action="recap")["recap"][1].startswith("Next: Planet 2.")
    assert game.get_state()["contact"] == before["contact"]
