"""Three Tellings' own rules: each habit, moving cards, and a proof that every story has one order and needs every teller."""

import levels
import rules
import telling


def test_every_story_has_one_order_and_needs_every_teller():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            truth = list(range(len(level["events"])))
            assert telling.solutions(level, limit=3) == [truth], level["id"]
            for teller in level["tellers"]:
                if teller["habit"] != "maybe":
                    rest = [t for t in level["tellers"] if t is not teller]
                    assert len(telling.solutions(level, rest)) == 2, (level["id"], teller["name"])
            assert sorted(level["start"]) == truth and not telling.consistent(level, level["start"])
            assert len(set(level["events"])) == len(level["events"])
            total += 1
    assert total == 20


def test_each_habit():
    cases = {"true": ([0, 2, 4], [0, 4, 2]), "run": ([1, 2, 3], [1, 2, 4]), "back": ([4, 2, 0], [0, 2, 4]), "ending": ([5, 0, 2], [0, 2, 5]),
             "first": ([0, 5, 2], [2, 0, 5]), "swap": ([0, 3, 2, 4], [0, 2, 3, 4]), "stray": ([4, 0, 1, 2], [3, 2, 1, 0])}
    for habit, (good, bad) in cases.items():
        assert telling.fits(habit, good), habit
        assert not telling.fits(habit, bad), habit


def test_the_doubtful_pair_has_exactly_one_backwards_teller():
    level = {"events": ["a", "b", "c"], "tellers": [{"name": "A", "habit": "maybe", "told": [0, 1]}, {"name": "B", "habit": "maybe", "told": [2, 1]}]}
    assert telling.consistent(level, [0, 1, 2]) and not telling.consistent(level, [1, 0, 2])
    assert telling.habit_words(level, 0).startswith("or B tells it backwards")


def test_moving_cards_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    moved, _ = rules.move(level, work, {"do": "shift", "card": work["order"][0], "to": 2})
    assert moved["order"][2] == work["order"][0] and work == rules.start(level)
    for bad in ({"do": "shift", "card": 9, "to": 0}, {"do": "shift", "card": 0, "to": True}, {"do": "shift", "card": work["order"][1], "to": 1},
                {"do": "swap", "card": 0, "to": 1}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"order": [0, 0, 1, 2, 3]}) is None
