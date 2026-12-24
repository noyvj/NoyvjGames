"""Milestone 2: the living hedge and its forecast. LASTLINE_FULL=1 runs the plan's 1,000 seeds x 200 waves (several minutes)."""

import os

import hedge
import pads
from grid import dist2, is_connector, xy

FULL = os.environ.get("LASTLINE_FULL") == "1"
SEEDS, WAVES = (1000, 200) if FULL else (12, 200)
PARAM_SETS = ({}, {"size": 15, "pads": 10}, {"gates": 2}, {"gates": 3, "pads": 16}, {"size": 17, "period": 2, "growth": 220})


def maps(n, tag="H"):
    for k in range(n):
        yield pads.base_maze("LASTLINE-%s%d" % (tag, k), PARAM_SETS[k % len(PARAM_SETS)])


def test_every_wave_is_connected_bounded_and_nearly_always_new():
    pairs = same = 0
    for maze in maps(SEEDS):
        low, high = hedge.bounds(maze)
        previous = None
        for wave in range(WAVES + 1):
            closed = hedge.state(maze, wave)
            paths = hedge.routes(maze, closed)
            for gate, path in zip(maze.gates, paths):
                assert path and path[0] == gate and path[-1] == maze.centre, (maze.seed, wave)
                assert not closed & set(path), (maze.seed, wave)
                assert low <= len(path) - 1 <= high, (maze.seed, wave, len(path))
            assert not closed & set(maze.pads)
            if previous is not None:
                pairs += 1
                same += paths == previous
            previous = paths
    assert same <= pairs * 0.02, (same, pairs)          # two waves in a row with the same way in: rare to never


def test_only_connectors_ever_turn_into_hedge():
    for maze in maps(6):
        for wave in (1, 7, 40):
            assert all(is_connector(maze.size, c) and c not in maze.chamber for c in hedge.state(maze, wave))


def test_random_access_equals_sequential_and_is_deterministic():
    for k in range(8):
        params = PARAM_SETS[k % len(PARAM_SETS)]
        forward = pads.base_maze("LASTLINE-R%d" % k, params)
        walked = [hedge.state(forward, w) for w in range(0, 41)]
        for wave in (40, 3, 27, 0, 11, 12):
            fresh = pads.base_maze("LASTLINE-R%d" % k, params)
            assert hedge.state(fresh, wave) == walked[wave], (k, wave)
    assert hedge.state(pads.base_maze("LASTLINE-R0"), 200) == hedge.state(pads.base_maze("LASTLINE-R0"), 200)


def test_the_hedge_keeps_most_of_itself_between_waves():
    """Hysteresis: the map changes each wave but never all of it at once."""
    for maze in maps(6, "Y"):
        for wave in range(1, 30):
            changed = len(hedge.state(maze, wave) ^ hedge.state(maze, wave - 1))
            assert changed < len(maze.hedgeable) * 0.35, (maze.seed, wave, changed)


def test_the_forecast_markers_are_exactly_what_changes():
    for maze in maps(6, "M"):
        for wave in (1, 2, 9, 10):
            got = hedge.forecast(maze, wave)
            assert got["now"] == hedge.state(maze, wave - 1) and got["then"] == hedge.state(maze, wave)
            assert (got["now"] | got["budding"]) - got["withering"] == got["then"]
            assert not got["budding"] & got["now"] and got["withering"] <= got["now"]
            assert got["routes"] == hedge.routes(maze, got["then"])


def test_every_pad_is_in_range_of_a_route_sometimes_and_routes_are_mostly_covered():
    covered = cells = 0
    for maze in maps(10, "C"):
        used = set()
        for wave in range(1, 61):
            for path in hedge.routes(maze, hedge.state(maze, wave)):
                for cell in path:
                    near = [p for p in maze.pads if dist2(xy(maze.size, p), xy(maze.size, cell)) <= pads.PAD_RANGE2]
                    used.update(near)
                    covered += bool(near)
                    cells += 1
        assert used == set(maze.pads), maze.seed
    assert covered > cells * 0.6


def test_repair_opens_only_what_it_must_and_respects_banned_cells():
    maze = pads.base_maze("LASTLINE-START")
    everything = set(c for c in maze.hedgeable if c not in maze.pads)
    fixed = hedge.repair(maze, everything)
    assert all(hedge.routes(maze, fixed))
    path = hedge.routes(maze, fixed)[0]
    assert len(everything - fixed) <= len(path)          # only one corridor was opened
    gate = maze.gates[0]
    assert hedge.repair(maze, set(), banned=frozenset(maze.adj[gate])) is None
