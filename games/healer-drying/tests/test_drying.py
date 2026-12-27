"""Drying Loft's own rules: shade, blocked air, strong smells, and a proof that every loft has a content arrangement (the answer)."""

import itertools

import levels
import loft
import rules


def test_every_loft_is_content_with_its_answer_and_has_few_arrangements():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"at": level["answer"]}), level["id"]
            found = loft.solutions(level, 5)
            assert level["answer"] in found and len(found) <= 4, level["id"]
            assert not rules.solved(level, rules.start(level))
            total += 1
    assert total == 20


def brute(level):
    spots = [s for s in range(level["rows"] * level["cols"]) if s not in level.get("beam", [])]
    return sorted(list(p) for p in itertools.permutations(spots, len(level["herbs"])) if loft.content(level, list(p)))


def test_the_search_agrees_with_trying_everything():
    for level in levels.CHAPTERS[0]["levels"] + levels.CHAPTERS[1]["levels"][:2]:
        assert sorted(loft.solutions(level, 99)) == brute(level), level["id"]


def test_shade_air_strong_smells_and_moves():
    herb = lambda shade, bulk, **more: dict({"name": "a", "shade": shade, "bulk": bulk, "light": [0, 9], "air": 0, "strong": False}, **more)
    level = {"rows": 2, "cols": 2, "window": [4, 3], "vent": [3, 0], "beam": [3], "herbs": [herb(2, 1), herb(1, 2, name="b")]}
    assert loft.light(level, [0, None], 1) == 2 and loft.light(level, [1, None], 0) == 4
    assert loft.air(level, [2, None], 0) == 2 and loft.air(level, [0, None], 2) == 3
    level["herbs"][0]["strong"] = level["herbs"][1]["strong"] = True
    assert "smells" in " ".join(loft.troubles(level, [0, 1], 0))
    work = rules.start(level)
    hung = rules.move(level, work, {"do": "place", "item": 0, "spot": 0})[0]
    assert hung == {"at": [0, None]} and work == rules.start(level)
    assert rules.move(level, hung, {"do": "lift", "item": 0})[0] == work
    for bad in ({"do": "place", "item": 1, "spot": 0}, {"do": "place", "item": 1, "spot": 3}, {"do": "place", "item": 9, "spot": 1},
                {"do": "place", "item": 1, "spot": True}, {"do": "lift", "item": 1}, {"do": "swing", "item": 0, "spot": 1}):
        assert rules.move(level, hung, bad)[0] is None, bad
    assert rules.clean(level, {"at": [0, 0]}) is None and rules.clean(level, {"at": [3, None]}) is None


def test_the_suggestion_keeps_a_content_arrangement_other_than_the_stored_one():
    seen = 0
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            for other in loft.solutions(level, cap=50):
                if other == level["answer"]:
                    continue
                seen += 1
                half = {"at": [other[0]] + other[1:-1] + [None]}
                agreeing = rules.answer(level, half)["at"]
                assert all(s is None or s == agreeing[i] for i, s in enumerate(half["at"])), (level["id"], other)
                told = rules.hint(level, half)["marks"]
                assert half["at"][told["item"]] != told["spot"]
    assert seen, "no loft has a second arrangement, so this proves nothing"


def test_the_how_to_text_says_strong_herbs_clash_above_and_below_too():
    level = {"rows": 2, "cols": 1, "window": [3, 3], "vent": [3], "herbs": [
        {"name": n, "light": [0, 3], "air": 0, "shade": 0, "bulk": 0, "strong": True} for n in ("a", "b")]}
    assert "smells too strong beside another strong herb" in loft.troubles(level, [0, 1], 0)
    assert any("above, below" in line for line in rules.ABOUT["how"])
