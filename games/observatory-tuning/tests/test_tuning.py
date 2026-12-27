"""Two Needles' own rules: the knob sums, the click count, and that every station has exactly one knob setting."""

import math

import levels
import radio
import rules


def test_the_ring_and_the_lamps():
    assert radio.around(0, 11) == 1 and radio.around(2, 8) == 6
    assert [radio.lamps(n) for n in range(7)] == [0, 1, 1, 2, 2, 3, 4]


def test_every_station_has_exactly_one_setting_and_every_mix_can_be_undone():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            mix = level["mix"]
            assert math.gcd(abs(mix[0][0] * mix[1][1] - mix[0][1] * mix[1][0]), 12) == 1, level["id"]
            full = [[a, b] for a in range(12) for b in range(12) if radio.bars(level, [a, b]) == [6, 6]]
            assert full == [level["target"]], level["id"]
            assert level["par"] >= radio.shortest(level, level["start"]) + 4
            total += 1
    assert total == 20


def test_turning_goes_round_the_ring_and_counts_clicks():
    level = levels.CHAPTERS[0]["levels"][0]
    work = {"dials": [0, 11], "clicks": 0}
    one, _ = rules.move(level, work, {"do": "turn", "knob": 0, "by": -1})
    two, _ = rules.move(level, one, {"do": "turn", "knob": 1, "by": 1})
    assert two == {"dials": [11, 0], "clicks": 2} and work["clicks"] == 0
    for bad in ({"do": "turn", "knob": 2, "by": 1}, {"do": "turn", "knob": 0, "by": 2}, {"do": "turn", "knob": True, "by": 1}, {"do": "spin"}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"dials": [0, 12], "clicks": 1}) is None


def test_following_the_suggestions_stays_within_the_careful_count():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            work = rules.start(level)
            while not rules.solved(level, work):
                marks = rules.hint(level, work)["marks"]
                work, _ = rules.move(level, work, {"do": "turn", "knob": marks["knob"], "by": marks["by"]})
            assert rules.score(level, work) <= rules.par(level), level["id"]
