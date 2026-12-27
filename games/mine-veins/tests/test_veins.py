"""Vein Survey's own rules: the uniqueness solver, the stored faces, marking, filling a line and the suggestions."""

import levels
import rules
import veins


def test_solver_counts_every_layout():
    assert veins.solutions(2, [1], [1, 0], [1, 0], limit=10) == [{(0, 0)}]
    open_face = veins.solutions(3, [1, 1], [1, 0, 1], [1, 0, 1], limit=10)
    assert len(open_face) == 2, "two diagonals fit, so the solver must report both"
    assert veins.solutions(3, [1, 1], [1, 1, 0], [1, 1, 0]) == [], "veins may not touch at a corner"


def test_every_face_has_exactly_one_layout():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = veins.solutions(len(level["r"]), level["veins"], level["r"], level["c"], level["given"])
            assert found == [rules._ore(level)], level["id"]


def test_marking_lines_and_surveyed_squares():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    r, c, _ = level["given"][0]
    assert rules.move(level, work, {"do": "set", "r": r, "c": c, "to": 2})[0] is None
    empty = level["r"].index(0)
    filled, _ = rules.move(level, work, {"do": "line", "axis": "r", "i": empty})
    assert set(filled["cells"][empty]) == {rules.ROCK}
    assert work == rules.start(level), "a move never changes the old board"
    free = next(i for i, n in enumerate(level["r"]) if n == 2)
    assert rules.move(level, work, {"do": "line", "axis": "r", "i": free})[0] is None
    once, _ = rules.move(level, work, {"do": "set", "r": empty, "c": 0, "to": 1})
    again, _ = rules.move(level, once, {"do": "set", "r": empty, "c": 0, "to": 1})
    assert once["cells"][empty][0] == 1 and again == work


def test_the_suggestions_alone_find_a_whole_face():
    for level in (rules.CHAPTERS[1]["levels"][1], rules.CHAPTERS[5]["levels"][4]):
        work = rules.start(level)
        for _ in range(80):
            if rules.solved(level, work):
                break
            r, c = rules.hint(level, work)["marks"]["cells"][0]
            to = rules.ORE if (r, c) in rules._ore(level) else rules.ROCK
            work = rules.move(level, work, {"do": "set", "r": r, "c": c, "to": to})[0]
        assert rules.solved(level, work), level["id"]


def test_a_wrong_mark_is_named():
    level = rules.CHAPTERS[2]["levels"][0]
    work = rules.start(level)
    given = {(r, c) for r, c, _ in level["given"]}
    cell = next((r, c) for r in range(6) for c in range(6) if (r, c) not in rules._ore(level) and (r, c) not in given)
    work = rules.move(level, work, {"do": "set", "r": cell[0], "c": cell[1], "to": 1})[0]
    assert "wrong" in rules.hint(level, work)["hint"]
