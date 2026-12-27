"""Blueprint Balance's own rules: the lever rule, the layouts and the plans themselves."""

from fractions import Fraction

import levels
import rules
import statics

LEVEL = {"id": "t", "posts": [(0, 10), (2, 10), (4, 10)], "stones": [(1, 6), (3, 4), (2, 5)], "stock": {2: 2, 4: 1}, "heavy": False}


def test_a_stone_is_shared_by_the_lever_rule_and_one_over_a_post_goes_to_it():
    carried, loose = statics.loads_on(LEVEL, ((0, 4),), ())
    assert carried[0] == Fraction(6 * 3, 4) + Fraction(4, 4) + Fraction(5, 2) and carried[2] == 0 and not loose
    carried, loose = statics.loads_on(LEVEL, ((0, 2), (2, 4)), ())
    assert (carried[0], carried[2], carried[4]) == (3, 10, 2), "the middle stone sits on the post"
    assert statics.loads_on(LEVEL, ((0, 2),), ())[1] == [(3, 4)]


def test_heavy_beams_add_their_length_and_nothing_is_created_or_lost():
    heavy = dict(LEVEL, heavy=True)
    for beams in (((0, 4),), ((0, 2), (2, 4))):
        carried, _ = statics.loads_on(heavy, beams, ())
        assert sum(carried.values()) == 15 + sum(b - a for a, b in beams)


def test_layouts_respect_the_stock_and_never_overlap():
    for beams in statics.layouts(LEVEL, ()):
        assert all(a >= b2 for (_, b2), (a, _) in zip(beams, beams[1:]))
        assert sum(1 for a, b in beams if b - a == 4) <= 1


def test_every_plan_has_an_answer_and_a_real_choice():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = statics.solutions(level)
            assert 2 <= len(found) <= 4, level["id"]
            peaks = [statics.peak(level, *f) for f in found]
            assert peaks == sorted(peaks) and len(set(peaks)) >= 2 and peaks[-1] <= 1, level["id"]
            assert not statics.stands(level, (), ())


def test_a_beam_that_overloads_is_named_and_a_less_sturdy_answer_does_not_count_as_best():
    level = rules.CHAPTERS[0]["levels"][0]
    worst = statics.solutions(level)[-1]
    work = {"beams": sorted(list(b) for b in worst[0]), "props": []}
    assert rules.solved(level, work) and rules.score(level, work) > rules.par(level)
    words = rules.hint(level, rules.start(level))
    assert words["marks"]["cols"] and words["answer"].startswith("Lay beams")


def test_props_go_up_only_on_footings_and_take_their_beams_down_with_them():
    level = rules.CHAPTERS[3]["levels"][0]
    footing = level["footings"][0][0]
    work, _ = rules.move(level, rules.start(level), {"do": "prop", "x": footing})
    assert work["props"] == [footing]
    assert rules.move(level, work, {"do": "prop", "x": 99})[0] is None
    lengths = {int(k) for k in level["stock"]}
    standing = sorted(statics.post_limits(level, work["props"]))
    other = next((x for x in standing if abs(x - footing) in lengths), None)
    if other is not None:
        work, _ = rules.move(level, work, {"do": "lay", "a": footing, "b": other})
        assert work["beams"]
    down, _ = rules.move(level, work, {"do": "prop", "x": footing})
    assert down == rules.start(level)
