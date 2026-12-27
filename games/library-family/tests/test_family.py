"""Family Tree's own rules: kinship, names on places, and that every one of the thirty trees has exactly one filling with no spare record."""

import kin
import levels
import make_levels
import rules

# founder + partner; eldest child + partner, their only child; second child
TREE = make_levels.build((True, [(True, [(False, [])]), (False, [])]))


def test_kinship_is_what_the_words_say():
    assert TREE == [[None, None], [None, 0], [0, None], [None, 2], [2, None], [0, None]]
    yes = [("founder", 0), ("married_in", 1), ("married", 3, 2), ("child", 2, 1), ("child", 4, 3), ("sibling", 5, 2), ("older", 2, 5),
           ("grandchild", 4, 0), ("grandchild", 4, 1), ("pibling", 5, 4), ("childless", 5), ("children", 1, 2), ("children", 3, 1)]
    no = [("founder", 1), ("married_in", 2), ("married", 5, 3), ("child", 0, 2), ("sibling", 2, 3), ("older", 5, 2), ("cousin", 4, 5),
          ("pibling", 3, 4), ("childless", 3), ("children", 0, 1)]
    assert all(kin.relation(TREE, k, *args) for k, *args in yes)
    assert not any(kin.relation(TREE, k, *args) for k, *args in no)
    cousins = make_levels.build((True, [(True, [(False, [])]), (True, [(False, [])])]))
    assert kin.relation(cousins, "cousin", 4, 7) and not kin.relation(cousins, "sibling", 4, 7)
    assert kin.role(TREE, 4) == "only child of the eldest child"


def test_every_tree_has_exactly_one_filling_and_no_spare_record():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            tree, records = level["tree"], level["records"]
            assert kin.solutions(tree, records, limit=3) == [level["answer"]], level["id"]
            assert len(set(level["names"])) == len(tree) == len(level["answer"])
            for i in range(len(records)):
                assert len(kin.solutions(tree, records[:i] + records[i + 1:])) > 1, (level["id"], i)
            total += 1
    assert total == 30


def test_every_record_has_words_and_no_quest_shows_before_the_tree_is_whole():
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            for record in level["records"]:
                assert kin.words(record, level["names"]).endswith(".")
            assert rules.board(level, rules.start(level), {})["quest"] == ""
            assert rules.board(level, rules.answer(level, rules.start(level)), {})["quest"] == level["quest"]


def test_putting_swapping_lifting_and_refusals():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "put", "name": 1, "slot": 0})
    two, _ = rules.move(level, one, {"do": "put", "name": 2, "slot": 1})
    swapped, _ = rules.move(level, two, {"do": "put", "name": 1, "slot": 1})
    assert swapped["slots"][:2] == [2, 1] and work == rules.start(level)
    assert rules.move(level, one, {"do": "lift", "slot": 0})[0] == work
    for bad in ({"do": "put", "name": 1, "slot": 0}, {"do": "put", "name": 9, "slot": 0}, {"do": "put", "name": 0, "slot": True},
                {"do": "lift", "slot": 2}, {"do": "prune", "slot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"slots": [0, 0, None, None]}) is None
