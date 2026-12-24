"""Anomaly Catalogue -- the 24 rooms in order, and what each anomaly is."""

import rooms_1
import rooms_2
import rooms_3
import rooms_4
import rooms_5
import rooms_6
import scene
import words

FLOOR_NAMES = {1: "Lobby", 2: "Canteen", 3: "Control", 4: "Dormitory", 5: "Greenhouse", 6: "The Sublevel"}
ALL = rooms_1.ROOMS + rooms_2.ROOMS + rooms_3.ROOMS + rooms_4.ROOMS + rooms_5.ROOMS + rooms_6.ROOMS
BY_ID = {r["id"]: r for r in ALL}
ORDER = tuple(r["id"] for r in ALL)
NUMBER = {rid: i + 1 for i, rid in enumerate(ORDER)}
OPEN_AT = 3                       # a floor opens when this many rooms of the floor below are surveyed
_CACHE = {}


def anomalies(rid):
    """The room's anomalies in their declared order: id, kind, note, name, shape, the tappable boxes and the catalogue number."""
    if rid not in _CACHE:
        rm = BY_ID[rid]
        last, now = scene.frames(rm)
        a_by = {obj["id"]: obj for obj in last}
        b_by = {obj["id"]: obj for obj in now}
        first = FIRST_NUMBER[rid]
        out = []
        for i, change in enumerate(rm["changes"]):
            a, b = a_by.get(change["id"]), b_by.get(change["id"])
            rects = [scene.hit_rect(obj) for obj in (a, b) if obj is not None]
            rects = [r for n, r in enumerate(rects) if r not in rects[:n]]
            shown = b or a
            out.append({"id": change["id"], "kind": change["kind"], "note": change["note"], "shape": shown["shape"],
                        "name": words.name(shown["shape"]), "rects": rects, "number": first + i, "room": rid, "last": a, "now": b})
        _CACHE[rid] = tuple(out)
    return _CACHE[rid]


def _numbers():
    out, n = {}, 1
    for rm in ALL:
        out[rm["id"]] = n
        n += len(rm["changes"])
    return out, n - 1


FIRST_NUMBER, TOTAL = _numbers()


def on_floor(floor):
    return tuple(r["id"] for r in ALL if r["floor"] == floor)


def everything():
    """Every anomaly of the building, in catalogue order."""
    return [a for rid in ORDER for a in anomalies(rid)]
