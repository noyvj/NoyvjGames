"""Rivet Hold's own rules: the rigidity sums (checked against exact fractions) and a proof by trying every set that each answer is a smallest one."""

from fractions import Fraction
from itertools import combinations

import levels
import rules


def exact_rank(rows):
    rows = [[Fraction(v) for v in row] for row in rows]
    rank = 0
    for col in range(len(rows[0]) if rows else 0):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for i in range(rank + 1, len(rows)):
            if rows[i][col]:
                f = rows[i][col] / rows[rank][col]
                rows[i] = [a - f * b for a, b in zip(rows[i], rows[rank])]
        rank += 1
    return rank


def test_every_frame_holds_and_no_fewer_rivets_will_do():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"rivets": level["answer"]}), level["id"]
            assert exact_rank(rules.equations(level, level["answer"])) == 3 * len(level["plates"]), level["id"]
            assert rules.fewest(level, rules.par(level) - 1) is None, level["id"]
            assert rules.par(level) < level["limit"] <= rules.par(level) + 2, level["id"]
            assert all(len(rules.bodies(level, h)) >= 2 for h in level["holes"]), level["id"]
            total += 1
    assert total == 20


def test_the_sums_agree_with_exact_fractions():
    for level in [chapter["levels"][0] for chapter in levels.CHAPTERS[:3]]:
        for n in range(1, 4):
            for chosen in combinations(range(len(level["holes"])), n):
                assert len(rules.reduce_rows(rules.equations(level, chosen))) == exact_rank(rules.equations(level, chosen)), (level["id"], chosen)


def test_swinging_stiff_triangles_and_straight_lines():
    wall = [[0, 0, 6, 0]]
    one = {"walls": wall, "plates": [[1, 0, 1, 3]], "holes": [[1, 0], [1, 1]], "limit": 2, "answer": [0, 1]}
    assert rules.held(one, []) == [] and rules.held(one, [0]) == []
    one["plates"] = [[1, 0, 3, 3]]
    one["walls"] = [[0, 0, 6, 0]]
    one["holes"] = [[1, 0], [3, 0]]
    assert rules.held(one, [0, 1]) == [0]
    # two plates, each on one wall rivet and pinned to each other: a ring of three, stiff
    ring = {"walls": wall, "plates": [[1, 0, 3, 3], [3, 0, 5, 3]], "holes": [[1, 0], [5, 0], [3, 3], [3, 0]], "limit": 3, "answer": [0, 1, 2]}
    assert rules.held(ring, [0, 1, 2]) == [0, 1] and rules.held(ring, [0, 1]) == []
    # the same ring with all three rivets in one straight line wobbles
    line = dict(ring, walls=[[0, 0, 1, 0], [5, 0, 6, 0]], holes=[[1, 0], [5, 0], [3, 0]])
    assert rules.held(line, [0, 1, 2]) == []


def test_setting_and_knocking_out():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "rivet", "hole": 0})
    assert one == {"rivets": [0]} and "set" in message and work == {"rivets": []}
    assert rules.move(level, one, {"do": "rivet", "hole": 0})[0] == work
    full = {"rivets": list(range(level["limit"]))}
    assert "empty" in rules.move(level, full, {"do": "rivet", "hole": level["limit"]})[1]
    for bad in ({"do": "rivet", "hole": 99}, {"do": "rivet", "hole": True}, {"do": "weld", "hole": 0}, {}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"rivets": [1, 0]}) is None and rules.clean(level, {"rivets": [0, 0]}) is None
