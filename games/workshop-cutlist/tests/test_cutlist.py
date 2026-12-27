"""Cut List's own rules: the packing search, the saw's bite, knots and the generated slips."""

import levels
import packing
import rules

LEVEL = {"id": "t", "yard": [[10], [8], [4, 5]], "order": [6, 4, 4], "kerf": 0}


def test_the_search_finds_the_least_timber_felled():
    cost, cuts = packing.best(LEVEL)
    assert cost == 17 and packing.remaining(LEVEL, cuts) == [], "6 from the 8, a 4 on each side of the knot"


def test_the_saw_takes_its_bite_between_neighbours_only():
    assert packing.used_length([4, 4], 1) == 9 and packing.used_length([4], 1) == 4
    tight = {"yard": [[9], [8]], "order": [4, 4], "kerf": 1}
    assert packing.fits(tight, [[4, 4], []]) and not packing.fits(tight, [[], [4, 4]])


def test_a_knot_splits_a_log():
    assert packing.segments(LEVEL) == [(0, 10), (1, 8), (2, 4), (2, 5)]
    assert not packing.fits(LEVEL, [[], [], [6], []])
    assert packing.felled(LEVEL, [[], [], [4], []]) == 9, "the whole knotted log is felled"


def test_an_order_that_cannot_be_finished_says_so():
    assert packing.best({"yard": [[5]], "order": [3, 3], "kerf": 0}) is None


def test_every_slip_can_be_cut_and_the_hurried_way_wastes_timber():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    from make_levels import first_fit
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = packing.best(level)
            assert found, level["id"]
            greedy = first_fit(level)
            assert greedy is None or greedy > found[0], level["id"]


def test_wasteful_cuts_are_named_and_can_be_put_right():
    level = rules.CHAPTERS[1]["levels"][0]
    work = rules.start(level)
    size = level["order"][0]
    for slot in range(len(work["cuts"])):
        trial, _ = rules.move(level, work, {"do": "cut", "size": size, "slot": slot})
        if trial and not rules._finish(level, trial["cuts"]):
            assert "Return" in rules.hint(level, trial)["hint"]
            break
    assert rules.solved(level, rules.answer(level, work))
    assert rules.move(level, work, {"do": "return", "size": size, "slot": 0})[0] is None
