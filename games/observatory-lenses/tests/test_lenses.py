"""Lens Stack's own rules: how rays bend, placing from a limited tray, and that every tube is possible with the fewest lenses it claims."""

from fractions import Fraction

import levels
import optics
import rules


def test_lenses_bend_rays_the_right_way():
    assert optics.bend("g", Fraction(2), Fraction(0)) == -1          # gathering: a high ray turns down
    assert optics.bend("s", Fraction(-2), Fraction(0)) == Fraction(1, 2)
    assert optics.bend("n", Fraction(2), Fraction(0)) == Fraction(1, 2)
    assert optics.bend("u", Fraction(3), Fraction(0)) == Fraction(1, 2) and optics.bend("", Fraction(3), Fraction(1)) == 1
    assert optics.height_words(Fraction(-3, 2)) == "-1 1/2" and optics.height_words(Fraction(1, 2)) == "1/2"


def test_a_ring_and_a_wall_stop_a_ray():
    level = {"slots": 6, "beam": [["3", "1/2"], ["0", "0"]], "stops": {}, "sensor": [-4, 4], "tray": {}}
    assert "wall" in optics.trace(level, [""] * 6)[3]
    level = {"slots": 6, "beam": [["3", "0"], ["0", "0"]], "stops": {"2": [-1, 1]}, "sensor": [-4, 4], "tray": {}}
    assert "ring" in optics.trace(level, [""] * 6)[3]


def test_every_tube_is_possible_with_exactly_the_claimed_lenses():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = optics.solutions(level)
            assert level["answer"] in found and 1 <= len(found) <= 4, level["id"]
            assert min(optics.used(s) for s in found) == level["par"] == optics.used(level["answer"]) >= 2, level["id"]
            assert not rules.solved(level, rules.start(level)) and level["slots"] <= 6, level["id"]
            total += 1
    assert total == 20


def test_the_tray_runs_out_and_lifting_gives_back():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "place", "slot": 0, "lens": "g"})
    assert rules.move(level, one, {"do": "place", "slot": 1, "lens": "g"})[0] is None
    assert rules.move(level, one, {"do": "lift", "slot": 0})[0] == work
    for bad in ({"do": "place", "slot": 9, "lens": "g"}, {"do": "place", "slot": 0, "lens": "z"}, {"do": "place", "slot": 0, "lens": ["g"]},
                {"do": "lift", "slot": 1}, {"do": "lift", "slot": True}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"slots": ["g", "g", "", "", "", ""]}) is None
