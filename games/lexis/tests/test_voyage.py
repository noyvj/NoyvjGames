"""R4-PX-7: planets 2 and 3 in either order, the crew noticing which, and one hail every world opens with."""
import json

import game
import hail
import story
from pulse import PULSE, say_door, say_lamps


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def pulse():
    call(action="speak", marks=say_door("open"))
    call(action="speak", marks=say_lamps(5))


def compound():
    call(action="speak", planet="compound", glyph="ku")
    return call(action="speak", planet="compound", glyph="tu")


def bridge():
    call(action="speak", planet="bridge", message="tu p 0101")
    return call(action="speak", planet="bridge", message="tu q")


def ids(view):
    return [b["id"] for b in view["story"]["beats"]]


def test_planet_three_first_changes_what_the_crew_say_and_holds_the_rest_back():
    pulse()
    view = bridge()
    assert view["planets"]["bridge"]["contact"] and ids(view) == ["planet3", "planet1"]
    assert view["report"] is None and not view["planets"]["tally"]["unlocked"]
    assert "before the market world" in view["story"]["beats"][0]["lines"][0]["text"]
    done = compound()
    assert ids(done) == ["closing", "planet2", "planet3", "planet1"]
    assert done["report"] and done["planets"]["tally"]["unlocked"]
    assert "from the counting station" in done["story"]["beats"][1]["lines"][0]["text"]


def test_the_usual_order_reads_as_before():
    pulse()
    compound()
    view = bridge()
    assert ids(view) == ["closing", "planet3", "planet2", "planet1"]
    assert "before the market world" not in json.dumps(view["story"])


def test_the_order_survives_a_save_and_an_old_save_is_the_usual_order():
    pulse()
    bridge()
    saved = json.loads(json.dumps(game.get_state()))
    call(action="reset")
    game.load_state(saved)
    assert ids(call(action="open")) == ["planet3", "planet1"]
    call(action="reset")
    game.load_state({"contact": {"pulse": True, "compound": True, "bridge": True}})
    assert ids(call(action="open")) == ["closing", "planet3", "planet2", "planet1"]


def test_the_hail_is_three_words_everywhere_and_grows_with_the_difficulty():
    assert [len(w) for w in hail.view("pulse")["marks"]] == [4, 4, 4]
    assert all(PULSE.by_form(m) is None and m[0] == "1" for m in hail.PULSE_HAIL)      # not words of the language
    sizes = []
    for planet in ("compound", "bridge", "tally", "turning"):
        words = hail.view(planet)["words"]
        assert len(words) == 3 and len({tuple(w) for w in words}) == 3
        sizes.append(len(words[0]))
    assert sizes == sorted(sizes) and len(set(sizes)) == 4
    from glyphs import COMPONENT_PATHS, MARKER_PATHS, TALLY_PATHS, TURNING_PATHS
    puzzle = set(COMPONENT_PATHS.values()) | set(MARKER_PATHS.values()) | set(TALLY_PATHS.values()) | set(TURNING_PATHS.values())
    assert not puzzle & set(hail.STROKES)


def test_every_variant_line_keeps_the_house_style():
    import re
    from test_story import FORBIDDEN
    pattern = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)
    assert story.variant_text()
    for text in story.variant_text():
        assert "—" not in text and "!" not in text and not pattern.search(text), text
