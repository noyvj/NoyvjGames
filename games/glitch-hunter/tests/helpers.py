"""Small helpers for tests that drive the game through game.handle, as the page does."""

import json

import game
import rooms


def h(action, **fields):
    reply = json.loads(game.handle(json.dumps(dict(fields, action=action))))
    assert "error" not in reply, reply
    return reply


def fresh(level="normal"):
    h("newgame")
    return h("difficulty", level=level)


def walk(rid, moves):
    """A fresh attempt at a room, then the moves."""
    out = h("room", id=rid)
    for action in moves:
        out = h("move", dir=action)
        assert out["ok"], (rid, moves, out["message"])
    return out


def find_all(rid):
    for entry in rooms.BY_ID[rid].data["glitches"]:
        walk(rid, entry["route"])


def leave(rid):
    return walk(rid, rooms.BY_ID[rid].data["exit_route"])
