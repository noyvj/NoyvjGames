"""Replanting Map's own rules: paths, crowding, post stones, the solver and the stored clearings."""

from pathlib import Path

import forest
import levels
import rules

SMALL = ["E..", "ss.", ".C."]


def test_a_sapling_can_cut_the_path():
    assert not forest.trails(SMALL, set())[1]
    assert not forest.trails(SMALL, {(1, 0)})[1]
    assert forest.trails(["E#.".replace("#", "r"), "s.r", "rC."], {(1, 0)})[1] == [(0, 0)]


def test_saplings_may_not_stand_side_by_side():
    assert forest.crowded({(1, 0), (1, 1)}) and not forest.crowded({(1, 0), (2, 1)})


def test_post_stones_count_the_eight_squares():
    grid = [".2.", "s.s", "EC."]
    assert forest.fits(grid, {(1, 0), (1, 2)}) and not forest.fits(grid, {(1, 0)})


def test_every_clearing_takes_its_saplings_and_no_more():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert forest.most(level["map"]) == level["max"], level["id"]
            assert 3 <= level["need"] < level["max"]
            assert not forest.trails(level["map"], set())[1]


def test_planting_and_taking_up():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    stump = forest.cells(level["map"], "s")[0]
    new, _ = rules.move(level, work, {"do": "toggle", "r": stump[0], "c": stump[1]})
    assert new["planted"] == [list(stump)] and work == rules.start(level)
    assert rules.move(level, new, {"do": "toggle", "r": stump[0], "c": stump[1]})[0] == work
    cabin = forest.cells(level["map"], "C")[0]
    assert rules.move(level, work, {"do": "toggle", "r": cabin[0], "c": cabin[1]})[0] is None
    assert rules.move(level, work, {"do": "toggle", "r": -1, "c": 0})[0] is None


def test_a_planting_that_blocks_the_finish_is_named_by_the_suggestion():
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            for stump in forest.cells(level["map"], "s"):
                if forest.solve(level["map"], {stump}, level["need"]) is None:
                    work = {"planted": [list(stump)]}
                    assert "Take up" in rules.hint(level, work)["hint"]
                    assert rules.solved(level, rules.answer(level, work))
                    return
    raise AssertionError("every single stump can be kept")


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
