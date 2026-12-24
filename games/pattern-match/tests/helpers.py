"""Play the engine the way the page does, through `handle`."""

import json

import game
import tapes


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh():
    h("reset")
    return h("open")


def clear(tape_id, pattern=None):
    h("tape", id=tape_id)
    return h("type", pattern=pattern or tapes.short_of(tapes.BY_ID[tape_id]))


def clear_all():
    out = None
    for tape_id in tapes.ORDER:
        out = clear(tape_id)
        assert out["tape"]["cleared_now"], (tape_id, out["message"])
    return out
