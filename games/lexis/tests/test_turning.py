"""Planet 5: a shape means one thing in front and another behind."""

import pytest

from deduce_turning import MEANINGS, Reading, consistent_readings, determinate, disagreements
from turning import BEHIND, FRONT, SHAPES, Store, all_signs, react
from turning_scenes import turning_scenes

SCENES = turning_scenes()
TRUE = Reading(tuple(FRONT[c] for c in SHAPES), tuple(BEHIND[c] for c in SHAPES))


def test_front_names_the_thing_and_behind_says_what_happens():
    s = react("rr e", Store()).store                        # e is three
    assert s.count("water") == 3
    assert react("rs d", s).store.count("water") == 2
    assert react("rv c", s).store.count("water") == 4       # set, not added
    assert react("sr ec", s).store.count("grain") == 23
    assert react("rv b", s).store.items == ()               # set to nothing removes the row


def test_counts_stay_between_none_and_twenty_four():
    s = react("vr cc", Store()).store
    assert react("vr cc", s).store.count("fire") == 24
    assert react("vs cc", react("vr e", Store()).store).store.items == ()


@pytest.mark.parametrize("message,reason", [
    ("", "silence"), ("r e", "shape"), ("kk e", "shape"), ("rr", "needs_number"),
    ("rr zz", "bad_number"), ("rr e d", "bad_number"), ("rr eee", "bad_number"),
])
def test_what_the_language_cannot_say_gets_an_in_world_answer(message, reason):
    r = react(message, Store())
    assert not r.understood and r.reason == reason and r.text and r.store == Store()


def test_scenes_come_from_the_real_world_and_the_true_reading_fits_them():
    for a, b in zip(SCENES, SCENES[1:]):
        assert b.before == a.after
    assert TRUE in consistent_readings(SCENES)
    assert len(MEANINGS) == 6


def test_the_curriculum_settles_the_language_and_no_shorter_prefix_does():
    assert determinate(SCENES), disagreements(SCENES)
    for k in range(1, len(SCENES)):
        assert not determinate(SCENES[:k]), k
    assert consistent_readings(SCENES) == [TRUE]             # "one meaning in both places" is ruled out


def test_some_signs_are_never_shown_yet_settled():
    shown = {s.message.split()[0] for s in SCENES}
    assert set(all_signs()) - shown == {"rv", "ss", "vs", "vv"}
