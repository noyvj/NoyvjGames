"""Calibration Bench's own rules: linked knobs, the pins, and that the stored setting really is the fewest clicks."""

import knobs
import levels

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_twenty_instruments_each_with_a_proved_fewest_click_setting():
    assert len(ALL) == 20
    for level in ALL:
        start, goal = knobs.home(level), tuple(level["solution"])
        assert knobs.on_scale(level, start) and not knobs.matched(level, start), level["id"]
        assert knobs.matched(level, goal), level["id"]
        assert knobs.clicks(level, knobs.best(level)) == knobs.clicks(level, goal), level["id"]
        state = start
        for knob, by in knobs.route(level, start, goal):
            state = knobs.turned(level, state, knob, by)
            assert state is not None, level["id"]
        assert state == goal


def test_a_needle_never_leaves_the_dial():
    level = {"base": [11], "target": [12], "gauges": ["Heat"], "knobs": [{"home": 1, "cam": False, "table": [[-2], [0], [2]]}, {"home": 0, "cam": False, "table": [[0], [1]]}]}
    assert knobs.turned(level, (1, 0), 0, 1) is None
    assert knobs.turned(level, (1, 0), 0, -1) == (0, 0)
    assert knobs.turned(level, (1, 0), 1, 1) == (1, 1)
    assert knobs.turned(level, (1, 0), 1, -1) is None


def test_refused_clicks_say_why(kit):
    game, rules, _ = kit
    level = game.workshop.levels[0]
    board = rules.start(level)
    for request in ({"do": "turn", "knob": 9, "by": 1}, {"do": "turn", "knob": 0, "by": 3}, {"do": "turn", "knob": "0", "by": 1}, {"do": "twist"}):
        assert rules.move(level, board, request)[0] is None
