"""Floor Plan's own rules: what each need means, the search and the generated houses."""

import json

import levels
import plans
import rules

LEVEL = {"id": "t", "plan": ["..##", "####", "====", "####"], "windows": [[0, 2, "n"]],
         "rooms": [["Study", 2, 2, [["door"], ["light"]]], ["Pantry", 1, 2, [["door"], ["away", 0]]]], "wish": [1, "corner"]}


def test_each_need_means_what_it_says():
    study = ((0, 2), (0, 3), (1, 2), (1, 3))
    assert plans.has_door(LEVEL, study) and plans.has_light(LEVEL, study) and plans.in_corner(LEVEL, study)
    assert not plans.has_door(LEVEL, ((0, 2), (0, 3))) and not plans.has_light(LEVEL, ((3, 0), (3, 1)))
    assert plans.touching(study, ((1, 0), (1, 1))) and not plans.touching(study, ((3, 0), (3, 1)))
    assert plans.need_met(LEVEL, 1, ["away", 0], {1: ((1, 0), (1, 1))}) is None


def test_the_search_keeps_every_need_and_the_passage_clear():
    found = plans.solve(LEVEL, limit=50)
    assert found
    for answer in found:
        squares = [s for cells in answer.values() for s in cells]
        assert len(squares) == len(set(squares)) and all(plans.cell(LEVEL, *s) == "#" for s in squares)
        assert not plans.touching(answer[0], answer[1])


def test_every_stored_house_keeps_every_need_and_the_wish():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            work = rules.answer(level, rules.start(level))
            assert rules.solved(level, work) and rules.wish_met(level, work), level["id"]
            assert rules.clean(level, work) == work
            assert all(room[3] and room[3][0] == ["door"] for room in level["rooms"]), level["id"]
            assert len(level["rooms"]) >= 2 and len(rules.LETTERS) >= len(level["rooms"])


def test_every_house_can_be_built_and_more_than_one_way():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = plans.solve(level, wish=True)
            assert found, level["id"]
            assert len(plans.solve(level, limit=2)) == 2, level["id"]


def test_a_room_in_the_way_is_named_by_the_suggestion():
    level = rules.CHAPTERS[2]["levels"][0]
    for index in range(len(level["rooms"])):
        for r in range(len(level["plan"])):
            for c in range(len(level["plan"][0])):
                work, _ = rules.move(level, rules.start(level), {"do": "place", "room": index, "turned": 0, "r": r, "c": c})
                if work and not plans.solve(level, rules.laid(level, work)):
                    words = rules.hint(level, work)
                    assert words["hint"].startswith("Lift") and words["marks"]["room"] == index
                    assert rules.clean(level, json.loads(json.dumps(work))) == work
                    return
    raise AssertionError("no placement spoils this house")
