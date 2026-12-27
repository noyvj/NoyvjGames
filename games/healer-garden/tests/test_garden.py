"""Stones and Stems' own rules: the memories, and a proof that every corner has exactly one arrangement with no memory left idle."""

import itertools

import levels
import plots
import rules


def test_every_corner_has_exactly_one_arrangement_and_needs_every_memory():
    total = 0
    for chapter in levels.CHAPTERS:
        for garden in chapter["levels"]:
            assert plots.solutions(garden) == [garden["answer"]], garden["id"]
            for i in range(len(garden["clues"])):
                rest = dict(garden, clues=garden["clues"][:i] + garden["clues"][i + 1:])
                assert len(plots.solutions(rest)) == 2, (garden["id"], i)
            assert rules.solved(garden, {"at": garden["answer"]})
            total += 1
    assert total == 20


def test_the_search_agrees_with_trying_everything():
    for garden in levels.CHAPTERS[0]["levels"]:
        brute = [list(p) for p in itertools.permutations(plots.free_squares(garden), len(garden["items"])) if plots.all_kept(garden, list(p))]
        assert brute == [garden["answer"]], garden["id"]


def test_setting_lifting_and_memories():
    garden = {"rows": 2, "cols": 3, "features": {"5": "pond"}, "people": [{"name": "Oren", "memory": "x"}],
              "items": [{"name": "Oren's stone", "kind": "stone"}, {"name": "Oren's fern", "kind": "plant"}], "clues": []}
    judge = lambda clue, at: plots.judge(garden, clue, at)
    assert judge({"t": "beside", "a": 0, "f": "pond"}, [4, None]) == "kept" and judge({"t": "steps", "a": 0, "f": "pond", "k": 3}, [0, None]) == "kept"
    assert judge({"t": "touches", "a": 0, "b": 1}, [0, None]) == "waiting" and judge({"t": "touches", "a": 0, "b": 1}, [0, 4]) == "broken"
    assert judge({"t": "far", "a": 0, "b": 1}, [0, 2]) == "kept" and judge({"t": "north", "a": 0, "b": 1}, [0, 4]) == "kept"
    assert judge({"t": "corner", "a": 0}, [1, None]) == "broken" and judge({"t": "west", "a": 0, "b": 1}, [1, 0]) == "broken"
    work = rules.start(garden)
    set_ = rules.move(garden, work, {"do": "place", "item": 0, "spot": 0})[0]
    assert work == {"at": [None, None]} and rules.move(garden, set_, {"do": "lift", "item": 0})[0] == work
    for bad in ({"do": "place", "item": 1, "spot": 0}, {"do": "place", "item": 1, "spot": 5}, {"do": "place", "item": 9, "spot": 1},
                {"do": "place", "item": 1, "spot": True}, {"do": "lift", "item": 1}, {"do": "dig", "item": 0}):
        assert rules.move(garden, set_, bad)[0] is None, bad
    assert rules.clean(garden, {"at": [5, None]}) is None and rules.clean(garden, {"at": [1, 1]}) is None
