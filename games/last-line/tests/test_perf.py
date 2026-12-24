"""Milestone 10: worst cases stay quick (the plan's Pyodide budget: these are CPython ceilings with room for a browser being slower)."""

import time

import content
import game
import hedge
from helpers import ask


def test_a_late_wave_with_every_plinth_maxed_resolves_quickly():
    g = game.Game()
    ask(g, action="level", level="last-line")
    g.run.towers = {p: [kind, 3] for p, kind in zip(g.run.maze.pads, ["thorn", "sling", "frost"] * 6)}
    g.run.plan = None                                     # endless waves on the biggest garden
    g.run.wave, g.run.lives, g.run.max_lives = 80, 10 ** 6, 10 ** 6
    start = time.perf_counter()
    reply = ask(g, action="send")
    spent = time.perf_counter() - start
    assert reply["replay"]["frames"] and spent < 2.5, spent
    assert len(content.TOWERS) == 3


def test_a_far_endless_wave_costs_no_more_than_an_early_one():
    g = game.Game()
    ask(g, action="open")
    start = time.perf_counter()
    hedge.state(g.run.maze, 100_000)
    hedge.state(g.run.maze, 100_001)
    assert time.perf_counter() - start < 0.3


def test_an_ordinary_action_is_instant():
    g = game.Game()
    ask(g, action="open")
    start = time.perf_counter()
    for _ in range(10):
        ask(g, action="open")
    assert (time.perf_counter() - start) / 10 < 0.1
