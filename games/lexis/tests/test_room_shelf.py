"""R4-PX-10 and the side-room plumbing: one of each object seen."""
import json

import game
from pulse import say_door, say_lamps


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def shelf():
    return call(action="room", room="shelf")


def names():
    return {i["name"] for i in shelf()["room"]["items"] if i["seen"]}


def test_the_shelf_starts_empty_and_is_listed():
    answer = shelf()
    entry = next(r for r in answer["rooms"] if r["id"] == "shelf")
    assert entry["done"] == 0 and entry["total"] == 12 and entry["locked"] == ""
    assert names() == set()


def test_objects_arrive_from_scenes_and_from_what_you_send():
    call(action="next_scene")
    assert names() == {"Station lamp"}
    call(action="speak", marks=say_door("open"))
    call(action="speak", marks=say_lamps(5))
    call(action="next_scene", planet="compound")
    assert names() == {"Station lamp", "Station door", "Market tray", "Small water"}
    call(action="speak", planet="compound", glyph="tu")
    assert "Big fire" in names()


def test_every_specimen_can_be_collected_and_nothing_is_saved_for_it():
    for planet in ("pulse", "compound", "bridge", "tally", "turning"):
        game.state.contact[planet] = True
        for _ in range(20):
            call(action="next_scene", planet=planet)
    for glyph in ("ko", "ku", "mo", "mu", "to", "tu"):
        call(action="speak", planet="compound", glyph=glyph)
    assert shelf()["room"] and len(names()) == 12
    assert "rooms" not in game.get_state()


def test_an_unknown_room_is_just_the_list():
    answer = call(action="room", room="nope", op="x")
    assert answer["room"] is None and answer["rooms"]
