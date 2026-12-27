"""Map Restoration's own rules: edges, roads, laying fragments, and that every map fits together one way only."""

import chart
import levels
import rules


def test_every_map_fits_exactly_one_way():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert chart.solutions(level, limit=3) == [chart.answer(level)], level["id"]
            shapes = {(tuple(t["corners"]), tuple(t["roads"])) for t in level["tiles"]}
            assert len(shapes) == len(level["tiles"]) == level["rows"] * level["cols"], level["id"]
            total += 1
    assert total == 20


def test_roads_only_leave_over_land_and_later_folios_have_fewer_marks():
    shares = []
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            for tile in level["tiles"]:
                for side in range(4):
                    a, b, road = chart.edge(tile, side)
                    assert not road or (a, b) == (0, 0), level["id"]
            shares.append(len(level["frame"]) / (2 * (level["rows"] + level["cols"])))
        assert shares[-1] <= shares[0]
    assert shares[0] == 1 and shares[-1] < 0.5


def test_laying_lifting_and_broken_joins():
    level = rules.CHAPTERS[0]["levels"][0]
    goal = chart.answer(level)
    work = rules.start(level)
    one, message = rules.move(level, work, {"do": "place", "piece": goal[0], "spot": 0})
    assert one["spots"][0] == goal[0] and "does not" not in message and work == rules.start(level)
    wrong = [s for s in range(9) if rules.move(level, work, {"do": "place", "piece": goal[s], "spot": 0})[1].startswith("Laid, but")]
    assert wrong, "some fragment must clash with the first space's pencil marks"
    moved, _ = rules.move(level, one, {"do": "place", "piece": goal[0], "spot": 1})
    assert moved["spots"][:2] == [None, goal[0]]
    assert rules.move(level, one, {"do": "lift", "spot": 0})[0] == work
    for bad in ({"do": "place", "piece": goal[0], "spot": 0}, {"do": "place", "piece": 99, "spot": 0}, {"do": "place", "piece": 0, "spot": True},
                {"do": "lift", "spot": 1}, {"do": "fold", "spot": 0}):
        assert rules.move(level, one, bad)[0] is None, bad
    assert rules.clean(level, {"spots": [0] * 9}) is None
    assert rules.solved(level, {"spots": goal})
