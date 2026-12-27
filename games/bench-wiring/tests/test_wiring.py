"""Wiring Diagram's own rules: nets, screws, crossings, and that the stored wiring really uses the least wire."""

import levels
import wiring

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_twenty_boards_each_with_a_proved_least_wire_wiring():
    assert len(ALL) == 20
    for level in ALL:
        where = wiring.positions(level)
        assert len(set(where.values())) == len(where) and all(0 <= r < level["h"] and 0 <= c < level["w"] for r, c in where.values()), level["id"]
        assert wiring.matches(level, level["solution"]), level["id"]
        assert not wiring.matches(level, level["tangle"]), level["id"]
        assert wiring.total(where, wiring.shortest(level)) == wiring.total(where, level["solution"]), level["id"]
        for wires in (level["solution"], level["tangle"]):
            have = []
            for a, b in wires:
                assert wiring.can_add(level, have, a, b) is None, (level["id"], a, b)
                have.append(wiring.key(a, b))


def test_crossing_and_touching():
    assert wiring.cross((0, 0), (2, 2), (0, 2), (2, 0))
    assert wiring.cross((0, 0), (0, 2), (0, 1), (0, 3))
    assert wiring.cross((0, 0), (0, 2), (0, 1), (1, 1))
    assert not wiring.cross((0, 0), (0, 1), (0, 1), (1, 1))
    assert not wiring.cross((0, 0), (0, 1), (1, 0), (1, 1))


def test_screws_hold_two_and_cutting(kit):
    game, rules, _ = kit
    level = game.workshop.levels[0]
    pins = sorted(wiring.positions(level))
    board = {"wires": []}
    board, _ = rules.move(level, board, {"do": "wire", "a": pins[0], "b": pins[1]})
    board, _ = rules.move(level, board, {"do": "wire", "a": pins[2], "b": pins[0]})
    assert rules.move(level, board, {"do": "wire", "a": pins[0], "b": pins[3]})[0] is None
    assert rules.move(level, board, {"do": "wire", "a": pins[1], "b": pins[0]})[0] is None
    assert rules.move(level, board, {"do": "cut", "a": pins[1], "b": pins[0]})[0]["wires"] == [sorted([pins[0], pins[2]])]
    for request in ({"do": "cut", "a": pins[3], "b": pins[4]}, {"do": "wire", "a": pins[0], "b": "zz"}, {"do": "wire", "a": [], "b": pins[0]}, {"do": "solder"}):
        assert rules.move(level, board, request)[0] is None
