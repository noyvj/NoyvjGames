"""Shared by the engine tests: talk to game.py the way the page does."""

import json

import game


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    game.load_state({})
    game.game.difficulty = "normal"
    return call({"action": "open"})
