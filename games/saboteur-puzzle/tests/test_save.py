"""The save contract: round trips, a fresh game is {}, and damaged saves load safely."""

import json

import cases
import game
from helpers import close, fresh, h, wrong_choice


def test_a_played_game_round_trips_exactly():
    fresh()
    h("dismiss_intro")
    close("c1n1")
    h("case", id="c2n3")
    h("mark_statement", i=0, value="F")
    h("mark_crew", p=1, value="L")
    h("mark_cell", p=0, s=1, r=2, value=-1)
    h("hint")
    h("name", who=wrong_choice(cases.BY_ID["c2n3"]))
    h("check", on=False)
    h("practice")
    state = json.loads(json.dumps(game.get_state()))
    assert state["achievements_earned"] and state["schema"] == 1
    game.load_state(state)
    assert json.loads(json.dumps(game.get_state())) == state
    assert game.game.current == state["current"] and game.game.check_on is False


def test_damaged_saves_never_crash_and_never_invent_progress():
    for junk in (None, [], "x", 5, {"attempts": []}, {"best": {"c1n1": 9, "nope": 3}}, {"current": "e:zz"},
                 {"attempts": {"c1n1": {"marks": {"s": {"99": "T", "0": "Q"}, "c": [], "g": {"9.9.9": 1}}, "tries": -4}}},
                 {"beats": ["orsa:honest", "nobody:honest", "orsa:king", 3]}, {"endless": {"bad": 3}}, {"asked": {"c1n1": 12}}):
        game.load_state(junk)
        out = h("open")
        assert out["totals"]["cleared"] == 0 and out["totals"]["seeds"] == 0
    game.load_state({"beats": ["orsa:honest"]})
    assert h("open")["totals"]["beats"] == 1
    game.load_state({})
    assert game.get_state() == {}
