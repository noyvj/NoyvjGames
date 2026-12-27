"""Taste Pot's own rules: readings, blends, spoon limits, and a proof that every pot's answer is the one thriftiest recipe."""

import itertools

import levels
import rules


def all_recipes(level):
    out = []
    for spoons in itertools.product(range(level["max_each"] + 1), repeat=len(level["items"])):
        if rules.solved(level, {"spoons": list(spoons)}):
            out.append(list(spoons))
    return sorted(out, key=sum)


def test_every_pot_has_one_thriftiest_recipe_and_it_is_the_answer():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = all_recipes(level)
            assert found[0] == level["answer"], level["id"]
            assert len(found) == 1 or sum(found[1]) > sum(found[0]), level["id"]
            total += 1
    assert total == 20


def test_later_pots_need_their_blends():
    for chapter in levels.CHAPTERS[2:]:
        for level in chapter["levels"]:
            spoons = level["answer"]
            assert any(spoons[a] and spoons[b] for a, b, _ in level["pairs"]), level["id"]


def test_adding_taking_setting_and_the_limits():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "add", "item": 0})
    assert one["spoons"][0] == 1 and work["spoons"][0] == 0
    assert rules.readings(level, one["spoons"]) == level["items"][0]["effect"]
    assert rules.move(level, one, {"do": "take", "item": 0})[0] == work
    assert rules.move(level, one, {"do": "set", "item": 0, "amount": 4})[0]["spoons"][0] == 4
    for bad in ({"do": "take", "item": 0}, {"do": "add", "item": 9}, {"do": "add", "item": True}, {"do": "set", "item": 0, "amount": 5},
                {"do": "set", "item": 0, "amount": -1}, {"do": "set", "item": 0, "amount": "2"}, {"do": "stir", "item": 0}):
        assert rules.move(level, work, bad)[0] is None, bad
    full = {"spoons": [level["max_each"], level["max_each"], 0]}
    assert sum(full["spoons"]) > level["pot"] or rules.move(level, full, {"do": "set", "item": 2, "amount": level["pot"] - 7})[0] is None
    assert rules.clean(level, {"spoons": [9, 0, 0]}) is None
    assert rules.clean(level, {"spoons": [0]}) is None
