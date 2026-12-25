"""Planet 4: the number language (five steps to a place, smallest place first)."""

import pytest

from deduce_tally import LETTERS, Reading, consistent_readings, determinate, disagreements, evaluate
from tally import BASE, DIGITS, WALL_TILES, number_of, react, spell
from tally_scenes import tally_scenes

SCENES = tally_scenes()
TRUE = Reading(BASE, "small_first", tuple((c, DIGITS[c]) for c in LETTERS))


def test_every_number_on_the_wall_can_be_spelled_and_read_back():
    for n in range(WALL_TILES):
        assert number_of(spell(n)) == n
        assert react(spell(n), 7).wall == n                # the wall shows the number, it does not add
    assert spell(23) == "ec" and spell(5) == "bd"
    with pytest.raises(ValueError):
        spell(25)


@pytest.mark.parametrize("token,reason", [("", "silence"), ("z", "not_a_number"), ("0", "not_a_number"),
                                          ("aaa", "too_long")])
def test_what_the_wall_cannot_show_is_answered_in_world(token, reason):
    r = react(token, 9)
    assert not r.understood and r.reason == reason and r.text and r.wall == 9


def test_scenes_come_from_the_real_world_and_the_true_reading_fits_them():
    for a, b in zip(SCENES, SCENES[1:]):
        assert b.before == a.after
    assert all(evaluate(TRUE, s.token) == s.after for s in SCENES)
    assert TRUE in consistent_readings(SCENES)


def test_the_curriculum_settles_the_language_and_no_shorter_prefix_does():
    assert determinate(SCENES), disagreements(SCENES)
    for k in range(1, len(SCENES)):
        assert not determinate(SCENES[:k]), k


def test_the_other_orders_and_bases_are_ruled_out():
    readings = consistent_readings(SCENES)
    assert {r.order for r in readings} == {"small_first"}       # not planet 1's biggest-first, not just adding up
    assert {r.base for r in readings} == {BASE}
    assert {r.values for r in readings} == {TRUE.values}
