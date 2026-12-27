"""Cart Line's own rules: the pieces, the shortest-network solver, the stored floors, laying and turning, and the suggestions."""

import levels
import rules
import track


def test_the_solver_finds_straight_runs_corners_and_forks():
    assert track.fewest(["L..F"]) == (2, {(0, 1): ("straight", 0), (0, 2): ("straight", 0)})
    count, pieces = track.fewest(["L.", "F."])
    assert count == 0 or count == 2
    count, pieces = track.fewest([".L.", "...", "F#F"])
    assert [k for k, _ in pieces.values()].count("switch") == 1 and count == len(pieces)
    assert track.fewest(["L#F"]) is None


def test_every_floor_has_a_solved_shortest_line():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            done = rules.answer(level, rules.start(level))
            assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
            assert track.fewest(level["map"])[0] == len(level["solution"]), level["id"]


def test_laying_turning_taking_up_and_the_yard():
    level = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    r, c = track.find(level["map"], ".")[0]
    once = rules.move(level, work, {"do": "lay", "kind": "curve", "r": r, "c": c})[0]
    turned = rules.move(level, once, {"do": "lay", "kind": "curve", "r": r, "c": c})[0]
    assert turned["track"][0][3] == (once["track"][0][3] + 1) % 4 and work == {"track": []}
    assert rules.move(level, once, {"do": "lift", "r": r, "c": c})[0] == {"track": []}
    lr, lc = track.find(level["map"], "L")[0]
    assert rules.move(level, work, {"do": "lay", "kind": "curve", "r": lr, "c": lc})[0] is None
    assert rules.move(level, work, {"do": "lay", "kind": "switch", "r": r, "c": c})[0] is None, "one face needs no switch"
    assert rules.move(level, work, {"do": "lay", "kind": "loop", "r": r, "c": c})[0] is None


def test_loose_ends_stop_a_line_from_running():
    level = rules.CHAPTERS[2]["levels"][0]
    done = rules.answer(level, rules.start(level))
    short = {"track": done["track"][1:]}
    assert not rules.solved(level, short) and "loose" in rules.status(level, short)


def test_the_suggestions_finish_even_after_stray_track():
    for level in (rules.CHAPTERS[1]["levels"][2], rules.CHAPTERS[3]["levels"][4]):
        work = rules.start(level)
        for r, c in track.find(level["map"], ".")[-3:]:
            work = rules.move(level, work, {"do": "lay", "kind": "curve", "r": r, "c": c})[0]
        route = {(r, c): (k, t) for r, c, k, t in level["solution"]}
        for _ in range(80):
            if rules.solved(level, work):
                break
            r, c = rules.hint(level, work)["marks"]["cells"][0]
            if (r, c) not in route:
                work = rules.move(level, work, {"do": "lift", "r": r, "c": c})[0]
                continue
            for _ in range(5):
                work = rules.move(level, work, {"do": "lay", "kind": route[(r, c)][0], "r": r, "c": c})[0]
                if [r, c, *route[(r, c)]] in work["track"]:
                    break
        assert rules.solved(level, work), level["id"]
