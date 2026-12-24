"""Anomaly Catalogue -- the comparer: it looks at a Last Survey frame and a Now frame and works out what differs and what kind of difference it is.

It lives in tools/ because only the tests run it: they run it over every room and require its answer to equal the room's declared list exactly, so nothing is hidden and nothing is undeclared."""

import scene

IMPOSSIBLE = {("drip", "up"), ("mirror", "other"), ("shadow", "lone"), ("pipe", "gap"), ("hanging", "nocord"), ("chair", "oneleg"),
              ("jars", "upside")}
LOOK = ("shape", "variant", "flip", "w", "h")


def classify(a, b, last, now):
    """a: the object in Last Survey or None; b: the object Now or None."""
    if a is None:
        if b["shape"] == "noise":
            return "sound"
        if (b["shape"], b["variant"]) in IMPOSSIBLE or not scene.supported(b, now):
            return "impossible"
        return "added"
    if b is None:
        return "missing"
    looks = any(a[k] != b[k] for k in LOOK)
    if looks and (b["shape"], b["variant"]) in IMPOSSIBLE:
        return "impossible"
    if scene.supported(a, last) and not scene.supported(b, now):
        return "impossible"
    if a["lit"] != b["lit"]:
        return "light"
    if looks:
        return "changed"
    if (a["x"], a["y"]) != (b["x"], b["y"]):
        return "moved"
    return None


def diff(last, now):
    """{object id: kind} for every object that differs between the two frames."""
    a_by = {obj["id"]: obj for obj in last}
    b_by = {obj["id"]: obj for obj in now}
    out = {}
    for oid in list(a_by) + [i for i in b_by if i not in a_by]:
        kind = classify(a_by.get(oid), b_by.get(oid), last, now)
        if kind:
            out[oid] = kind
    return out
