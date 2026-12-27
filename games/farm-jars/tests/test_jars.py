"""Pantry Shelves' own rules: fitting, reaching, the solver, the stored larders, shelving and the suggestions."""

import jars
import levels
import rules


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_what_keeps_a_jar_out_of_reach():
    level = {"shelves": [{"h": 3, "w": 3, "d": 2}], "jars": [{"name": "a", "h": 2, "w": 1, "week": 3}, {"name": "b", "h": 2, "w": 1, "week": 1},
                                                             {"name": "c", "h": 3, "w": 2, "week": 1}]}
    assert jars.blocks(level, 0, [0, 0, 0], 1, [0, 1, 0]), "as tall and wanted later"
    assert not jars.blocks(level, 1, [0, 0, 0], 0, [0, 1, 0]), "gone by then"
    assert not jars.blocks(level, 0, [0, 0, 0], 2, [0, 1, 0]), "reach over a shorter jar"
    assert not jars.blocks(level, 0, [0, 0, 2], 1, [0, 1, 0]), "not in the way"
    assert jars.blocks(level, 0, [0, 0, 1], 1, [0, 1, 1])


def test_every_larder_has_a_checked_shelving():
    for level in _all():
        done = rules.answer(level, rules.start(level))
        assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
        found = jars.solve(level)
        assert found and rules.solved(level, {"at": found}), level["id"]


def test_shelving_and_taking_down():
    level = levels.CHAPTERS[2]["levels"][0]
    wide = next(i for i, j in enumerate(level["jars"]) if j["w"] == 2)
    work = rules.move(level, rules.start(level), {"do": "place", "jar": wide, "s": 0, "d": 0, "c": 3})[0]
    assert work["at"][wide] == [0, 0, 2], "a wide crock tapped at the end slides back"
    assert rules.move(level, work, {"do": "lift", "s": 0, "d": 0, "c": 3})[0] == rules.start(level)
    other = next(i for i, j in enumerate(level["jars"]) if j["w"] == 1 and j["h"] <= level["shelves"][0]["h"])
    assert rules.move(level, work, {"do": "place", "jar": other, "s": 0, "d": 0, "c": 2})[0] is None, "taken"
    tall = next((i for i, j in enumerate(level["jars"]) if j["h"] == 3), None)
    if tall is not None:
        assert rules.move(level, rules.start(level), {"do": "place", "jar": tall, "s": 1, "d": 0, "c": 0})[0] is None


def test_the_suggestions_finish_even_after_a_badly_placed_jar():
    for level in (levels.CHAPTERS[1]["levels"][2], levels.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        for jar in (0, 1, 2):
            for place in reversed(jars.places(level, jar)):
                new = rules.move(level, work, {"do": "place", "jar": jar, "s": place[0], "d": place[1], "c": place[2]})[0]
                if new:
                    work = new
                    break
        for _ in range(60):
            if rules.solved(level, work):
                break
            step = rules.hint(level, work)
            s, d, c = step["marks"]["squares"][0]
            if step["hint"].startswith("Take"):
                work = rules.move(level, work, {"do": "lift", "s": s, "d": d, "c": c})[0]
            else:
                work = rules.move(level, work, {"do": "place", "jar": step["marks"]["jar"], "s": s, "d": d, "c": c})[0]
        assert rules.solved(level, work), level["id"]
