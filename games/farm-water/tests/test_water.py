"""Dry Furrows' own rules: flow, the shortest-channel solver, the stored plots, digging and the suggestions."""

import itertools

import levels
import rules
import water


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_water_only_runs_down_on_terraces():
    plot, heights = ["S..B"], ["1211"]
    dug = {(0, 1), (0, 2)}
    assert water.flow(plot, None, dug) == [(0, 1), (0, 2)]
    assert water.flow(plot, heights, dug) == []


def test_the_solver_matches_trying_every_set():
    for plot, heights in ((["S..B", "....", "B..B"], None), (["S...", ".#..", "B..B"], ["3332", "3221", "1111"])):
        ground = water.find(plot, ".")
        beds = len(water.find(plot, "B"))
        brute = next(n for n in range(len(ground) + 1) if any(len(water.watered(plot, heights, set(s))) == beds for s in itertools.combinations(ground, n)))
        assert len(water.shortest(plot, heights)) == brute


def test_every_plot_has_a_proved_leanest_way():
    for level in _all():
        done = rules.answer(level, rules.start(level))
        assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
        assert len(water.shortest(level["map"], level.get("heights"))) == len(level["solution"]), level["id"]
        assert level["stock"] >= len(level["solution"])


def test_digging_filling_and_the_limit():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    ground = water.find(level["map"], ".")
    r, c = ground[0]
    once = rules.move(level, work, {"do": "dig", "r": r, "c": c})[0]
    assert once == {"dug": [[r, c]]} and work == {"dug": []}
    assert rules.move(level, once, {"do": "dig", "r": r, "c": c})[0] == work
    for r, c in ground[:level["stock"]]:
        work = rules.move(level, work, {"do": "dig", "r": r, "c": c})[0]
    assert rules.move(level, work, {"do": "dig", "r": ground[level["stock"]][0], "c": ground[level["stock"]][1]})[0] is None
    br, bc = water.find(level["map"], "B")[0]
    assert rules.move(level, rules.start(level), {"do": "dig", "r": br, "c": bc})[0] is None


def test_the_suggestions_finish_even_after_stray_digging():
    for level in (levels.CHAPTERS[1]["levels"][2], levels.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        for r, c in water.find(level["map"], ".")[-4:]:
            work = rules.move(level, work, {"do": "dig", "r": r, "c": c})[0]
        for _ in range(60):
            if rules.solved(level, work):
                break
            r, c = rules.hint(level, work)["marks"]["cells"][0]
            work = rules.move(level, work, {"do": "dig", "r": r, "c": c})[0]
        assert rules.solved(level, work), level["id"]
