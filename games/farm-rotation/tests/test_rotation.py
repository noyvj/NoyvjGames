"""Bed Turns' own rules: soil, families, the planner, the stored farms and the suggestions."""

import crops
import levels
import rules


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_every_farm_has_a_checked_richest_plan():
    for level in _all():
        done = rules.answer(level, rules.start(level))
        assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
        found = crops.best(level, {(s, b): c for s, b, c in level["fixed"]})
        assert found[0] == level["best"] == -rules.score(level, done), level["id"]


def test_soil_family_and_ban_rules():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    once = rules.move(level, work, {"do": "plant", "bed": 0, "season": 0, "crop": "cabbage"})[0]
    twice = rules.move(level, once, {"do": "plant", "bed": 0, "season": 1, "crop": "cabbage"})[0]
    assert rules.board(level, twice, {})["cells"][1][0]["fault"]
    assert rules.move(level, once, {"do": "plant", "bed": 0, "season": 0, "crop": "cabbage"})[0] == work, "the same crop again pulls it"
    assert crops.step(5, "clover") == crops.CAP
    assert rules.move(level, work, {"do": "plant", "bed": 0, "season": 0, "crop": "squash"})[0] is None
    banned = next(lv for lv in _all() if lv["bans"])
    bed, season, crop = banned["bans"][0]
    work = rules.move(banned, rules.start(banned), {"do": "plant", "bed": bed, "season": max(0, season), "crop": crop})
    if work[0] is not None:
        assert rules.board(banned, work[0], {})["cells"][max(0, season)][bed]["fault"]


def test_squares_already_sown_stay():
    level = levels.CHAPTERS[3]["levels"][0]
    season, bed, _ = level["fixed"][0]
    assert rules.move(level, rules.start(level), {"do": "pull", "bed": bed, "season": season})[0] is None
    assert rules.clean(level, {"plots": [[""] * level["beds"] for _ in range(level["seasons"])]}) is None


def test_the_suggestions_finish_even_after_a_bad_square():
    for level in (levels.CHAPTERS[1]["levels"][2], levels.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        held = {(s, b) for s, b, _ in level["fixed"]}
        for season in range(level["seasons"]):
            if (season, 0) not in held:
                work = rules.move(level, work, {"do": "plant", "bed": 0, "season": season, "crop": "clover"})[0] or work
        for _ in range(80):
            if rules.solved(level, work) and rules.score(level, work) <= rules.par(level):
                break
            step = rules.hint(level, work)
            season, bed = step["marks"]["cells"][0]
            if step["hint"].startswith("Pull"):
                work = rules.move(level, work, {"do": "pull", "bed": bed, "season": season})[0]
            else:
                crop = next(k for k, v in crops.CROPS.items() if step["hint"].startswith(v[0] + " "))
                work = rules.move(level, work, {"do": "plant", "bed": bed, "season": season, "crop": crop})[0]
        assert rules.solved(level, work), level["id"]
