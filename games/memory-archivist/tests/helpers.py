"""Play the engine the way the page does, through `handle`."""

import json

import game
import memories


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("reset")
    h("difficulty", level=level)
    return h("open")


def solution(memory_id):
    return game.memory_of(memory_id).solution


def go(memory_id):
    out = h("memory", id=memory_id)
    assert out["ok"], out["message"]
    return out


def restore(memory_id):
    out = go(memory_id)
    for slot, scrap in enumerate(solution(memory_id)):
        out = h("place", scrap=scrap, slot=slot)
    assert out["memory"]["restored"], (memory_id, out["message"])
    return out


def restore_all():
    out = None
    for memory_id in memories.ORDER:
        out = restore(memory_id)
    return out
