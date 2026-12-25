"""R4-PX-29: a sketch of each people, once their world has answered."""
import json
import re

import game
import room_sketches as s


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def test_pages_fill_with_contact():
    people = call(action="room", room="sketches")["room"]["people"]
    assert len(people) == 5 and not any("strokes" in p for p in people)
    game.state.contact["pulse"] = True
    out = call(action="room", room="sketches")
    assert out["room"]["people"][0]["strokes"] and "strokes" not in out["room"]["people"][1]
    assert next(r for r in out["rooms"] if r["id"] == "sketches")["done"] == 1


def test_strokes_stay_on_the_page_and_the_notes_keep_the_house_style():
    from test_story import FORBIDDEN
    pattern = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)
    for _planet, name, note, strokes in s.PEOPLE:
        assert all(0 <= v <= 100 for stroke in strokes for point in stroke for v in point)
        for text in (name, note):
            assert "—" not in text and "!" not in text and not pattern.search(text), text
