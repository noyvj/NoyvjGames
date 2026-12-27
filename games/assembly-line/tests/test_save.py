"""Saves: round trips, the committed fixtures, and hostile data."""

import json
from pathlib import Path

import floors
import game
import line
from helpers import fresh, h, ship
from shared_state import state_problems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def roundtrip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert game.get_state() == saved
    assert not state_problems(saved)
    return saved


def test_a_half_built_floor_and_the_book_survive_a_save():
    fresh()
    ship("o1-3", "parts")
    ship("o1-3", "space")
    h("start", order="o4-1")
    h("hint")
    h("place", cell=1, tool="bench-saw", dir=1)
    saved = roundtrip()
    assert set(saved) == {"schema", "medals", "own", "book", "cabinet", "floors", "hinted", "current", "achievements_earned"}
    assert saved["current"] == "o4-1" and saved["hinted"] == ["o4-1"] and len(saved["book"]["o1-3"]) == 2


def test_the_committed_fixtures_still_load_unchanged():
    files = sorted(FIXTURES.glob("*.json"))
    assert {p.name for p in files} >= {"fresh.json", "mid_game.json"}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        game.load_state(data)
        assert game.get_state() == data, path.name
        assert "error" not in h("open")


def test_hostile_saves_keep_only_what_adds_up():
    for junk in (None, 4, "x", [], {"medals": 3}, {"book": "no"}, {"floors": []}, {"current": ["o1-1"]}, {"floors": {"o9-9": "1=1"}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    good = floors.get("o1-1")["refs"][2]
    game.load_state({"medals": {"o1-1": ["cost", "gold", 4], "nope": ["parts"], "o1-2": 7}, "own": ["o1-1", "o1-3", 5],
                     "book": {"o1-1": [good, good, "zz", 9, "1=1"], "free": ["1=3"], "o7-7": [good]}, "cabinet": ["plank", "gold", 3],
                     "floors": {"o1-2": "junk", "o1-1": good}, "current": "o9-9", "achievements_earned": ["all_medals"]})
    state = game.get_state()
    assert state["medals"] == {"o1-1": ["cost"]} and state["own"] == ["o1-1"] and state["book"] == {"o1-1": [good]}
    assert state["cabinet"] == ["plank"] and state["floors"] == {"o1-1": good} and "current" not in state
    assert "all_medals" not in state["achievements_earned"]


def test_a_piece_the_order_does_not_offer_is_dropped():
    game.load_state({"floors": {"o1-1": line.encode({1: ("press", 1)})}})
    assert game.get_state() == {}
