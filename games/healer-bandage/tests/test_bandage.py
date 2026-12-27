"""Neat Wrap's own rules: the path, splints, joints, knots and the tuck, and a proof that every answer is a wrap with the fewest turns."""


import levels
import rules
import wrap


def test_every_shape_has_a_whole_wrap_and_its_answer_has_the_fewest_turns():
    total = 0
    for chapter in levels.CHAPTERS:
        for limb in chapter["levels"]:
            found = wrap.solutions(limb)
            assert limb["answer"] in found and len(found) <= 8, limb["id"]
            assert limb["par"] == wrap.turns(limb["answer"]) == min(wrap.turns(p) for p in found), limb["id"]
            assert rules.solved(limb, {"path": limb["answer"]})
            total += 1
    assert total == 20


def brute(limb):
    near = wrap.neighbours(limb)
    out = []

    def walk(path):
        if len(path) == len(limb["cells"]):
            if wrap.whole(limb, path):
                out.append(list(path))
            return
        for t in near[path[-1]]:
            if t not in path:
                walk(path + [t])

    walk([limb["start"]])
    return sorted(out)


def test_the_search_agrees_with_trying_everything():
    for chapter in levels.CHAPTERS:
        for limb in chapter["levels"][:3]:
            assert sorted(wrap.solutions(limb)) == brute(limb), limb["id"]


def test_wrapping_unwinding_and_the_rules():
    limb = {"rows": 2, "cols": 3, "cells": [0, 1, 2, 3, 4, 5], "start": 0, "end": 3, "straight": [1], "turn": [2], "knots": [1, 5]}
    good = [0, 1, 2, 5, 4, 3]
    assert wrap.whole(limb, good) and wrap.turns(good) == 2
    assert "splint" in wrap.breaks(limb, [0, 1, 4])[0] and "joint" not in str(wrap.breaks(limb, good))
    assert "knots" in wrap.breaks(limb, [0, 3, 4, 5])[-1] or "knots" in str(wrap.breaks(limb, [0, 3, 4, 5]))
    assert "tuck" in str(wrap.breaks(limb, [0, 3]))
    work = rules.start(limb)
    one = rules.move(limb, work, {"do": "tap", "cell": 1})[0]
    two = rules.move(limb, one, {"do": "tap", "cell": 2})[0]
    assert work == {"path": [0]} and rules.move(limb, two, {"do": "tap", "cell": 0})[0] == work
    for bad in ({"do": "tap", "cell": 5}, {"do": "tap", "cell": 99}, {"do": "tap", "cell": True}, {"do": "tap"}, {"do": "tie", "cell": 1}):
        assert rules.move(limb, two if bad["do"] != "tap" or bad.get("cell") != 5 else work, bad)[0] is None, bad
    assert rules.move(limb, two, {"do": "tap", "cell": 2})[0] is None
    assert rules.clean(limb, {"path": [1]}) is None and rules.clean(limb, {"path": [0, 5]}) is None and rules.clean(limb, {"path": [0, 1, 0]}) is None


def test_the_suggestion_keeps_any_fewest_turn_wrap_and_not_only_the_stored_one():
    seen = 0
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            for other in wrap.solutions(level):
                if wrap.turns(other) != level["par"] or other == level["answer"]:
                    continue
                seen += 1
                half = {"path": other[:len(other) // 2 + 2]}
                told = rules.hint(level, half)
                assert "unwind" not in told["hint"], (level["id"], told["hint"])
                assert rules.answer(level, half)["path"][:len(half["path"])] == half["path"]
    assert seen, "no level has a second best wrap, so this proves nothing"


def test_the_suggestion_counts_one_square_in_the_singular():
    level = rules.CHAPTERS[0]["levels"][0]
    assert rules.hint(level, rules.start(level))["hint"].startswith("Your first square follows a best wrap.")
