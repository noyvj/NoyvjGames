"""Feast Plan's own rules: likes, avoids, purse and variety, and a proof that every feast has a menu and the joy figure is the most there is."""

import levels
import rules
import table


def test_every_feast_has_a_menu_and_the_answer_is_as_joyful_as_any():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            found = table.menus(level)
            assert found and table.valid(level, level["answer"]), level["id"]
            assert table.joy(level, level["answer"]) == level["joy"] == table.joy(level, found[0]), level["id"]
            total += 1
    assert total == 20


def test_serving_removing_and_judging():
    level = {"need": 1, "purse": 3, "vary": True, "honoured": 0, "joy": 0, "answer": [0, 0],
             "guests": [{"name": "A", "likes": ["egg"], "avoids": ["fish"]}],
             "courses": [{"name": "Starter", "dishes": [{"name": "egg toast", "foods": ["egg"], "cost": 2}, {"name": "fish soup", "foods": ["fish"], "cost": 1}]},
                         {"name": "Main", "dishes": [{"name": "egg bake", "foods": ["egg"], "cost": 2}]}]}
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "serve", "course": 0, "dish": 1})
    assert one == {"menu": [1, None]} and "fish soup" in message and work == {"menu": [None, None]}
    assert [s for _, s in table.checks(level, one["menu"])][0] == "broken"
    both = {"menu": [0, 0]}
    states = dict((w, s) for w, s in table.checks(level, both["menu"]))
    assert states["The whole meal costs 3 coins or fewer."] == "broken" and states["No food in two courses running."] == "broken"
    assert table.pleased(level, both["menu"], 0) == 2 and table.joy(level, both["menu"]) == 2
    assert rules.move(level, one, {"do": "remove", "course": 0})[0] == work
    for bad in ({"do": "serve", "course": 0, "dish": 1}, {"do": "serve", "course": 5, "dish": 0}, {"do": "serve", "course": 0, "dish": True},
                {"do": "remove", "course": 1}, {"do": "cook", "course": 0, "dish": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"menu": [2, 0]}) is None and rules.clean(level, {"menu": [0]}) is None
