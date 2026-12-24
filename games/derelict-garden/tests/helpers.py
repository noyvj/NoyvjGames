"""Play the engine the way the page does, through `handle`."""

import json

import game
import sections


def h(action, **extra):
    return json.loads(game.handle(json.dumps(dict(extra, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    h("reset")
    return h("open")


def place_all(section_id, skip=()):
    """Set the stored layout of a section down piece by piece."""
    out = h("section", id=section_id)
    for cell, item in sections.BY_ID[section_id]["answer"].items():
        if cell in skip or out["section"]["cells"][cell]["item"] == item:
            continue
        out = h("place", item=item, cell=cell)
        assert out["ok"], (section_id, cell, item, out["message"])
    return out


def restore_all():
    out = None
    for section_id in sections.ORDER:
        out = place_all(section_id)
        assert out["section"]["restored"], section_id
    return out


def free_square(section_id, item="lamp"):
    """A floor square the stored layout leaves empty."""
    import rules
    board = sections.BY_ID[section_id]
    return next(c for c in range(board["size"] ** 2) if c not in board["answer"] and rules.accepts(board, c, item))
