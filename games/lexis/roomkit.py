"""Lexis -- the little that side rooms share. A room module has ID, TITLE, BLURB, NEEDS (the planet whose
contact opens it, or None) and view(ctx), act(ctx, op, request), progress(ctx); a room that saves also has
clean(raw) and merge(mine, theirs). rooms.py lists them."""

from dataclasses import dataclass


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


def signs(codes, paths):
    """The stroke paths of a sign's parts, for the page to draw without ever seeing a letter's meaning."""
    return [paths[c] for c in codes]
