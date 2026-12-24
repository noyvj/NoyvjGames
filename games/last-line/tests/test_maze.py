"""Milestone 1: the fixed map. Property tests over many seeds. LASTLINE_FULL=1 runs the plan's full 10,000 seeds (a few minutes)."""

import os
import time
from collections import deque

import hedge
import maze as maze_mod
import pads
from grid import is_room, neighbours, xy

FULL = os.environ.get("LASTLINE_FULL") == "1"
SKELETONS = 10000 if FULL else 1500
MAPS = 10000 if FULL else 120
PARAM_SETS = ({}, {"size": 15, "pads": 10}, {"size": 17, "gates": 2, "pads": 12}, {"gates": 3, "pads": 16}, {"size": 19, "high": 3})


def reachable(maze, open_cells):
    seen = {maze.centre}
    queue = deque((maze.centre,))
    while queue:
        for n in neighbours(maze.size, queue.popleft()):
            if n in open_cells and n not in seen:
                seen.add(n)
                queue.append(n)
    return seen


def test_every_gate_reaches_the_tower_in_the_untouched_maze():
    for k in range(SKELETONS):
        maze = maze_mod.skeleton("LASTLINE-S%d" % k, PARAM_SETS[k % len(PARAM_SETS)])
        seen = reachable(maze, maze.fixed_open() | maze.base_open)
        assert all(g in seen for g in maze.gates), k
        assert all(r in seen for r in maze.rooms), k                       # nothing is walled off
        assert len(maze.gates) == maze.params["gates"] == len(set(maze.gates)), k
        assert maze.size == maze.params["size"] and len(maze.base_open) >= len(maze.rooms) - 1, k
        for gate in maze.gates:
            x, y = xy(maze.size, gate)
            assert x in (0, maze.size - 1) or y in (0, maze.size - 1), k


def test_pads_exist_stand_beside_a_corridor_and_never_block_one():
    for k in range(MAPS):
        params = PARAM_SETS[k % len(PARAM_SETS)]
        maze = pads.base_maze("LASTLINE-P%d" % k, params)
        assert len(maze.pads) == maze.params["pads"], (k, len(maze.pads))
        assert 10 <= len(maze.pads) <= 16
        assert len(maze.high) == maze.params["high"] and maze.high <= set(maze.pads)
        for pad in maze.pads:
            assert pad not in maze.base_open and pad not in maze.chamber, k
            assert any(is_room(maze.size, n) for n in neighbours(maze.size, pad)), k
        seen = reachable(maze, maze.fixed_open() | maze.base_open)
        assert all(g in seen for g in maze.gates), k


def test_the_map_is_a_pure_function_of_seed_and_params():
    for k in range(40):
        a = pads.base_maze("LASTLINE-D%d" % k, PARAM_SETS[k % len(PARAM_SETS)])
        b = pads.base_maze("LASTLINE-D%d" % k, PARAM_SETS[k % len(PARAM_SETS)])
        assert (a.base_open, a.gates, a.pads, a.high) == (b.base_open, b.gates, b.pads, b.high)
    assert maze_mod.skeleton("LASTLINE-A").base_open != maze_mod.skeleton("LASTLINE-B").base_open


def test_braiding_makes_loops():
    loops = 0
    for k in range(100):
        maze = maze_mod.skeleton("LASTLINE-L%d" % k)
        loops += len(maze.base_open) - (len(maze.rooms) - 1)
    assert loops > 100 * 5


def test_bad_params_are_clamped():
    p = maze_mod.clean_params({"size": 4000, "gates": 9, "period": 0, "growth": -5, "pads": "many", "junk": 1})
    assert p["size"] == maze_mod.MAX_SIZE and p["gates"] == 3 and p["period"] == 1 and p["growth"] == 0
    assert p["pads"] == maze_mod.DEFAULT_PARAMS["pads"] and "junk" not in p
    assert maze_mod.clean_params({"size": 16})["size"] == 17


def test_the_text_picture_shows_every_part():
    maze = pads.base_maze("LASTLINE-START")
    text = pads.ascii_map(maze)
    lines = text.split("\n")
    assert len(lines) == 21 and all(len(line) == 21 for line in lines)
    assert text.count("T") == 1 and text.count("1") == 1 and text.count("P") == len(maze.pads) and "*" in text


def test_generation_stays_fast():
    """A ceiling, not a benchmark: a new map and its first forecast must be well under a second (the plan's Pyodide budget)."""
    spans = []
    for k in range(20):
        start = time.perf_counter()
        hedge.forecast(pads.base_maze("LASTLINE-F%d" % k, {"gates": 3, "size": 21}), 1)
        spans.append(time.perf_counter() - start)
    assert sum(spans) / len(spans) < 0.4 and max(spans) < 1.0, spans
