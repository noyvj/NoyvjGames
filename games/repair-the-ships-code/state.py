"""Repair the Ship's Code: what is remembered, and how a saved copy is checked on the way back in. Saved code is only ever text: nothing runs it
until the player presses Run."""

import levels
from sandbox_limits import MAX_SOURCE

SCHEMA = 1
MAX_COUNT = 10 ** 9
TALLY_KEYS = ("runs", "hints", "applied")
ID_LISTS = ("fixed", "clean", "unaided", "tidy")


def _int(value, low=0, high=MAX_COUNT, default=0):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def fresh():
    return {"current": levels.ORDER[0], "code": {}, "fixed": [], "clean": [], "unaided": [], "tidy": [], "rungs": {}, "attempt": {}, "green": {},
            "careful": 0, "tally": {k: 0 for k in TALLY_KEYS}}


def pack(state):
    """Only what differs from a fresh game, so old and new saves stay compatible. A fresh game saves as {}."""
    base = fresh()
    data = {}
    for key, value in state.items():
        if key == "tally":
            value = {k: v for k, v in value.items() if v}
            if value:
                data[key] = value
        elif value != base[key]:
            data[key] = dict(value) if type(value) is dict else (list(value) if type(value) is list else value)
    if data:
        data["schema"] = SCHEMA
    return data


def unpack(data):
    """A state from a saved dict, each field checked on its own; anything odd falls back to its default."""
    out = fresh()
    data = data if isinstance(data, dict) else {}
    if isinstance(data.get("current"), str) and data["current"] in levels.BY_ID:
        out["current"] = data["current"]
    for key in ID_LISTS:
        for lid in data.get(key) if isinstance(data.get(key), list) else []:
            if isinstance(lid, str) and lid in levels.BY_ID and lid not in out[key]:
                out[key].append(lid)
    for key in ("clean", "unaided", "tidy"):
        out[key] = [lid for lid in out[key] if lid in out["fixed"]]

    def table(key):
        raw = data.get(key) if isinstance(data.get(key), dict) else {}
        return {lid: value for lid, value in raw.items() if lid in levels.BY_ID}

    for lid, code in table("code").items():
        if isinstance(code, str) and len(code) <= MAX_SOURCE and code != levels.BY_ID[lid]["code"]:
            out["code"][lid] = code
    out["rungs"] = {lid: n for lid, n in ((k, _int(v, 1, 3)) for k, v in table("rungs").items()) if n}
    for lid, value in table("attempt").items():
        if isinstance(value, dict):
            entry = {"runs": _int(value.get("runs")), "rung": _int(value.get("rung"), 0, 3)}
            if entry["runs"] or entry["rung"]:
                out["attempt"][lid] = entry
    for lid, value in table("green").items():
        n = _int(value, 1, len(levels.BY_ID[lid]["tests"]))
        if n:
            out["green"][lid] = n
    out["careful"] = _int(data.get("careful"))
    tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
    out["tally"] = {k: _int(tally.get(k)) for k in TALLY_KEYS}
    return out
