"""Shared helpers for the engine tests."""

import json

import game


def ask(g, **request):
    """Send one request to a Game the way the page does, through JSON."""
    return json.loads(json.dumps(g.dispatch(json.loads(json.dumps(request)))))


def fresh():
    return game.Game()


def best_pad(view, kind="thorn"):
    """The empty plinth that reaches most of the coming way."""
    empty = [p for p in view["pads"] if p["tower"] is None]
    return max(empty, key=lambda p: (p["cover"][kind], -p["cell"]))


def defend(g, kind="thorn"):
    """Buy the cheapest sensible defence until the gold runs out (towers first, then upgrades on the best-placed)."""
    view = ask(g, action="open")
    while True:
        cost = next(s["cost"] for s in view["shop"] if s["id"] == kind)
        if view["run"]["gold"] >= cost and any(p["tower"] is None and p["cover"][kind] > 0 for p in view["pads"]):
            view = ask(g, action="build", pad=best_pad(view, kind)["cell"], kind=kind)
            continue
        ups = [p for p in view["pads"] if p["tower"] and p["tower"]["upgrade_cost"] is not None and p["tower"]["upgrade_cost"] <= view["run"]["gold"]]
        if not ups:
            return view
        view = ask(g, action="upgrade", pad=max(ups, key=lambda p: p["tower"]["cover"])["cell"])
