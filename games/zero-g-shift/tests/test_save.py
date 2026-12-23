"""The save contract: get_state() writes only what differs from a fresh game; load_state() validates every field on its own."""

import json

import bays
import game
import rules


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def fresh():
    game.game.__init__()


def play_a_little():
    fresh()
    for d in bays.BY_ID["first-pallet"].line:           # clears bay 1 at par
        call(action="thrust", d=d)
    call(action="pick", bay="dock-lane")
    call(action="thrust", d="D")
    call(action="thrust", d="R")
    call(action="back")
    call(action="restart")
    call(action="pick", bay="corner-stack")
    call(action="thrust", d="D")


def test_a_fresh_game_saves_as_nothing():
    fresh()
    assert game.get_state() == {}


def test_only_changed_keys_are_written_and_the_state_is_json_safe():
    play_a_little()
    state = game.get_state()
    assert set(state) == {"schema", "cur", "cleared", "lines", "aside", "tally", "facts", "achievements_earned"} and state["schema"] == 1
    assert state["cur"] == "corner-stack" and state["cleared"] == {"first-pallet": 4}
    assert state["lines"] == {"first-pallet": "DRDL", "corner-stack": "D"} and state["aside"] == {"dock-lane": "D"}
    assert state["tally"] == {"moves": 7, "back": 1, "restarts": 1} and state["facts"]["pure"] == ["first-pallet"] and state["facts"]["long"] >= 4
    assert state["achievements_earned"] == ["first_delivery", "nothing_wasted"] and json.loads(json.dumps(state)) == state
    fresh()
    call(action="thrust", d="D")
    call(action="back")
    assert "lines" not in game.get_state() and "cur" not in game.get_state()          # an emptied attempt is not stored


def test_the_save_round_trips_exactly_and_loading_twice_changes_nothing():
    play_a_little()
    state = json.loads(json.dumps(game.get_state()))
    before = dict(call(action="open"), move=None)                # the last-thrust record only feeds the slide animation and is never saved
    fresh()
    game.load_state(json.loads(json.dumps(state)))
    game.load_state(json.loads(json.dumps(state)))
    after = call(action="open")
    assert after == before and game.get_state() == state


def test_the_save_holds_nothing_about_time():
    play_a_little()
    text = json.dumps(game.get_state()).lower()
    for word in ("time", "date", "clock", "stamp", "seconds"):
        assert word not in text


def test_an_old_or_empty_save_loads_and_a_missing_key_falls_back_to_its_default():
    for data in ({}, None, [], "x", 5, {"schema": 1}, {"cleared": {"first-pallet": 4}}):
        fresh()
        game.load_state(data)
        v = call(action="open")
        assert v["bay"]["id"] == "first-pallet" and v["tally"]["moves"] == 0
    fresh()
    game.load_state({"cleared": {"first-pallet": 4}})
    assert call(action="open")["totals"]["cleared"] == 1


def test_bad_values_are_dropped_field_by_field():
    fresh()
    game.load_state({
        "cur": "no-such-bay", "cleared": {"first-pallet": 3, "dock-lane": "x", "corner-stack": 7, "short-haul": True, "nope": 9, "slow-drift": 10 ** 6},
        "lines": {"first-pallet": "DRDLXQ", "dock-lane": 7, "corner-stack": "UUUUUUUU"}, "aside": {"first-pallet": ["D"]},
        "tally": {"moves": -4, "back": "x", "restarts": 3, "hints": True}, "rungs": {"first-pallet": 9, "dock-lane": 2, "zzz": 1},
        "facts": {"long": 10 ** 6, "hatch": "yes", "back_out": 1, "pure": ["first-pallet", "dock-lane", 5]},
    })
    g = game.game
    assert g.current == "first-pallet"
    assert g.cleared == {"corner-stack": 7}                                   # 3 is below par 4 (impossible), the rest are not whole numbers in range
    assert g.lines.get("first-pallet") == "DRDL" and "dock-lane" not in g.lines
    assert g.aside == {} and g.tally == {"moves": 0, "back": 0, "restarts": 3, "hints": 0, "checks": 0}
    assert g.rungs == {"dock-lane": 2} and g.facts == {"long": 0, "hatch": 0, "back_out": 1} and g.pure == set()


def test_a_saved_line_is_cut_back_to_the_moves_that_really_play():
    b = bays.BY_ID["first-pallet"]
    assert game.valid_prefix(b, b.line) == b.line
    cut = game.valid_prefix(b, "DDDDDDDDDD")
    assert rules.replay(b, cut) is not None and len(cut) < 10
    assert game.valid_prefix(b, 5) == "" and game.valid_prefix(b, "D" * 1000) == game.valid_prefix(b, "D" * 400)
    assert len(game.valid_prefix(b, "DR" * 500)) <= game.MAX_LINE
