"""Play the engine the way the page does, through `handle`."""

import json

import bench as benches
import game
import messages


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh():
    h("reset")
    return h("open")


def solve(mid):
    """Tune to a message and decode it with the right decoders, settings and reading, through the engine's own actions, then file it."""
    msg = messages.BY_ID[mid]
    h("jump", id=mid)
    for slot, (name, setting) in enumerate(messages.solution_steps(msg), 1):
        h("decoder", slot=slot, name=name)
        if setting:
            h("setting", slot=slot, **setting)
    text = messages.reading_text(msg)
    for i in benches.readable_index(msg):
        h("read", i=i, letter=text[i], all=True)
    return h("file")


def solve_all():
    out = None
    for mid in messages.ORDER:
        out = solve(mid)
        assert out["verdict"] and out["verdict"]["kind"] == "filed", (mid, out["message"])
    return out
