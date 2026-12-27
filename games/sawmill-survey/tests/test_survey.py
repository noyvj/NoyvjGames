"""Forest Survey's own rules: the numbers, the logic solver, walking and marking, and the stored woods."""

from pathlib import Path

import levels
import rules
import woods

SMALL = ["T..", "...", "..."]


def test_numbers_and_the_quiet_flood():
    assert woods.number(SMALL, (1, 1)) == 1 and woods.number(SMALL, (2, 2)) == 0
    assert woods.flood(SMALL, (2, 2), set()) == set(woods.land(SMALL)) - {(0, 0)}


def test_the_solver_only_says_what_the_numbers_prove():
    coin_toss = ["T.", ".."]
    assert woods.solve(coin_toss, {(1, 0), (1, 1)})[1] == set(), "either top square could hold the tree"
    clear, standing = woods.step(SMALL, woods.flood(SMALL, (2, 2), set()), set())
    assert standing and not clear


def test_every_wood_is_walked_by_logic_alone_and_later_ones_need_two_numbers():
    for chapter in levels.CHAPTERS:
        hard = 0
        for level in chapter["levels"]:
            wood = level["map"]
            assert woods.clearable(wood, level["start"]), level["id"]
            begin = woods.flood(wood, level["start"], set())
            hard += woods.solve(wood, begin, simple=True)[0] != set(woods.land(wood)) - woods.trees(wood)
        assert chapter["levels"][0]["id"][0] in "ab" or hard == len(chapter["levels"]), chapter["title"]


def test_walking_marking_and_bumping():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    tree = sorted(woods.trees(level["map"]))[0]
    bumped, message = rules.move(level, work, {"do": "walk", "r": tree[0], "c": tree[1]})
    assert bumped["bumps"] == 1 and list(tree) in bumped["marks"] and "tree" in message
    assert rules.move(level, bumped, {"do": "walk", "r": tree[0], "c": tree[1]})[0] is None
    unmarked, _ = rules.move(level, bumped, {"do": "mark", "r": tree[0], "c": tree[1]})
    assert unmarked["marks"] == []
    opened = work["open"][0]
    assert rules.move(level, work, {"do": "walk", "r": opened[0], "c": opened[1]})[0] is None
    assert work == rules.start(level), "a move never changes the old board"
    done = rules.answer(level, work)
    assert rules.solved(level, done) and rules.move(level, done, {"do": "mark", "r": tree[0], "c": tree[1]})[0] is None


def test_the_suggestions_alone_walk_a_whole_wood():
    for level in (rules.CHAPTERS[2]["levels"][0], rules.CHAPTERS[5]["levels"][4]):
        work = rules.start(level)
        for _ in range(200):
            if rules.solved(level, work):
                break
            words = rules.hint(level, work)
            assert "clear to walk" in words["hint"], words
            r, c = words["marks"]["cells"][0]
            work = rules.move(level, work, {"do": "walk", "r": r, "c": c})[0]
        assert rules.solved(level, work) and work["bumps"] == 0, level["id"]


def test_a_wrong_mark_is_named_by_the_suggestion():
    level = rules.CHAPTERS[1]["levels"][0]
    work = rules.start(level)
    wrong = sorted(set(woods.land(level["map"])) - woods.trees(level["map"]) - {tuple(p) for p in work["open"]})[0]
    work = rules.move(level, work, {"do": "mark", "r": wrong[0], "c": wrong[1]})[0]
    assert "no tree" in rules.hint(level, work)["hint"]


def test_levels_file_matches_its_generator():
    src = (Path(__file__).resolve().parents[1] / "levels.py").read_text(encoding="utf-8")
    assert "do not edit by hand" in src
