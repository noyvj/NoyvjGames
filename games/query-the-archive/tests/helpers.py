"""Shared by the engine tests: talk to game.handle the way the page does."""

import json

import game


def call(action, **fields):
    reply = json.loads(game.handle(json.dumps(dict(fields, action=action))))
    assert "error" not in reply, reply
    return reply


def new_game():
    return call("reset")


def file(slip_id, text=None):
    """Put a slip on the desk and search its model answer (or `text`)."""
    call("slip", id=slip_id)
    return call("search", text=text or game.slips.BY_ID[slip_id]["ref"])
