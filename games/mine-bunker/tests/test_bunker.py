"""Sealed Doors' own rules: the four solvers, the stored locks, dials, shelves, levers, wrong tries and the specialisations."""

import levels
import locks
import rules


def doors():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_the_feedback_and_the_sequence_rules():
    assert locks.feedback([0, 1, 2], [0, 2, 3]) == (1, 1)
    assert locks.continuations([2, 4, 6, 8, 10, 12]) == {(14, 16)}
    assert locks.continuations([1, 2, 4, 8, 16]) == {(32, 64)}
    assert locks.continuations([3, 10, 6, 9, 9, 8]) == {(12, 7)}, "two patterns taking turns"


def test_every_lock_has_exactly_one_answer():
    for level in doors():
        kind, want = level["kind"], level["solution"]
        if kind == "code":
            assert locks.codes(level["symbols"], level["slots"], level["clues"], limit=3) == [want], level["id"]
        elif kind == "order":
            assert locks.orders(len(level["items"]), level["clues"], limit=3) == [want], level["id"]
        elif kind == "sequence":
            assert locks.continuations(level["terms"]) == {tuple(want)}, level["id"]
        else:
            assert locks.fewest_levers(level["start"], level["levers"], level["lamps"]) == want, level["id"]
        assert not rules.solved(level, rules.start(level)), level["id"]


def test_a_wrong_try_counts_and_never_locks_the_door():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    wrong = rules.move(level, work, {"do": "try"})[0]
    assert wrong["tries"] == 1 and not wrong["open"]
    for i, value in enumerate(level["solution"]):
        for _ in range(value):
            wrong = rules.move(level, wrong, {"do": "dial", "i": i, "by": 1})[0]
    done = rules.move(level, wrong, {"do": "try"})[0]
    assert rules.solved(level, done) and rules.score(level, done) == 1
    assert rules.move(level, done, {"do": "dial", "i": 0, "by": 1})[0] is None
    assert rules.clean(level, dict(done, dials=[0] * level["slots"])) is None, "an open door needs the right code"


def test_shelves_plates_and_levers():
    shelf = rules.CHAPTERS[0]["levels"][1]
    swapped = rules.move(shelf, rules.start(shelf), {"do": "swap", "i": 0, "j": 1})[0]
    assert swapped["dials"][:2] == [1, 0]
    assert rules.clean(shelf, {"dials": [0, 0, 1], "tries": 0, "open": False}) is None
    plates = rules.CHAPTERS[0]["levels"][3]
    work = rules.start(plates)
    for i, value in enumerate(plates["solution"]):
        while work["dials"][i] != value:
            gap = value - work["dials"][i]
            by = next(s for s in (100, 10, 1, -100, -10, -1) if (s > 0) == (gap > 0) and abs(s) <= abs(gap))
            work = rules.move(plates, work, {"do": "dial", "i": i, "by": by})[0]
    assert rules.move(plates, work, {"do": "try"})[0]["open"]
    bank = rules.CHAPTERS[0]["levels"][2]
    work = rules.start(bank)
    for lever in bank["solution"]:
        work = rules.move(bank, work, {"do": "lever", "i": lever})[0]
    assert rules.solved(bank, work) and rules.score(bank, work) == rules.par(bank)


def test_the_suggestions_alone_open_a_lever_bank_after_wrong_pulls():
    level = rules.CHAPTERS[5]["levels"][2]
    work = rules.move(level, rules.start(level), {"do": "lever", "i": 1})[0]
    for _ in range(10):
        if rules.solved(level, work):
            break
        work = rules.move(level, work, {"do": "lever", "i": rules.hint(level, work)["marks"]["lever"]})[0]
    assert rules.solved(level, work)


def test_each_section_gives_a_specialisation():
    every = [level["id"] for level in doors()]
    assert rules.specialisations(every) == [c["title"] for c in levels.CHAPTERS]
    assert rules.specialisations(every[:5]) == ["Pump Gallery"] and rules.specialisations(every[:4]) == []


def test_the_hint_names_the_plate_that_is_still_wrong():
    level = next(lv for lv in doors() if lv["kind"] == "sequence" and lv["solution"][0] != lv["solution"][1])
    work = dict(rules.start(level), dials=[level["solution"][0], level["terms"][-1]])
    hint = rules.hint(level, work)
    assert hint["marks"] == {"dial": 1}
    assert hint["hint"] == "The plate after that is %d." % level["solution"][1]


def test_a_lock_set_right_but_not_tried_suggests_trying_the_door():
    for level in doors():
        if level["kind"] != "lamps":
            work = dict(rules.start(level), dials=list(level["solution"]))
            assert rules.hint(level, work)["hint"] == "Everything is set right. Press Try the door.", level["id"]
