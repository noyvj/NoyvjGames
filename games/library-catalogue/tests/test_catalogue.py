"""Catalogue Sort's own rules: what each clue means, shelving, and that every shelf has exactly one answer with no record to spare."""

import levels
import rules
import shelf

BOOKS = [{"title": "A", "author": "x", "colour": "red", "subject": "bees"}, {"title": "B", "author": "y", "colour": "red", "subject": "owls"},
         {"title": "C", "author": "x", "colour": "blue", "subject": "salt"}]


def test_each_clue_kind_means_what_its_words_say():
    order = [0, 1, 2]
    red, blue, bees, owls, x = ["colour", "red"], ["colour", "blue"], ["subject", "bees"], ["subject", "owls"], ["author", "x"]
    true = [["at", bees, 0], ["end", bees], ["not_end", owls], ["together", red], ["left", red, blue], ["beside", owls, blue],
            ["apart", bees, blue], ["gap", bees, blue], ["just_left", bees, owls]]
    false = [["at", bees, 1], ["end", owls], ["not_end", bees], ["together", x], ["left", blue, red], ["beside", bees, blue],
             ["apart", owls, blue], ["gap", bees, owls], ["just_left", owls, bees]]
    assert all(shelf.holds(BOOKS, order, c) for c in true)
    assert not any(shelf.holds(BOOKS, order, c) for c in false)
    assert set(shelf.KINDS) == {c[0] for c in true}
    assert all(shelf.words(c).endswith(".") for c in true)


def test_a_record_state_is_exact_for_a_partial_shelf():
    assert shelf.state(BOOKS, [None] * 3, ["together", ["colour", "red"]]) == "open"
    assert shelf.state(BOOKS, [0, 2, None], ["together", ["colour", "red"]]) == "broken"
    assert shelf.state(BOOKS, [2, None, None], ["left", ["colour", "blue"], ["colour", "red"]]) == "holds"


def test_every_shelf_has_exactly_one_answer_and_no_spare_record():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            books, clues = level["books"], level["clues"]
            assert shelf.solutions(books, clues, limit=3) == [level["answer"]], level["id"]
            assert len({(b["title"]) for b in books}) == len(books), level["id"]
            for i in range(len(clues)):
                assert len(shelf.solutions(books, clues[:i] + clues[i + 1:])) > 1, (level["id"], i)
            total += 1
    assert total == 20


def test_shelving_swapping_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "shelve", "book": 2, "slot": 0})
    assert one["shelf"][0] == 2 and work == rules.start(level)
    two, _ = rules.move(level, one, {"do": "shelve", "book": 1, "slot": 1})
    swapped, _ = rules.move(level, two, {"do": "shelve", "book": 2, "slot": 1})
    assert swapped["shelf"][:2] == [1, 2]
    for bad in ({"do": "shelve", "book": 2, "slot": 0}, {"do": "shelve", "book": 9, "slot": 0}, {"do": "shelve", "book": 0, "slot": True},
                {"do": "lift", "slot": 3}, {"do": "throw", "slot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"shelf": [0, 0, None, None]}) is None
