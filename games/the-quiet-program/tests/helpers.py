"""Play the engine the way the page does, through `handle`."""

import json

import evenings
import game


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("reset")
    h("difficulty", level=level)
    return h("open")


def beats(eid):
    """The stored fewest-lines plan of an Evening."""
    return evenings.BY_ID[eid]["ref"]


def play(eid, plan_beats):
    out = h("evening", id=eid)
    if out["evening"]["beat"] > 1 or out["evening"]["pending"]:
        out = h("restore")
    for lines in plan_beats:
        for token in lines:
            out = h("say", token=token)
            assert out["ok"], (eid, token, out["message"])
        out = h("send")
        assert out["ok"], (eid, out["message"])
    return out


def deliver(eid):
    out = play(eid, beats(eid))
    assert out["evening"]["result"]["grade"] == "delivered", (eid, out["message"])
    return out


def deliver_all():
    out = None
    for eid in evenings.ORDER:
        out = deliver(eid)
    return out
