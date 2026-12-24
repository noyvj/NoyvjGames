"""The receipts of days already lived: who, which day, the stars and the lines the debrief said, newest last. Only the most
recent thirty are kept. A save made before this has none, and nothing else depends on them."""

import runs
import world
from world import S, number

KEPT = 30
LINES = 6


def _load(data):
    if not isinstance(data, list):
        return None
    out = []
    for item in data[-KEPT:]:
        if not isinstance(item, dict):
            continue
        day, stars = number(item.get("day"), 1, 10 ** 6), number(item.get("stars"), 1, 3)
        name, lines = item.get("name"), item.get("lines")
        if day and stars and isinstance(name, str) and len(name) < 40 and isinstance(lines, list):
            out.append({"name": name, "day": day, "stars": stars,
                        "lines": [t for t in lines[:LINES] if isinstance(t, str) and len(t) < 300]})
    return out


world.keep("receipts", list, _load)


def after_run(char, run, before, day, report):
    """Added last (by game.py), so the lines are everything the debrief will show."""
    lines = (list(report.get("lines", ())) + list(report.get("meanwhile", ())))[:LINES]
    S["receipts"] = (S["receipts"] + [{"name": runs.name_of(char), "day": report["day"], "stars": report["stars"],
                                      "lines": lines}])[-KEPT:]


def view_part(view, char, run):
    view["receipts"] = list(reversed(S["receipts"])) if "receipts" in S.get("want", ()) else None
