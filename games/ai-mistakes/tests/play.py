"""Helpers for tests that drive the engine the way the page does."""

import json

import cases
import fix
import game


def fresh():
    game.game.__init__()
    return game.game


def do(action, **kw):
    reply = json.loads(game.handle(json.dumps(dict(kw, action=action))))
    assert "error" not in reply, reply
    return reply


def solve(cid):
    """Check one case correctly, first time."""
    c = cases.BY_ID[cid]
    do("pick", case=cid)
    do("retry")
    view = do("verdict", mistake=bool(c["kind"]))
    if c["kind"]:
        view = do("kind", kind=c["kind"])
    return view


def stored_change(c):
    fx = fix.stored(c)
    return {"op": fx["op"], "id": fx["id"]}
