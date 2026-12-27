"""Fog Casebook's own rules: adding and hushing signs, and a proof that every case has exactly one answer."""

import casebook
import levels
import rules


def test_every_case_has_exactly_one_answer_and_no_one_sign_gives_it_away():
    total = 0
    for chapter in levels.CHAPTERS:
        for case in chapter["levels"]:
            assert casebook.solutions(case) == [case["answer"]], case["id"]
            for s, seen in enumerate(case["shown"]):
                alone = dict(case, shown=[seen if t == s else None for t in range(len(case["signs"]))])
                assert len(casebook.solutions(alone, 2)) == 2, (case["id"], s)
            total += 1
    assert total == 20


def test_signs_add_up_and_can_be_hushed():
    case = {"signs": ["a", "b", "c"], "strengths": True, "counts": [2], "ailments": [
        {"name": "x", "signs": [0, 1], "hush": []}, {"name": "y", "signs": [0], "hush": [1]}, {"name": "z", "signs": [0], "hush": []}]}
    assert casebook.combine(case, [0, 2]) == [2, 1, 0]
    assert casebook.combine(case, [0, 1]) == [2, 0, 0]
    assert casebook.combine(dict(case, strengths=False), [0, 2]) == [1, 1, 0]
    assert casebook.matches(dict(case, shown=[2, None, 0]), [0, 1])


def test_marking_telling_and_the_best_result():
    case = rules.CHAPTERS[1]["levels"][0]
    work = rules.start(case)
    assert rules.move(case, work, {"do": "tell"})[0] is None
    wrong = [i for i in range(len(case["ailments"])) if i not in case["answer"]][0]
    marked = rules.move(case, work, {"do": "mark", "item": wrong, "to": 1})[0]
    told = rules.move(case, marked, {"do": "tell"})[0]
    assert told["tries"] == 1 and not rules.solved(case, told) and rules.move(case, told, {"do": "tell"})[0] is None
    assert rules.answer(case, told)["tries"] == 2 and rules.answer(case, work)["tries"] == 1
    assert rules.board(case, marked, {})["signs"][0]["yours"] is None and rules.board(case, told, {})["signs"][0]["yours"] is not None
    for bad in ({"do": "mark", "item": 99, "to": 1}, {"do": "mark", "item": 0, "to": 5}, {"do": "mark", "item": 0, "to": True},
                {"do": "mark", "item": 0, "to": 0}, {"do": "shout"}):
        assert rules.move(case, work, bad)[0] is None, bad
    assert rules.clean(case, dict(work, told=True)) is None and rules.clean(case, dict(work, marks=[3] * len(work["marks"]))) is None


def test_the_suggestion_from_a_half_marked_casebook_says_what_to_do_next():
    case = rules.CHAPTERS[1]["levels"][0]
    goal = case["answer"]
    work = rules.start(case)
    for i in goal:
        work["marks"][i] = rules.HAVE
    assert rules.hint(case, work)["hint"] == "Your marks are right. Press Tell the visitor."
    spare = [i for i in range(len(case["ailments"])) if i not in goal][0]
    work["marks"][spare] = rules.HAVE
    told = rules.hint(case, work)
    assert told["hint"] == "%s is not part of the answer." % case["ailments"][spare]["name"].capitalize()
    assert told["marks"] == {"item": spare}
