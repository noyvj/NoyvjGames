"""Play the engine the way the page does, through `handle`."""

import json

import challenges
import game
import hints
from parts import SLOTS


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("reset")
    h("difficulty", level=level)
    return h("open")


def fit(code):
    out = None
    for slot in range(len(SLOTS)):
        h("fit", slot=slot, part=-1 if code[slot] == "-" else int(code[slot]))
    out = h("open")
    assert out["challenge"]["code"] == code, out["challenge"]["code"]
    return out


def run(cid, code):
    out = h("challenge", id=cid)
    assert out["ok"], out["message"]
    fit(code)
    return h("run")


def pass_challenge(cid):
    out = run(cid, hints.answer(challenges.BY_ID[cid]))
    assert out["challenge"]["passed"], (cid, out["message"])
    return out


def pass_all():
    out = None
    for cid in challenges.ORDER:
        out = pass_challenge(cid)
    return out
