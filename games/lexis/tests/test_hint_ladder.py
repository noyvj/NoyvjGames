"""QI-54: handle({"action": "hint"}), the rungs for shared/hint-ladder.js."""
import json

import game


def call(**request):
    return json.loads(game.handle(json.dumps(request)))


def test_every_planet_has_three_rungs_and_asking_changes_nothing():
    call(action="reset")
    game.load_state({"contact": {"pulse": True, "compound": True, "bridge": True, "tally": True}})
    before = game.get_state()
    for planet in game.PLANETS:
        ladder = call(action="hint", planet=planet)["ladder"]
        assert ladder["id"] == "lexis:" + planet and ladder["nudge"] and ladder["hint"] and ladder["answer"]
    assert game.get_state() == before


def test_only_signs_already_received_are_named_and_views_carry_no_ladder():
    call(action="reset")
    assert "1000 lamp" in call(action="hint")["ladder"]["answer"]
    assert "ladder" not in call(action="open")
    game.load_state({"contact": {"pulse": True}})
    assert "means" not in call(action="hint", planet="compound")["ladder"]["answer"]
    call(action="next_scene", planet="compound")
    answer = call(action="hint", planet="compound")["ladder"]["answer"]
    assert "part 1 means" in answer and "part 3" not in answer


def test_a_planet_out_of_range_gives_no_hint():
    call(action="reset")
    assert "error" in call(action="hint", planet="turning")
