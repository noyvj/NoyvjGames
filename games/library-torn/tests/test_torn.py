"""Torn Page's own rules: scraps, tears, laying them, and that every page fits and reads in exactly one way."""

import levels
import make_levels
import page
import rules


def test_every_page_reads_in_exactly_one_way():
    vocabulary = make_levels.vocabulary()
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert page.readings(level, vocabulary) == [page.answer(level)], level["id"]
            assert sorted(level["home"]) == list(range(level["rows"] * level["cols"]))
            shapes = [(tuple(p["text"]), tuple(p["edges"])) for p in page.pieces(level)]
            assert len(set(shapes)) == len(shapes), "two scraps look the same: %s" % level["id"]
            total += 1
    assert total == 20


def test_the_text_is_the_one_in_the_generator_and_lines_are_even():
    written = {lid: text for chapter in make_levels.CHAPTERS for lid, _, _, text in chapter[6]}
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert " ".join(" ".join(level["text"]).split()) == written[level["id"]]
            assert len({len(line) for line in level["text"]}) == 1


def test_the_later_chapters_need_the_words_as_well_as_the_edges():
    for chapter in levels.CHAPTERS[1:]:
        for level in chapter["levels"]:
            assert len(page.fits(level)) >= 2, level["id"]


def test_laying_lifting_and_broken_joins():
    level = rules.CHAPTERS[1]["levels"][0]
    goal = page.answer(level)
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "place", "piece": goal[0], "spot": 0})
    assert one["spots"][0] == goal[0] and "does not meet" not in message and work == rules.start(level)
    wrong, message = rules.move(level, work, {"do": "place", "piece": goal[-1], "spot": 0})
    assert "does not meet" in message and page.bad_joins(level, wrong["spots"])
    moved, _ = rules.move(level, one, {"do": "place", "piece": goal[0], "spot": 1})
    assert moved["spots"][:2] == [None, goal[0]]
    assert rules.move(level, one, {"do": "lift", "spot": 0})[0] == work
    for bad in ({"do": "place", "piece": goal[0], "spot": 0}, {"do": "place", "piece": 99, "spot": 0}, {"do": "place", "piece": 0, "spot": True},
                {"do": "lift", "spot": 1}, {"do": "rip", "spot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"spots": [0] * len(goal)}) is None
    assert rules.solved(level, {"spots": goal})


def test_the_hint_never_quotes_an_empty_scrap():
    for chapter in rules.CHAPTERS:
        for level in chapter["levels"]:
            work = rules.start(level)
            while not rules.solved(level, work):
                hint = rules.hint(level, work)
                assert "“”" not in hint["hint"], (level["id"], hint["hint"])
                work = rules.move(level, work, {"do": "place", "piece": hint["marks"]["piece"], "spot": hint["marks"]["spot"]})[0]
