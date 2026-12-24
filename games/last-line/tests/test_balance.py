"""Milestone 5: the endless game is playable: cheap early waves can be held, an undefended tower falls, and a thoughtful player (the greedy
bot in tools/) gets well past wave 20 on a fixed code, so deeper goals need no luck."""

import bot
import game
from helpers import ask


def survived(run):
    return run.wave - 1 - (1 if run.over else 0)


def test_an_undefended_tower_falls_within_a_few_waves():
    g = game.Game()
    for _ in range(12):
        if ask(g, action="send")["run"]["over"]:
            break
    assert g.run.over == "lost" and g.run.wave <= 6


def test_the_opening_waves_are_gentle_with_a_little_care():
    g = game.Game()
    bot.play(g.run, waves=5)
    assert g.run.over is None and g.run.lives == 20


def test_wave_twenty_is_reachable_without_luck():
    g = game.Game()
    g.new_endless("LASTLINE-K7F2Q")
    bot.play(g.run, waves=20)
    assert g.run.over is None and survived(g.run) == 20
