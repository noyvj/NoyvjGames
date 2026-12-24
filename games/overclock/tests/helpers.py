"""Helpers for the Overclock tests: play a stored plan through `game.handle`."""

import json
from pathlib import Path

import game as entry

GAME_DIR = Path(__file__).resolve().parent.parent
PLANS = json.loads((GAME_DIR / "tools" / "plans.json").read_text(encoding="utf-8"))


def send(action, **more):
    request = dict(more)
    request["action"] = action
    reply = json.loads(entry.handle(json.dumps(request)))
    assert "error" not in reply, reply
    return reply


def fresh(level="normal"):
    send("difficulty", level=level)
    return send("reset")


def set_ring(ring):
    """Arrange the open ring to `ring` using only set and move, as a player would."""
    view = send("open")
    for slot, module in enumerate(ring):
        have = view["hangar"]["ring"]
        if have[slot] == module:
            continue
        later = [i for i in range(slot + 1, len(have)) if have[i] == module]
        if later:
            view = send("move", a=slot, b=later[0])
        else:
            if have.count(module) >= 2:                  # free a copy first
                spare = max(i for i, m in enumerate(have) if m == module)
                view = send("set", slot=spare, module="shield" if have.count("shield") < 2 else "coolant")
            view = send("set", slot=slot, module=module)
        assert view["hangar"]["ring"][slot] == module, view["message"]
    return view


def play_plan(sector, kind, level="normal"):
    """Start a sector and play the stored plan; returns the final view."""
    send("difficulty", level=level)
    view = send("start", sector=sector)
    for fight in PLANS[sector][kind]:
        view = set_ring(fight["ring"])
        assert view["phase"] == "refit", view["message"]
        view = send("engage")
        for swaps, overclock in fight["moves"]:
            for i in swaps:
                view = send("swap", slot=i)
            view = send("fire", overclock=bool(overclock))
    return view
