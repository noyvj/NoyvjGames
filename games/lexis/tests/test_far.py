"""Planets 4 and 5 through the game's one entry point: unlocking, play, contact, saving and old saves."""

import json

import game
import story
from answers import PLACE_KEYS, turning_truth
from pulse import say_door, say_lamps
from tally import DIGITS


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def setup_function():
    call(action="reset")


def reach_planet_four():
    call(action="speak", marks=say_door("open"))
    call(action="speak", marks=say_lamps(5))
    call(action="speak", planet="compound", glyph="ku")
    call(action="speak", planet="compound", glyph="tu")
    call(action="speak", planet="bridge", message="tu p 0101")
    call(action="speak", planet="bridge", message="tu q")


def reach_planet_five():
    reach_planet_four()
    call(action="speak", planet="tally", message="ec")


def finish():
    reach_planet_five()
    call(action="speak", planet="turning", message="sv aa")
    call(action="speak", planet="turning", message="vv ad")


def test_the_farther_worlds_open_one_after_the_other():
    assert "error" in call(action="open", planet="tally")
    assert "error" in call(action="speak", planet="turning", message="rr e")
    assert call(action="open")["planets"]["tally"]["unlocked"] is False
    reach_planet_four()
    assert call(action="open", planet="tally")["planet"] == "tally"
    assert "error" in call(action="open", planet="turning")
    call(action="speak", planet="tally", message="ec")
    assert call(action="open", planet="turning")["planet"] == "turning"


def test_planet_four_reveals_scenes_and_signs_and_is_met_by_twenty_three():
    reach_planet_four()
    view = call(action="open", planet="tally")
    assert view["scenes"] == [] and view["digits"] == [] and view["scenes_total"] == 6 and not view["settled"]
    for _ in range(9):
        view = call(action="next_scene", planet="tally")
    assert len(view["scenes"]) == 6 and view["settled"] and view["digits"] == ["d", "a", "b", "e", "c"]
    assert not any("ec" == s["token"] for s in view["scenes"])          # the request is never shown outright
    view = call(action="speak", planet="tally", message="dc")
    assert view["wall"] == 21 and view["planets"]["tally"]["contact"] is False
    view = call(action="speak", planet="tally", message="ec")
    assert view["wall"] == 23 and view["planets"]["tally"]["contact"] is True
    assert view["reaction"]["text"] == "On the wall, 23 tiles are lit."


def test_planet_five_lists_places_as_they_are_seen_and_is_met_by_the_exact_store():
    reach_planet_five()
    view = call(action="next_scene", planet="turning")
    assert [p["key"] for p in view["places"]] == ["r1", "r2"] and view["shapes"] == ["r"]
    for _ in range(9):
        view = call(action="next_scene", planet="turning")
    assert sorted(p["key"] for p in view["places"]) == sorted(PLACE_KEYS) and view["settled"]
    call(action="speak", planet="turning", message="rr e")
    call(action="speak", planet="turning", message="sv aa")
    view = call(action="speak", planet="turning", message="vv ad")
    assert view["planets"]["turning"]["contact"] is False                # water is still there
    view = call(action="speak", planet="turning", message="rv b")
    assert view["planets"]["turning"]["contact"] is True
    assert view["store"] == [{"label": "grain", "count": 12}, {"label": "fire", "count": 7}]


def test_notebooks_check_by_count_only_and_accept_ordinary_words():
    reach_planet_five()
    call(action="write", planet="tally", form="a", gloss="Two")
    call(action="write", planet="tally", form="b", gloss="7")
    call(action="write", planet="tally", form="zz", gloss="ignored")
    assert call(action="open", planet="tally")["notebook"] == {"a": "two", "b": "7"}
    assert call(action="confirm", planet="tally", forms=["a", "b", "c"]) == {"right": 1, "chosen": 3, "confirm_stamp": True}
    call(action="write", planet="turning", form="r2", gloss="bring")
    call(action="write", planet="turning", form="v2", gloss="set to")
    call(action="write", planet="turning", form="v1", gloss="water")
    assert call(action="confirm", planet="turning", forms=["r2", "v2", "v1"])["right"] == 2


def test_no_view_says_which_entries_are_right():
    reach_planet_five()
    for planet in ("tally", "turning"):
        view = call(action="open", planet=planet)
        assert "right" not in view and "confirmed" not in json.dumps(view["notebook"])


def test_the_save_round_trips_both_worlds():
    finish()
    call(action="next_scene", planet="tally")
    call(action="next_scene", planet="turning")
    call(action="write", planet="tally", form="d", gloss="1")
    call(action="write", planet="turning", form="r1", gloss="water")
    saved = json.loads(json.dumps(game.get_state()))
    assert saved["wall"] == 23 and saved["store"] == [["grain", 12], ["fire", 7]]
    call(action="reset")
    assert game.get_state().get("wall") is None
    game.load_state(saved)
    game.load_state(saved)                                              # loading twice changes nothing
    assert json.loads(json.dumps(game.get_state())) == saved


def test_an_old_save_loads_unchanged_and_writes_no_new_keys():
    reach_planet_four()
    saved = json.loads(json.dumps(game.get_state()))
    assert not {"tally", "turning", "wall", "store"} & set(saved)
    assert set(saved["contact"]) == {"pulse", "compound", "bridge"} and saved["version"] == 3
    call(action="reset")
    game.load_state(saved)
    assert json.loads(json.dumps(game.get_state())) == saved
    assert call(action="open")["planets"]["tally"]["unlocked"] is True   # a finished old save flies straight on


def test_a_damaged_far_save_never_raises():
    for junk in ({"tally": 5, "turning": "x", "wall": "many", "store": 7},
                 {"tally": {"scenes_seen": [1], "notebook": 3, "spoken": "ec"}, "wall": 99, "store": [["gold", 2], 5, ["fire", "x"], ["grain", 3]]},
                 {"store": [["fire", True]], "wall": True, "contact": {"tally": 0}}):
        call(action="reset")
        game.load_state(junk)
        data = game.get_state()
        assert data.get("wall", 0) == 0 and data.get("store", []) in ([], [["grain", 3]])


def test_the_report_adds_the_farther_worlds_only_after_their_contact():
    reach_planet_four()
    report = call(action="open")["report"]
    assert [p["planet"] for p in report["planets"]] == ["pulse", "compound", "bridge"]
    assert "nothing, one, two" not in json.dumps(report)
    call(action="speak", planet="tally", message="ec")
    report = call(action="open")["report"]
    assert [p["planet"] for p in report["planets"]][-1] == "tally"
    call(action="speak", planet="turning", message="sv aa")
    call(action="speak", planet="turning", message="vv ad")
    report = call(action="open")["report"]
    assert [p["planet"] for p in report["planets"]] == ["pulse", "compound", "bridge", "tally", "turning"]
    assert report["totals"]["sent"] == sum(p["sent"] for p in report["planets"])


def test_the_story_goes_on_and_still_gives_nothing_away():
    finish()
    ids = [b["id"] for b in call(action="open")["story"]["beats"]]
    assert ids == ["home", "planet5", "planet4", "closing", "planet3", "planet2", "planet1"]
    new = " ".join(text for beat in story.BEATS if beat["planet"] in ("tally", "turning")
                   for _speaker, text in beat["lines"]).lower()
    for word in ("add", "take away", "subtract", "set to", "five signs", "smallest", "twenty", "behind"):
        if word == "behind":
            continue                                                     # "Behind her" is ordinary speech
        assert word not in new, word


def test_the_museum_hangs_the_new_cases_once_in_range():
    assert len(call(action="open")["museum"]) == 13
    reach_planet_four()
    assert len(call(action="open")["museum"]) == 18
    call(action="speak", planet="tally", message="ec")
    call(action="write", planet="tally", form="d", gloss="one")
    museum = call(action="open")["museum"]
    assert len(museum) == 24
    first = [m for m in museum if m["planet"] == "tally"][0]
    assert first["form"] == "sign 1" and first["confirmed"] is True
