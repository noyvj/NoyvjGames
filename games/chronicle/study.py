"""Chronicle -- study tools around the puzzles: the "Timeline so far" lanes, one card's evidence, the jump list, notes,
bookmarks and highlights. Only what the player has found is ever given out here: a moment not yet placed has no date and
no source titles (a title can give the year away), only the names of its publishers."""

from core import HELP, S, SETS, SET_ORDER, _claim_view, _prog, event_start_text
from setdata import format_date, parse_date

MAIN_LANE = "set"


def _date_sources(cset, event_id):
    claim = cset.date_claim(event_id)
    return _claim_view(cset, claim)["sources"] if claim else []


def lanes(cset):
    """Every found moment of one set in date order, each with its lane: the set's own moments, or the region of a
    moment that happened elsewhere."""
    learned = _prog(cset.id)["learned"]
    rows = []
    for event_id in cset.event_order:
        if event_id not in learned:
            continue
        e = cset.events[event_id]
        y, m, d = parse_date(event_start_text(e).split("/")[0])
        lane = MAIN_LANE if e["kind"] == "event" else (e.get("region") or "Elsewhere")
        rows.append({"id": event_id, "title": e["title"], "kind": e["kind"], "lane": lane, "year": y,
                     "sort": [y, m or 0, d or 0], "date_label": format_date(event_start_text(e)),
                     "sources": _date_sources(cset, event_id)})
    rows.sort(key=lambda r: (r["sort"], r["id"]))
    return {"set": cset.id, "title": cset.title, "rows": rows,
            "lanes": sorted({r["lane"] for r in rows if r["lane"] != MAIN_LANE}),
            "total": len(cset.events)}


def card(cset, event_id):
    """One moment's evidence for the hover card. Found: the date and the date claim's sources. Not found yet: only the
    names of the publishers behind it, so a puzzle's answer is never given away."""
    if event_id not in cset.events:
        return None
    found = event_id in _prog(cset.id)["learned"]
    sources = _date_sources(cset, event_id)
    out = {"id": event_id, "title": cset.events[event_id]["title"], "found": found,
           "publishers": sorted({s["institution"] for s in sources})}
    if found:
        out["date_label"] = format_date(event_start_text(cset.events[event_id]))
        out["sources"] = sources
    return out
