"""Saves: round trips, the committed fixtures, and hostile data."""

import json
from pathlib import Path

import game
import logic
import waters
from helpers import fresh, h, play, water_cell
from shared_state import state_problems

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def roundtrip():
    saved = json.loads(json.dumps(game.get_state()))
    game.load_state(saved)
    assert game.get_state() == saved
    assert not state_problems(saved)
    return saved


def test_a_part_marked_chart_survives_a_save():
    fresh()
    play("c1-1")
    play("drift-4", own=True)
    h("start", chart="c3-2")
    h("send", inst=1)
    chart = waters.chart("c3-2")
    h("ping", cell=water_cell(chart))
    h("mark", cell=next(logic.bits(chart["solution"])), to="echo")
    h("hint")
    saved = roundtrip()
    assert set(saved["bench"]) == {"id", "sent", "own", "echo", "water", "hinted"} and saved["drift"]["recent"] == [4]
    h("check")
    assert roundtrip()["bench"]["checked"] is True


def test_the_committed_fixtures_still_load_unchanged():
    files = sorted(FIXTURES.glob("*.json"))
    assert {p.name for p in files} >= {"fresh.json", "mid_game.json"}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        game.load_state(data)
        assert game.get_state() == data, path.name
        assert "error" not in h("open")


def test_hostile_saves_keep_only_what_adds_up():
    for junk in (None, 4, "x", [], {"filed": 3}, {"drift": "no"}, {"bench": []}, {"bench": {"id": "c9-9"}}, {"bench": {"id": ["c1-1"]}}):
        game.load_state(junk)
        assert game.get_state() == {}, junk
    game.load_state({"filed": {"c1-1": {"silent": "yes", "unaided": True}, "nope": {}, "c1-2": 7},
                     "drift": {"count": -4, "recent": [0, 2, 2, "3", True, 5], "species": ["silt_thumb", "kraken", 4]},
                     "achievements_earned": ["full_archive"]})
    state = game.get_state()
    assert state["filed"] == {"c1-1": {"unaided": True}}
    assert state["drift"] == {"count": 2, "recent": [2, 5], "species": ["silt_thumb"]}
    assert "full_archive" not in state["achievements_earned"]


def test_a_bench_that_does_not_add_up_is_trimmed():
    chart = waters.chart("c1-1")
    buoy = chart["instruments"][0][1]
    game.load_state({"bench": {"id": "c1-1", "sent": [0, 0, 99, "1"], "own": [buoy, -1], "echo": [buoy, 99], "hinted": "yes"}})
    assert game.get_state()["bench"] == {"id": "c1-1", "sent": [0]}
    cells = list(logic.bits(chart["solution"]))
    game.load_state({"bench": {"id": "c1-1", "echo": cells, "own": [cells[0]]}})
    left = game.get_state()["bench"]
    assert left["echo"] == cells[1:] and "own" not in left, "a chart is never saved already finished, and it can still be finished"
    assert h("mark", cell=cells[0], to="echo")["filed"]
