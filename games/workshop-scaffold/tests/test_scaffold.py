"""Scaffold Climb's own rules: how pieces reach, what blocks them and the generated sites."""

import climbing
import levels
import rules

SITE = ["..G.", "....", "o.#.", "....", "S..."]
LEVEL = {"id": "t", "site": SITE, "stock": {"L2": 2, "P2": 2, "S": 2}}


def test_each_piece_reaches_where_it_should():
    assert climbing.cells_of((4, 0), "L3", "up") == [(3, 0), (2, 0), (1, 0)]
    assert climbing.cells_of((4, 0), "P2", "right") == [(4, 1), (4, 2)]
    assert climbing.cells_of((4, 2), "S", "left") == [(3, 1)]


def test_walls_the_edge_and_a_sagging_run_are_refused():
    assert climbing.walk(SITE, [("L2", "up")])[1] == (2, 0)
    assert climbing.walk(SITE, [("L2", "up"), ("P2", "right")]) is None, "the wall is in the way"
    assert climbing.walk(SITE, [("P2", "left")]) is None, "off the site"
    assert climbing.walk(SITE, [("P2", "right"), ("P2", "left")]) is None, "two planks in a row"


def test_the_lantern_and_the_gap_are_both_needed():
    found = climbing.finishes(LEVEL, [])
    assert found
    for path in found:
        covered, end = climbing.walk(SITE, path)
        assert end == (0, 2) and (2, 0) in covered


def test_every_roof_can_be_reached_and_offers_a_choice():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            ways = climbing.finishes(level, [], limit=30)
            assert 1 <= len(ways) < 30, level["id"]
            assert all(climbing.reached(level["site"], w) for w in ways), level["id"]


def test_a_dead_end_is_named_and_the_back_move_works():
    level = rules.CHAPTERS[1]["levels"][0]
    dead = None

    def climb(path):
        nonlocal dead
        if dead or climbing.reached(level["site"], path):
            return
        if not climbing.finishes(level, path, limit=1):
            dead = list(path)
            return
        for piece, direction, _ in climbing.next_moves(level, path):
            climb(path + [(piece, direction)])

    climb([])
    assert dead
    work = {"path": [list(s) for s in dead]}
    assert rules.clean(level, work) == work
    assert "Take back" in rules.hint(level, work)["hint"]
    less, _ = rules.move(level, work, {"do": "back"})
    assert len(less["path"]) == len(dead) - 1
    assert rules.solved(level, rules.answer(level, work))
