"""Chronicle -- study tools around the puzzles: the "Timeline so far" lanes, one card's evidence, the jump list, notes,
bookmarks and highlights. Only what the player has found is ever given out here: a moment not yet placed has no date and
no source titles (a title can give the year away), only the names of its publishers."""

from core import HELP, S, SETS, SET_ORDER, _claim_view, _prog, event_start_text
from setdata import format_date, parse_date

MAIN_LANE = "set"
NOTE_MAX = 500
NOTES_PER_SET = 200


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


# ---- notes (kept in the save)


def _clean_note(cset, raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("text"), str):
        return None
    text = raw["text"].strip()[:NOTE_MAX]
    if not text:
        return None
    note = {"text": text}
    if isinstance(raw.get("claim"), str) and raw["claim"] in cset.claims:
        note["claim"] = raw["claim"]
    return note


def note_add(cset, text, claim_id=None):
    """Add a note to a set; returns an error sentence, or None when it was saved."""
    note = _clean_note(cset, {"text": text, "claim": claim_id})
    if note is None:
        return "Write something first."
    notes = S["notes"].setdefault(cset.id, [])
    if note in notes:
        return "That note is already there."
    if len(notes) >= NOTES_PER_SET:
        return "This set has its full 200 notes. Delete one first."
    notes.append(note)
    return None


def note_delete(cset, number):
    notes = S["notes"].get(cset.id, [])
    if isinstance(number, bool) or not isinstance(number, int) or not 0 <= number < len(notes):
        return "No such note."
    notes.pop(number)
    if not notes:
        del S["notes"][cset.id]
    return None


def notes_view():
    out = []
    for set_id in SET_ORDER:
        cset = SETS[set_id]
        for n, note in enumerate(S["notes"].get(set_id, [])):
            claim = cset.claims.get(note.get("claim"))
            out.append({"set": set_id, "set_title": cset.title, "n": n, "text": note["text"],
                        "claim": note.get("claim"), "about": claim["text"] if claim else None})
    return out


# ---- the save: only what is not empty


def saved():
    out = {}
    if S["notes"]:
        out["notes"] = {k: [dict(n) for n in v] for k, v in sorted(S["notes"].items())}
    return out


def merge(data):
    """Union saved notes into the state; anything malformed is dropped."""
    notes = data.get("notes") if isinstance(data.get("notes"), dict) else {}
    for set_id, raw in list(notes.items())[:50]:
        if set_id not in SETS or not isinstance(raw, list):
            continue
        for item in raw[:NOTES_PER_SET]:
            note = _clean_note(SETS[set_id], item)
            if note is not None:
                note_add(SETS[set_id], note["text"], note.get("claim"))
