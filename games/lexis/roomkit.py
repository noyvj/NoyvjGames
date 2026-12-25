"""Lexis -- the little that side rooms share. A room module has ID, TITLE, BLURB, NEEDS (the planet whose
contact opens it, or None) and view(ctx), act(ctx, op, request), progress(ctx); a room that saves also has
clean(raw) and merge(mine, theirs). rooms.py lists them."""

from dataclasses import dataclass

from glyphs import COMPONENT_PATHS, MARKER_PATHS


@dataclass
class Ctx:
    """What a room may read: the state, the three worlds and the curricula."""

    state: object
    station: object
    tray: object
    stock: object
    scenes: dict


def done_ids(ctx, room):
    return set((ctx.state.rooms.get(room) or {}).get("done", ()))


def mark_done(ctx, room, item):
    data = ctx.state.rooms.setdefault(room, {})
    if item not in data.setdefault("done", []):
        data["done"] = sorted(data["done"] + [item])


def clean_done(raw, allowed):
    """{"done": [ids]} keeping only ids that exist, or None."""
    listed = raw.get("done") if isinstance(raw, dict) else None
    done = sorted({x for x in listed if isinstance(x, str) and x in allowed}) if isinstance(listed, list) else []
    return {"done": done} if done else None


def merge_done(mine, theirs):
    return {"done": sorted(set(mine.get("done", ())) | set(theirs.get("done", ())))}


_PARTS, _MARKS = "kmtou", "pnq"


def drawn(token):
    """One word of a message for the page to draw: {"marks": "0101"} for a number or beacon word, or
    {"paths": [...], "label": ...} for a sign. Labels name shapes by place in a list, never by meaning."""
    if token and set(token) <= set("01"):
        return {"marks": token, "label": " ".join("long" if m == "1" else "short" for m in token)}
    paths, names = [], []
    for code in token:
        if code in COMPONENT_PATHS:
            paths.append(COMPONENT_PATHS[code])
            names.append("part %d" % (_PARTS.index(code) + 1))
        elif code in MARKER_PATHS:
            paths.append(MARKER_PATHS[code])
            names.append("small sign %d" % (_MARKS.index(code) + 1))
    return {"paths": paths, "label": ", ".join(names)}
