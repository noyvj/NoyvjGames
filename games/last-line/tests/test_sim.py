"""Milestone 3: the wave resolver (determinism, a bounded log, the rules of damage)."""

import copy
import json
import time

import content
import hedge
import pads
import sim


def setup(seed="LASTLINE-START", wave=1):
    maze = pads.base_maze(seed)
    routes = hedge.routes(maze, hedge.state(maze, wave))
    return maze, routes


def spawns(n, kind="beetle", gap=5):
    return [(i * gap, kind, 0) for i in range(n)]


def guns_on_route(maze, routes, level=1, kind="thorn", count=6):
    path = set(routes[0])
    near = sorted(maze.pads, key=lambda p: -sum((p % maze.size - c % maze.size) ** 2 + (p // maze.size - c // maze.size) ** 2 <= 6 for c in path))
    return sim.make_guns(maze.size, [(p, kind, level) for p in near[:count]], content.TOWERS)


def test_the_same_wave_resolves_to_the_same_log_and_changes_nothing():
    maze, routes = setup()
    calls = []
    for _ in range(2):
        guns = guns_on_route(maze, routes)
        calls.append(sim.resolve_wave(maze.size, routes, guns, spawns(12), content.ENEMIES, 20))
    assert json.dumps(calls[0]) == json.dumps(calls[1])


def test_the_log_is_bounded_and_ends_with_the_totals():
    maze, routes = setup()
    log = sim.resolve_wave(maze.size, routes, [], spawns(5), content.ENEMIES, 20)
    assert log["ticks"] <= sim.MAX_TICKS and len(log["frames"]) <= log["ticks"] // sim.TICK_FRAMES + 1
    assert log["totals"]["kills"] == 0 and log["totals"]["leaked"] == 5 and log["lives"] == 15 and log["totals"]["lost"] == 5
    assert log["frames"][-1]["lv"] == 15 and not log["frames"][-1]["e"]


def test_the_wave_stops_when_the_lives_run_out():
    maze, routes = setup()
    log = sim.resolve_wave(maze.size, routes, [], spawns(50, gap=1), content.ENEMIES, 3)
    assert log["lives"] == 0 and log["totals"]["lost"] == 3


def test_towers_in_range_kill_and_pay_and_a_tower_out_of_range_never_fires():
    maze, routes = setup()
    log = sim.resolve_wave(maze.size, routes, guns_on_route(maze, routes), spawns(8), content.ENEMIES, 20)
    assert log["totals"]["kills"] > 0 and log["totals"]["gold"] == 5 * log["totals"]["kills"]
    assert log["totals"]["kills"] + log["totals"]["leaked"] == 8
    far = [p for p in maze.pads if all((p % 21 - c % 21) ** 2 + (p // 21 - c // 21) ** 2 > 12 for c in routes[0])]
    if far:
        quiet = sim.resolve_wave(maze.size, routes, sim.make_guns(21, [(far[0], "thorn", 1)], content.TOWERS), spawns(3), content.ENEMIES, 20)
        assert quiet["totals"]["kills"] == 0 and not any(f["s"] for f in quiet["frames"])


def test_armour_always_lets_one_point_through():
    maze, routes = setup()
    data = copy.deepcopy(content.ENEMIES)
    data["beetle"]["armour"] = 500
    log = sim.resolve_wave(maze.size, routes, guns_on_route(maze, routes), spawns(1), data, 20)
    assert any(f["e"] and f["e"][0][3] < 100 for f in log["frames"])


def test_a_big_wave_resolves_quickly():
    maze, routes = setup()
    guns = guns_on_route(maze, routes, count=len(maze.pads))
    start = time.perf_counter()
    sim.resolve_wave(maze.size, routes, guns, spawns(200, gap=2), content.ENEMIES, 10 ** 6, hp_pct=2000)
    assert time.perf_counter() - start < 2.0
