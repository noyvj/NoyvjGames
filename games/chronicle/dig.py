"""Chronicle -- the dig site: one layer for each century of the set, the newest on top and older ones below.

Each layer hides one artefact for every moment of its century. Digging a layer's last artefact opens the one under it.
An artefact is labelled once its moment has been found in a puzzle; digging never adds to the archive. Where things
lie is a pure function of the set and the century, so there is no luck."""

import progress
from actions import _Bad
from core import S, SETS, _cur_set, _prog, event_start_text
from puzzle import Rng
from setdata import format_date, year_of

SHAPES = 4
MAX_DUG = 2000
ACTIONS = {}
READERS = {}


def layers(cset):
    """[(century, {tile: event id}, number of tiles)] from the top (newest) down."""
    by = {}
    for event_id in cset.event_order:
        by.setdefault(year_of(cset.events[event_id]) // 100 * 100, []).append(event_id)
    out = []
    for century in sorted(by, reverse=True):
        events = by[century]
        size = max(8, -(-len(events) * 2 // 4) * 4)
        rng = Rng("chronicle-dig|%s|%s|%d" % (cset.id, cset.version, century))
        out.append((century, dict(zip(rng.sample(range(size), len(events)), events)), size))
    return out


def _key(cset, century, tile):
    return "%s:%d:%d" % (cset.id, century, tile)


def _cleared(cset, century, finds):
    return all(_key(cset, century, t) in S["dug"] for t in finds)


def _act_dig(req):
    cset = _cur_set()
    open_layer = True
    for century, finds, size in layers(cset) if cset else []:
        if req.get("century") == century:
            tile = req.get("tile")
            if type(tile) is not int or not 0 <= tile < size:
                raise _Bad("No such square.")
            if not open_layer:
                raise _Bad("Find everything in the layer above first.")
            key = _key(cset, century, tile)
            if key in S["dug"]:
                return False
            S["dug"].add(key)
            if tile in finds:
                progress.record("dig", "%s:%s" % (cset.id, finds[tile]))
            return True
        open_layer = open_layer and _cleared(cset, century, finds)
    raise _Bad("No such layer.")


ACTIONS["dig"] = _act_dig


def view(cset):
    learned = _prog(cset.id)["learned"]
    out, open_layer, found_all, total_all = [], True, 0, 0
    for century, finds, size in layers(cset):
        tiles = []
        for t in range(size):
            tile = {"n": t, "dug": _key(cset, century, t) in S["dug"], "artefact": None}
            if tile["dug"] and t in finds:
                e = cset.events[finds[t]]
                known = finds[t] in learned
                tile["artefact"] = {"shape": e["seq"] % SHAPES, "title": e["title"] if known else None,
                                    "date_label": format_date(event_start_text(e)) if known else None}
            tiles.append(tile)
        found = sum(1 for t in tiles if t["artefact"])
        found_all, total_all = found_all + found, total_all + len(finds)
        out.append({"century": century, "label": "The %ds" % century, "open": open_layer, "found": found,
                    "total": len(finds), "tiles": tiles if open_layer else []})
        open_layer = open_layer and _cleared(cset, century, finds)
    return {"dig": {"layers": out, "found": found_all, "total": total_all}}


def saved():
    return {"dug": sorted(S["dug"])} if S["dug"] else {}


def merge(data):
    raw = data.get("dug") if isinstance(data.get("dug"), list) else []
    real = {set_id: {(c, t) for c, _finds, size in layers(SETS[set_id]) for t in range(size)} for set_id in SETS}
    for key in raw[:MAX_DUG]:
        parts = key.split(":") if isinstance(key, str) else []
        if (len(parts) == 3 and parts[0] in real and parts[1].isdigit() and parts[2].isdigit()
                and (int(parts[1]), int(parts[2])) in real[parts[0]]):
            S["dug"].add(key)
