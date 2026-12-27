"""Pantry Fit's own rules: fitting, cool and smell rules, stretch, and a proof that every larder's answer has the least stretch."""

import itertools

import levels
import pack
import rules


def test_every_larder_packs_and_its_answer_is_the_least_stretch():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert rules.solved(level, {"at": level["answer"]}), level["id"]
            assert pack.best(level)[0] == pack.stretch(level, level["answer"]), level["id"]
            assert level["limit"] >= rules.par(level), level["id"]
            total += 1
    assert total == 20


def brute(level):
    spots = range(level["rows"] * level["cols"])
    best = None
    for at in itertools.product(spots, repeat=len(level["items"])):
        work = rules.clean(level, {"at": list(at)})
        if work and not pack.breaks(level, work["at"]):
            best = min(best, pack.stretch(level, work["at"])) if best is not None else pack.stretch(level, work["at"])
    return best


def test_the_search_agrees_with_trying_everything():
    level = {"rows": 3, "cols": 2, "reach": [2, 0, 1], "cool": [2], "items": [
        {"name": "a", "w": 1, "h": 1, "uses": 5, "tag": "strong"}, {"name": "b", "w": 2, "h": 1, "uses": 9, "tag": "mild"},
        {"name": "c", "w": 1, "h": 1, "uses": 7, "tag": "cool"}]}
    assert pack.best(level)[0] == brute(level)


def test_placing_lifting_and_rules():
    level = rules.CHAPTERS[2]["levels"][0]
    work = rules.start(level)
    cold = next(i for i, x in enumerate(level["items"]) if x["tag"] == "cool")
    stored, message = rules.move(level, work, {"do": "place", "item": cold, "spot": 0})
    assert stored and "cool shelf" in message and pack.breaks(level, stored["at"]) and work == rules.start(level)
    assert rules.move(level, stored, {"do": "lift", "item": cold})[0] == work
    other = (cold + 1) % len(level["items"])
    assert rules.move(level, stored, {"do": "place", "item": other, "spot": 0})[0] is None
    for bad in ({"do": "place", "item": 99, "spot": 0}, {"do": "place", "item": 0, "spot": 99}, {"do": "place", "item": 0, "spot": True},
                {"do": "lift", "item": 0}, {"do": "drop", "item": 0, "spot": 0}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"at": [0] * len(level["items"])}) is None
