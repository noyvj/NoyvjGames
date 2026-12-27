"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import game
import logic
import waters


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    return h("reset")


def water_cell(chart):
    """A square with no contact and no instrument on it."""
    return next(c for c in range(chart["n"] ** 2) if not (chart["solution"] | chart["buoys"]) >> c & 1)


def play(cid, own=False, hint=False):
    """File one chart by marking its contacts; `own` sends one ping of the player's own, `hint` asks for one suggestion."""
    assert h("start", chart=cid)["ok"]
    chart = waters.chart(cid)
    if own:
        assert h("ping", cell=water_cell(chart))["ok"]
    if hint:
        h("hint")
    view = None
    for cell in logic.bits(chart["solution"]):
        if game.game.run is None:
            break
        if game.game.run["echo"] >> cell & 1:
            continue
        view = h("mark", cell=cell, to="echo")
        assert view["ok"], view["message"]
    assert game.game.run is None
    return view


def play_all(**how):
    for cid in waters.IDS:
        play(cid, **how)
