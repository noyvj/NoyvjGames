"""Play the engine the way the page does, through `handle`."""

import json

import game
import solver
import wood
import woods


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("reset")
    h("difficulty", level=level)
    return h("open")


def route(wood_id):
    return solver.solve(wood.Wood(woods.BY_ID[wood_id]))


def clear(wood_id):
    out = h("wood", id=wood_id)
    assert out["ok"], out["message"]
    if out["wood"]["used"]:
        out = h("restore")
    for n in route(wood_id):
        out = h("light", n=n)
    assert out["wood"]["home"], (wood_id, out["message"])
    return out


def clear_all():
    out = None
    for wood_id in woods.ORDER:
        out = clear(wood_id)
    return out
