"""Chronicle -- study tools around the puzzles: the "Timeline so far" lanes, one card's evidence, the jump list, notes,
bookmarks and highlights. Only what the player has found is ever given out here: a moment not yet placed has no date and
no source titles (a title can give the year away), only the names of its publishers."""

from core import HELP, S, SETS, SET_ORDER, _claim_view, _prog, event_start_text, known_set
from setdata import format_date, parse_date

MAIN_LANE = "set"
NOTE_MAX = 500
NOTES_PER_SET = 200
MARKS_PER_PASSAGE = 40
PINS_MAX = 200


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
    if not isinstance(event_id, str) or event_id not in cset.events:
        return None
    found = event_id in _prog(cset.id)["learned"]
    sources = _date_sources(cset, event_id)
    out = {"id": event_id, "title": cset.events[event_id]["title"], "found": found,
           "publishers": sorted({s["institution"] for s in sources})}
    if found:
        out["date_label"] = format_date(event_start_text(cset.events[event_id]))
        out["sources"] = sources
    return out


def index():
    """Everything the jump list can go to: every set, and the moments and people already found in each."""
    out = []
    for set_id in SET_ORDER:
        cset = SETS[set_id]
        out.append({"kind": "set", "set": set_id, "id": set_id, "title": cset.title, "sub": "Set"})
        learned = _prog(set_id)["learned"]
        for event_id in cset.event_order:
            if event_id in learned:
                out.append({"kind": "event", "set": set_id, "id": event_id, "title": cset.events[event_id]["title"],
                            "sub": "%s, %s" % (format_date(event_start_text(cset.events[event_id])), cset.title)})
        for person in sorted(HELP.people_found(set_id), key=lambda x: cset.people[x]["name"]):
            out.append({"kind": "person", "set": set_id, "id": person, "title": cset.people[person]["name"],
                        "sub": "Person, %s" % cset.title})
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


# ---- highlights on a whose-account passage (character ranges, kept in the save)


def _passage_text(cset, key):
    account_id, _, passage_id = str(key).partition("/")
    a = cset.account(account_id)
    for passage in (a["passages"] if a else []):
        if passage["id"] == passage_id:
            return passage["text"]
    return None


def _join(ranges):
    """Sorted ranges with the overlapping or touching ones made one."""
    out = []
    for start, end in sorted(ranges):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out[:MARKS_PER_PASSAGE]


def _clean_range(text, raw):
    if not (isinstance(raw, (list, tuple)) and len(raw) == 2 and all(type(v) is int for v in raw)):
        return None
    start, end = raw
    return [start, end] if 0 <= start < end <= len(text) else None


def mark_add(cset, key, start, end):
    text = _passage_text(cset, key)
    if text is None or cset.account(key.partition("/")[0])["event"] not in _prog(cset.id)["learned"]:
        return "You have not opened that passage yet."
    span = _clean_range(text, [start, end])
    if span is None:
        return "Choose some words inside the passage."
    marks = S["marks"].setdefault(cset.id, {})
    marks[key] = _join(marks.get(key, []) + [span])
    return None


def mark_remove(cset, key, number):
    ranges = S["marks"].get(cset.id, {}).get(key, [])
    if type(number) is not int or not 0 <= number < len(ranges):
        return "No such highlight."
    ranges.pop(number)
    if not ranges:
        del S["marks"][cset.id][key]
        if not S["marks"][cset.id]:
            del S["marks"][cset.id]
    return None


def marks_view(cset):
    return {k: [list(r) for r in v] for k, v in S["marks"].get(cset.id, {}).items()}


# ---- bookmarked cards: a moment, a statement or a passage


def _pin_kind(cset, ident):
    if not isinstance(ident, str):
        return None
    if ident in cset.events:
        return "moment"
    if ident in cset.claims:
        return "statement"
    return "passage" if _passage_text(cset, ident) is not None else None


def pin(cset, ident):
    """Bookmark a card, or remove the bookmark if it is already there; returns an error sentence or None."""
    if _pin_kind(cset, ident) is None:
        return "That card cannot be bookmarked."
    entry = {"set": cset.id, "id": ident}
    if entry in S["pins"]:
        S["pins"].remove(entry)
    elif len(S["pins"]) >= PINS_MAX:
        return "The list holds 200 bookmarks. Remove one first."
    else:
        S["pins"].append(entry)
    return None


def pins_view():
    out = []
    for entry in S["pins"]:
        cset, ident = SETS.get(entry["set"]), entry["id"]
        kind = _pin_kind(cset, ident) if cset else None
        if kind is None:
            continue
        row = {"set": cset.id, "set_title": cset.title, "id": ident, "kind": kind, "date_label": None}
        if kind == "moment":
            row["title"] = cset.events[ident]["title"]
            if ident in _prog(cset.id)["learned"]:
                row["date_label"] = format_date(event_start_text(cset.events[ident]))
        else:
            row["title"] = cset.claims[ident]["text"] if kind == "statement" else _passage_text(cset, ident)
        out.append(row)
    return out


# ---- the save: only what is not empty


def saved():
    out = {}
    if S["notes"]:
        out["notes"] = {k: [dict(n) for n in v] for k, v in sorted(S["notes"].items())}
    if S["marks"]:
        out["marks"] = {k: {p: [list(r) for r in v] for p, v in sorted(m.items())} for k, m in sorted(S["marks"].items())}
    if S["pins"]:
        out["pins"] = [dict(e) for e in S["pins"]]
    return out


def merge(data):
    """Union saved notes, highlights and bookmarks into the state; anything malformed is dropped."""
    notes = data.get("notes") if isinstance(data.get("notes"), dict) else {}
    for set_id, raw in list(notes.items())[:50]:
        if set_id not in SETS or not isinstance(raw, list):
            continue
        for item in raw[:NOTES_PER_SET]:
            note = _clean_note(SETS[set_id], item)
            if note is not None:
                note_add(SETS[set_id], note["text"], note.get("claim"))
    marks = data.get("marks") if isinstance(data.get("marks"), dict) else {}
    for set_id, raw in list(marks.items())[:50]:
        if set_id not in SETS or not isinstance(raw, dict):
            continue
        for key, ranges in list(raw.items())[:200]:
            text = _passage_text(SETS[set_id], key)
            if text is None or not isinstance(ranges, list):
                continue
            clean = [r for r in (_clean_range(text, x) for x in ranges[:MARKS_PER_PASSAGE]) if r]
            if clean:
                held = S["marks"].setdefault(set_id, {})
                held[key] = _join(held.get(key, []) + clean)
    pins = data.get("pins") if isinstance(data.get("pins"), list) else []
    for entry in pins[:PINS_MAX]:
        if not isinstance(entry, dict) or not known_set(entry.get("set")):
            continue
        cset = SETS[entry["set"]]
        if _pin_kind(cset, entry.get("id")) and {"set": cset.id, "id": entry["id"]} not in S["pins"] and len(S["pins"]) < PINS_MAX:
            S["pins"].append({"set": cset.id, "id": entry["id"]})
