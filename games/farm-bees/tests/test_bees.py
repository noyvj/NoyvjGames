"""Bee Rounds' own rules: flights, hedges, pairs and flight limits, the shortest-round solver, the stored gardens and the suggestions."""

import itertools

import bees
import levels
import rules


def _all():
    return [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_flights_are_straight_within_reach_and_stop_at_hedges():
    garden = ["F.#F", "F..."]
    assert bees.lane(garden, (0, 0), (1, 0), 3) == 1
    assert bees.lane(garden, (0, 0), (0, 3), 3) == 0 and bees.lane(garden, (0, 0), (1, 1), 3) == 0
    assert bees.lane(["F..F"], (0, 0), (0, 3), 2) == 0


def test_the_solver_matches_trying_every_order():
    level = {"map": ["H.F", "F.F", "F.H"], "reach": 2, "pairs": [[[2, 0], [0, 2]]]}
    g = bees.Garden(level)
    lengths = []
    for order in itertools.permutations(g.flowers):
        for who in itertools.product(range(len(g.hives)), repeat=len(order)):
            flights = [[b, *cell] for b, cell in zip(who, order)]
            if g.state(flights) is not None:
                lengths.append(g.length(flights))
    assert g.length(g.round()) == min(lengths)


def test_every_garden_has_a_proved_shortest_round():
    for level in _all():
        done = rules.answer(level, rules.start(level))
        assert rules.solved(level, done) and rules.clean(level, done) == done, level["id"]
        g = bees.Garden(level)
        assert g.length(g.round()) == rules.par(level), level["id"]


def test_pairs_wait_and_flights_run_out():
    level = levels.CHAPTERS[3]["levels"][0]
    g = bees.Garden(level)
    taker = level["pairs"][0][1]
    for bee in range(len(g.hives)):
        assert rules.move(level, rules.start(level), {"do": "fly", "bee": bee, "r": taker[0], "c": taker[1]})[0] is None
    spent = rules.answer(level, rules.start(level))
    assert rules.board(level, spent, {})["bees"][0]["left"] == 0
    assert rules.clean(level, {"flights": spent["flights"] + spent["flights"][:1]}) is None


def test_the_suggestions_say_when_to_undo_and_still_finish():
    for level in (levels.CHAPTERS[0]["levels"][2], levels.CHAPTERS[2]["levels"][4], levels.CHAPTERS[3]["levels"][4]):
        g = bees.Garden(level)
        work = rules.start(level)
        while True:                                       # fly greedily until stuck or done
            state = g.state(work["flights"])
            options = [(bee, t) for bee, here in enumerate(state[1]) for t, _ in g.moves[here]]
            for bee, t in options:
                new = rules.move(level, work, {"do": "fly", "bee": bee, "r": g.flowers[t][0], "c": g.flowers[t][1]})[0]
                if new:
                    work = new
                    break
            else:
                break
        for _ in range(60):
            if rules.solved(level, work):
                break
            step = rules.hint(level, work)
            if step["hint"].startswith("Undo"):
                work = {"flights": work["flights"][:-int(step["hint"].split()[1])]}
            else:
                r, c = step["marks"]["cells"][0]
                work = rules.move(level, work, {"do": "fly", "bee": step["marks"]["bee"], "r": r, "c": c})[0]
        assert rules.solved(level, work), level["id"]
