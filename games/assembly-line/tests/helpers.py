"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import floors
import game
import line


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    return h("reset")


def lay(fid, code):
    """Put a design on a floor, piece by piece, the way a player with the direction chooser would."""
    assert h("start", order=fid)["ok"]
    h("clear")
    for anchor, (tool, d) in sorted(floors.decode(fid, code).items()):
        view = h("place", cell=anchor, tool=tool, dir=d)
        assert view["ok"], (fid, view["message"])
    assert line.encode(game.game.layout) == code
    return h("open")


def ship(fid, metric):
    lay(fid, floors.get(fid)["refs"][floors.METRICS.index(metric)])
    view = h("run")
    assert view["report"]["ok"], (fid, metric, view["message"])
    return view
