"""Lexis -- the saved extras that sit beside the five planets (crew talks and the side rooms).

Each extra owns one value under `state.rooms[<name>]`, saved only once it holds something. Its module gives
`clean(raw)` (a value or None, never raising) and `merge(mine, theirs)` (never losing what is already here).
Nothing here ever changes a planet, a scene or a puzzle of the main game.
"""

import room_bases
import room_courier
import room_crate
import room_filter
import room_guardian
import room_listen
import room_machine
import room_message
import room_mural
import room_pair
import room_paths
import room_shelf
import room_sketches
import room_spectrum
import room_tiles
import talks

ROOMS = {m.ID: m for m in (room_shelf, room_bases, room_tiles, room_paths, room_filter, room_spectrum, room_machine,
                              room_listen, room_courier, room_guardian,
                              room_mural, room_crate, room_sketches,
                              room_pair, room_message)}
STORES = {"talks": talks, **{name: m for name, m in ROOMS.items() if hasattr(m, "clean")}}

NEEDS_WORDS = {"pulse": "planet 1", "compound": "planet 2", "bridge": "planet 3"}


def saved(state):
    """The part of the save that belongs to the extras (empty until something was done)."""
    return {name: value for name, value in state.rooms.items() if value}


def load(state, raw):
    """Merge a saved `rooms` object into the state, one extra at a time."""
    if not isinstance(raw, dict):
        return
    for name, module in STORES.items():
        theirs = module.clean(raw.get(name))
        if theirs:
            mine = state.rooms.get(name)
            state.rooms[name] = module.merge(mine, theirs) if mine else theirs


def _locked(ctx, module):
    need = module.NEEDS
    if need and not ctx.state.contact.get(need):
        return "Opens after contact with %s." % NEEDS_WORDS[need]
    return ""


def listing(ctx):
    out = []
    for name, module in ROOMS.items():
        done, total = module.progress(ctx)
        out.append({"id": name, "title": module.TITLE, "blurb": module.BLURB, "locked": _locked(ctx, module),
                    "done": done, "total": total, "story": bool(getattr(module, "STORY", False))})
    return out


def handle(ctx, request):
    """{"action": "room"} lists the rooms; with "room" it opens one; with "op" as well it does something there."""
    module = ROOMS.get(str(request.get("room", "")))
    answer = {"room": None, "result": None}
    if module and not _locked(ctx, module):
        if request.get("op"):
            answer["result"] = module.act(ctx, str(request["op"]), request)
        answer["room"] = dict(module.view(ctx), id=module.ID, title=module.TITLE, blurb=module.BLURB)
    answer["rooms"] = listing(ctx)
    return answer
