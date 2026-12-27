"""Saves: round trips, the committed fixtures, and hostile data."""

import json
from pathlib import Path

import game
from helpers import fresh, h, play, sort_all
from shared_state import state_problems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def roundtrip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert game.get_state() == saved
    assert not state_problems(saved)
    return saved


def test_a_half_built_machine_survives_a_save():
    fresh()
    play("c1-1")
    play("odd-4", slip=True)
    h("start", job="c3-2")
    h("sort", item=0, to="keep" if game.game.job["pile"][0]["part"] else "scrap")
    saved = roundtrip()
    assert saved["bench"] == {"job": "c3-2", "sorted": [0]} and saved["odd"]["recent"] == [4]
    sort_all()
    h("hint")
    h("fit", part="foot")
    saved = roundtrip()
    assert saved["bench"]["fitted"] == ["foot"] and saved["bench"]["hinted"] is True


def test_the_committed_fixtures_still_load_unchanged():
    files = sorted(FIXTURES.glob("*.json"))
    assert {p.name for p in files} >= {"fresh.json", "mid_game.json"}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        game.load_state(data)
        assert game.get_state() == data, path.name
        assert "error" not in h("open")


def test_hostile_saves_keep_only_what_adds_up():
    for junk in (None, 4, "x", [], {"shelf": 3}, {"odd": "no"}, {"bench": []}, {"bench": {"job": "c9-9"}}, {"bench": {"job": ["c1-1"]}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    game.load_state({"shelf": {"c1-1": {"tidy": "yes", "unaided": True}, "nope": {}, "c1-2": 7},
                     "odd": {"count": -4, "recent": [0, 2, 2, "3", True, 5], "parts": ["robot:frame", "robot:nope", 4]},
                     "achievements_earned": ["every_voice"]})
    state = game.get_state()
    assert state["shelf"] == {"c1-1": {"unaided": True}}
    assert state["odd"] == {"count": 2, "recent": [2, 5], "parts": ["robot:frame"]}
    assert "every_voice" not in state["achievements_earned"]


def test_a_bench_that_breaks_the_rules_is_trimmed():
    fresh()
    h("start", job="c1-6")
    total = len(game.game.job["pile"])
    game.load_state({"bench": {"job": "c1-6", "sorted": [0, 0, 99, "1"], "fitted": ["frame"], "slips": -1}})
    assert game.get_state()["bench"] == {"job": "c1-6", "sorted": [0]}
    game.load_state({"bench": {"job": "c1-6", "sorted": list(range(total)), "fitted": ["frame", "eye", "brain"]}})
    assert game.get_state()["bench"]["fitted"] == ["frame"]
    order = ["frame", "brain", "neck", "head", "eye"]
    game.load_state({"bench": {"job": "c1-6", "sorted": list(range(total)), "fitted": order}})
    assert game.get_state()["bench"]["fitted"] == order[:-1]
