from helpers import fresh, send

import game
import hints
from engine import Fight


def test_nothing_is_suggested_until_asked():
    fresh()
    view = send("start", sector="s03")
    assert view["hint"] == []
    view = send("engage")
    assert view["hint"] == []
    view = send("hint")
    assert len(view["hint"]) == 1 and "jammed" in view["hint"][0]
    view = send("hint")
    assert len(view["hint"]) == 2 and view["hint"][1].startswith("Try this:")
    assert view["stats"]["hints"] == 2
    assert send("hint")["stats"]["hints"] == 2
    assert send("fire")["hint"] == []


def test_a_suggestion_changes_nothing():
    fresh()
    send("start", sector="s01")
    send("engage")
    before = game.get_state()["run"]
    send("hint")
    send("hint")
    assert game.get_state()["run"] == before


def test_every_intent_has_a_nudge_and_wide_rings_get_a_move():
    for enemy in ("picket", "moth", "jammer", "tender", "bulwark", "rig"):
        fight = Fight(["laser", "shield", "laser", "amplifier", "coolant", "repair", "shield", "amplifier"], enemy, swaps=3)
        for _ in range(4):
            assert len(hints.nudge(fight)) > 20
            fight.fire()
    assert hints.move(Fight(["laser"] * 8, "warden", swaps=3)).startswith("Try this")
