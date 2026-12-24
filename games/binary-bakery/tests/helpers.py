"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import game
import orders
import solver


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh():
    return h("reset")


def set_rows(answer):
    """Flip the current slip's switches until they match `answer`; returns the last view."""
    view = h("open")
    for r, row in enumerate(view["counter"]["rows"]):
        for i, tray in enumerate(row["trays"]):
            if int(tray["on"]) != answer[r][i]:
                view = h("flip", row=r, i=i)
                assert view["ok"], view["message"]
    return view


def serve(oid):
    """Take a slip, set its nearest right answer and ring the bell."""
    h("slip", id=oid)
    h("clear")
    order = orders.BY_ID[oid]
    set_rows(solver.nearest(order, orders.start(order)))
    view = h("ring")
    assert view["ok"], (oid, view["message"])
    return view


def serve_all():
    view = None
    for order in orders.ALL:
        view = serve(order["id"])
    return view
