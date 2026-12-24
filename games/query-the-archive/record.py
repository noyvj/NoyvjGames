"""Query the Archive -- what the player has done: the only thing that is saved. A fresh record saves as {}. Loading checks every field on its own and
never runs a saved query: a query only runs when the player presses Search."""

import achievements
import archive
import drawer
import guard
import slips

SCHEMA = 1
MAX_COUNT = 10 ** 9
DESK = "desk"
ID_LISTS = ("clean", "unaided", "tidy")          # slips filed cleanly / without hints / with a short query
COUNT_MAPS = ("miss", "helped", "rungs")         # wrong tables this attempt / hint rungs open this attempt / most rungs ever opened


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _text(value):
    return value if isinstance(value, str) and len(value) <= guard.MAX_LENGTH else ""


def fresh():
    return {"current": slips.IDS[0], "filed": {}, "clean": [], "unaided": [], "tidy": [], "miss": {}, "helped": {}, "rungs": {}, "drafts": {},
            "clauses": [], "tables": [], "searches": 0, "refused": False}


def to_dict(record):
    """Only what differs from a fresh record is written."""
    data = {}
    if record["current"] != slips.IDS[0]:
        data["current"] = record["current"]
    for key in ("filed", "drafts") + COUNT_MAPS:
        kept = {k: v for k, v in sorted(record[key].items()) if v}
        if kept:
            data[key] = kept
    for key in ID_LISTS + ("clauses", "tables"):
        if record[key]:
            data[key] = list(record[key])
    if record["searches"]:
        data["searches"] = record["searches"]
    if record["refused"]:
        data["refused"] = True
    earned = achievements.earned(achievements.facts(record))
    if earned:
        data["achievements_earned"] = earned          # for the hub's dashboard; written, never read back
    if data:
        data["schema"] = SCHEMA
    return data


def _dict(data, key):
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def _list(data, key):
    value = data.get(key)
    return value if isinstance(value, list) else []


def from_dict(data):
    record = fresh()
    data = data if isinstance(data, dict) else {}
    current = data.get("current")
    if isinstance(current, str) and (current == DESK or current in slips.BY_ID):
        record["current"] = current
    record["filed"] = {k: _text(v) for k, v in _dict(data, "filed").items() if k in slips.BY_ID and _text(v)}
    record["drafts"] = {k: _text(v) for k, v in _dict(data, "drafts").items() if (k == DESK or k in slips.BY_ID) and _text(v)}
    for key in ID_LISTS:
        wanted = [i for i in _list(data, key) if isinstance(i, str)]
        record[key] = [i for i in slips.IDS if i in wanted and i in record["filed"]]
    record["miss"] = {k: _int(v, 1) for k, v in _dict(data, "miss").items() if k in slips.BY_ID and _int(v, 1)}
    for key in ("helped", "rungs"):
        record[key] = {k: _int(v, 1, 3) for k, v in _dict(data, key).items() if k in slips.BY_ID and _int(v, 1, 3)}
    words = [w for w in _list(data, "clauses") if isinstance(w, str)]
    record["clauses"] = [n for n in drawer.NAMES if n in words]
    names = [t for t in _list(data, "tables") if isinstance(t, str)]
    record["tables"] = [t for t in archive.TABLES if t in names]
    record["searches"] = _int(data.get("searches"), default=0)
    record["refused"] = data.get("refused") is True
    return record
