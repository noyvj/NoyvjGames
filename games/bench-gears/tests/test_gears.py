"""Gear Train's own rules: speed, direction, pitch, and that the stored train really is a shortest one."""

from fractions import Fraction

import levels
import train as gears

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_twenty_drives_each_with_a_shortest_train_proved_by_trying_every_train():
    assert len(ALL) == 20
    for level in ALL:
        assert gears.works(level, level["solution"]), level["id"]
        assert not gears.works(level, []), level["id"]
        assert len(gears.solve(level)) == len(level["solution"]), level["id"]


def test_speed_and_direction():
    level = {"driver": 24, "output": 8, "pitch": ["fine", "fine"], "wheels": [{"teeth": [20], "pitch": ["fine"]}, {"teeth": [12, 36], "pitch": ["fine", "coarse"]}]}
    assert gears.ratio(level, []) == 3 and not gears.same_way([])
    assert gears.ratio(level, [[0, 0]]) == 3 and gears.same_way([[0, 0]])
    assert gears.ratio(level, [[1, 0]]) == Fraction(24, 12) * Fraction(36, 8)
    assert gears.ratio(level, [[1, 1]]) == Fraction(24, 36) * Fraction(12, 8)
    assert not gears.fits(level, [[1, 0]]) and not gears.fits(level, [[1, 1]])


def test_wheels_cannot_be_used_twice_or_past_the_axles(kit):
    game, rules, _ = kit
    level = game.workshop.levels[0]
    board = rules.start(level)
    board, _ = rules.move(level, board, {"do": "add", "wheel": 0})
    assert rules.move(level, board, {"do": "add", "wheel": 0})[0] is None
    board, _ = rules.move(level, board, {"do": "add", "wheel": 1})
    assert rules.move(level, board, {"do": "add", "wheel": 2})[0] is None
    for request in ({"do": "flip", "at": 9}, {"do": "remove", "at": "0"}, {"do": "add", "wheel": True}, {"do": "spin"}):
        assert rules.move(level, board, request)[0] is None
