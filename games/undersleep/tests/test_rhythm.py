"""Rhythm, entrainment and chronotypes, as the player meets them."""

import json

import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def test_presets_change_the_starting_clock_only_before_the_first_day():
    call(action="reset")
    assert "07:30" in call(action="open")["clock_words"]
    owl = call(action="preset", id="owl")
    assert "09:30" in owl["clock_words"] and owl["who"]["chronotype"] == "Night owl"
    call(action="run")
    if call(action="open")["pending"]:
        call(action="choose", i=0)
    before = call(action="open")["clock_words"]
    assert call(action="preset", id="planner")["clock_words"] == before


def test_keeping_the_same_day_raises_the_rhythm_card():
    call(action="reset")
    first = call(action="open")["rhythm_card"]["rhythm"]
    for _ in range(4):
        out = call(action="run")
        if out["pending"]:
            out = call(action="choose", i=0)
    assert out["rhythm_card"]["rhythm"] > first + 40 and out["rhythm_card"]["bonus"] != "x1.00"
