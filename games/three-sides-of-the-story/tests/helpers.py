"""Small helpers for the engine tests: send one request, or play a thread to an ending."""

import json

import game
from reach import route_to
from story import STORIES


def call(action, **more):
    reply = json.loads(game.handle(json.dumps(dict(more, action=action))))
    assert "error" not in reply, reply
    return reply


def fresh(level="normal"):
    call("difficulty", level=level)
    return call("reset")


def play(thread, ending=None):
    """Play a thread from where it stands to `ending` (the first open answers when none is named). Returns the last view."""
    view = call("thread", id=thread)
    if ending:
        route = route_to(STORIES[thread], ending, game.game.paths[thread])
        keep = 0
        while keep < len(game.game.paths[thread]) and game.game.paths[thread][keep] == route[keep]:
            keep += 1
        if keep < len(game.game.paths[thread]):
            call("rewind", to=keep)
        for index in route[keep:]:
            view = call("pick", i=index)
            assert view["ok"], view["message"]
        return view
    while not view["thread"]["ending"]:
        view = call("pick", i=next(c["i"] for c in view["thread"]["choices"] if c["open"]))
    return view
