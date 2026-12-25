"""The optional check-in: bed and waking times, three 1-to-5 answers, four plain tags and a one-line note, kept ONLY on the player's device.

Separate from the game on purpose. It imports no game state (only the pure drawing and clock helpers), game.py never imports it, and the
page loads it only after the player turns the check-in on. It remembers nothing between calls: the page passes in the text it keeps under
its own browser storage key and writes the returned store back to that key. Nothing here is ever part of get_state().

Mirror mode and the Rhythm extra only change what is drawn. They never change a day, a score or a save, so nothing worked out from a
check-in can leave the device inside one."""

import json
import re

import curve
import render
from blocks import clock

SCHEMA = 1
TOGGLES = ("enabled", "mirror", "rhythm", "paused")
TAGS = ("stress", "exercise", "caffeine", "screen-late")
SCALES = (
    ("sleep_q", "Sleep", ("Rough", "So-so", "Okay", "Good", "Lovely")),
    ("mood", "Mood", ("Low", "Flat", "Okay", "Good", "Bright")),
    ("energy", "Energy", ("Empty", "Slow", "Okay", "Lively", "Buzzing")),
)
NOTE_LIMIT = 140
MAX_ENTRIES = 4000
MAX_FILE = 1000000
RECENT = 7                  # mirror mode and the Rhythm extra look at the last seven check-ins (not calendar days: gaps cost nothing)
NEEDED = 3                  # waking times needed before the Rhythm extra shows
BONUS_CAP = 10
LISTED = 14
DATE_RE = re.compile(r"\A(\d{4})-(\d\d)-(\d\d)\Z", re.ASCII)
TIME_RE = re.compile(r"\A([01]\d|2[0-3]):[0-5]\d\Z", re.ASCII)
CSV_HEAD = ("date", "bed", "wake", "sleep_quality", "mood", "energy", "tags", "note")


def valid_date(value):
    found = DATE_RE.match(value) if isinstance(value, str) else None
    if not found:
        return False
    year, month, day = (int(x) for x in found.groups())
    if not (2000 <= year <= 2199 and 1 <= month <= 12):
        return False
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[month - 1]
    return 1 <= day <= days


def clean_entry(data):
    """One day's answers with anything odd left out, or None if nothing is left."""
    if not isinstance(data, dict):
        return None
    out = {}
    for key in ("bed", "wake"):
        value = data.get(key)
        if isinstance(value, str) and TIME_RE.match(value):
            out[key] = value
    for key, _label, _words in SCALES:
        value = data.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 5:
            out[key] = value
    tags = data.get("tags")
    if isinstance(tags, list):
        kept = [t for t in TAGS if t in tags]
        if kept:
            out["tags"] = kept
    note = data.get("note")
    if isinstance(note, str):
        note = " ".join("".join(c if c.isprintable() else " " for c in note).split())[:NOTE_LIMIT].strip()
        if note:
            out["note"] = note
    return out or None


def clean_entries(data):
    out = {}
    if isinstance(data, dict):
        for date in sorted((d for d in data if valid_date(d)), reverse=True):
            entry = clean_entry(data[date])
            if entry and len(out) < MAX_ENTRIES:
                out[date] = entry
    return out


def empty_store():
    return {"schema": SCHEMA, "enabled": False, "mirror": False, "rhythm": False, "paused": False, "entries": {}}


def load_store(text):
    store = empty_store()
    try:
        data = json.loads(text) if text else {}
    except (TypeError, ValueError, RecursionError):
        return store
    if not isinstance(data, dict):
        return store
    for key in TOGGLES:
        store[key] = data.get(key) is True
    store["entries"] = clean_entries(data.get("entries"))
    return store


def _minutes(text):
    return int(text[:2]) * 60 + int(text[3:])


def _latest(entries, field):
    return [entries[d][field] for d in sorted(entries, reverse=True) if field in entries[d]][:RECENT]


def rhythm_bonus(entries):
    """0 to 10 from how close together the recent waking (and bed) times are, or None with fewer than three waking times."""
    wakes = [_minutes(t) for t in _latest(entries, "wake")]
    if len(wakes) < NEEDED:
        return None
    gaps = []
    for times in (wakes, [_minutes(t) for t in _latest(entries, "bed")]):
        if len(times) >= NEEDED:
            middle = curve.mean_time(times)
            gaps.append(sum(curve.gap(t, middle) for t in times) / len(times))
    spread = sum(gaps) / len(gaps)
    return max(0, min(BONUS_CAP, int(round(BONUS_CAP * (1 - spread / 120.0)))))


def effects(store, shown):
    """What the check-in adds to the picture of the player's own character. Drawing only."""
    out = {"wake": None, "marker": "", "mood": None, "bonus": None, "meter": None, "lines": []}
    if not (store["enabled"] and not store["paused"] and isinstance(shown, dict) and shown.get("char") == "you"):
        return out
    entries = store["entries"]
    if store["mirror"]:
        wakes = _latest(entries, "wake")
        if wakes:
            wake = (curve.mean_time([_minutes(t) for t in wakes]) + 2) // 5 * 5 % curve.DAY
            a, b = render.point(wake, render.BLOCK_IN - 18), render.point(wake, render.BLOCK_IN - 3)
            out["wake"] = wake
            out["marker"] = ('<line class="us-you us-you-wake" x1="%s" y1="%s" x2="%s" y2="%s">'
                             "<title>Around when you have been waking: %s</title></line>" % (a + b + (clock(wake),)))
            out["lines"].append("Your character woke up a bit like you did: the dashed mark inside the ring is %s, from your recent "
                                "check-ins. Their own clock is not changed." % clock(wake))
        else:
            out["lines"].append("Mirror mode is on. A check-in with a waking time puts a mark on the ring.")
        moods = _latest(entries, "mood")
        if moods:
            out["mood"] = int(sum(moods) / float(len(moods)) + 0.5)
            out["lines"].append("The rim round the portrait takes the colour of your recent mood answers (%s)."
                                % SCALES[1][2][out["mood"] - 1])
    if store["rhythm"]:
        bonus = rhythm_bonus(entries)
        rhythm = shown.get("rhythm")
        if bonus is None:
            out["lines"].append("The Rhythm extra appears once three check-ins have a waking time.")
        elif not bonus:
            out["bonus"] = 0
            out["lines"].append("Rhythm from check-ins: nothing extra just now.")
        elif isinstance(rhythm, int) and 0 <= rhythm <= 100:
            out["bonus"] = bonus
            out["meter"] = [rhythm, min(100, rhythm + bonus)]
            out["lines"].append("Rhythm from check-ins: +%d, the dashed stretch on the Rhythm meter (%d with it). Stars, pay and saves "
                                "stay as they are." % (bonus, out["meter"][1]))
    return out


def words_for(entry):
    parts = []
    if "bed" in entry:
        parts.append("bed %s" % entry["bed"])
    if "wake" in entry:
        parts.append("woke %s" % entry["wake"])
    for key, label, words in SCALES:
        if key in entry:
            parts.append("%s: %s" % (label.lower(), words[entry[key] - 1]))
    parts += entry.get("tags", [])
    if "note" in entry:
        parts.append("\u201c%s\u201d" % entry["note"])
    return ", ".join(parts)


def _cell(value):
    text = str(value)
    if text[:1] in ("=", "+", "-", "@"):
        text = "'" + text          # a spreadsheet must read a note as words, never as a formula
    return '"%s"' % text.replace('"', '""')


def export_text(entries, kind):
    if kind == "csv":
        rows = [",".join(CSV_HEAD)]
        for date in sorted(entries):
            e = entries[date]
            values = [date, e.get("bed", ""), e.get("wake", ""), e.get("sleep_q", ""), e.get("mood", ""), e.get("energy", ""),
                      " ".join(e.get("tags", [])), e.get("note", "")]
            rows.append(",".join(_cell(v) for v in values))
        return "\r\n".join(rows) + "\r\n"
    return json.dumps({"game": "undersleep", "kind": "check-in", "schema": SCHEMA,
                       "entries": {d: entries[d] for d in sorted(entries)}}, indent=2)


def read_file(text):
    """The entries in an exported file, or None if it is not one."""
    if not isinstance(text, str) or len(text) > MAX_FILE:
        return None
    try:
        data = json.loads(text.lstrip("\ufeff"))
    except (ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.get("kind") != "check-in":
        return None
    return clean_entries(data.get("entries")) or None


def _count(n):
    return "%d check-in%s" % (n, "" if n == 1 else "s")


def _act(store, req, out):
    """Change the store for one request. Returns (ok, message)."""
    action, entries = req.get("action"), store["entries"]
    if action == "view":
        return True, ""
    if action == "set" and req.get("field") in TOGGLES:
        store[req["field"]] = req.get("on") is True
        return True, ""
    if action == "save":
        date, entry = req.get("date"), clean_entry(req.get("entry"))
        if store["paused"]:
            return False, "Check-ins are paused."
        if not valid_date(date):
            return False, "Choose a day first."
        if entry is None:
            return False, "Fill in at least one thing first."
        if date not in entries and len(entries) >= MAX_ENTRIES:
            return False, "There is no room for another. Export a copy, then delete some."
        entries[date] = entry
        return True, "Saved on this device."
    if action == "delete":
        if not isinstance(req.get("date"), str) or entries.pop(req["date"], None) is None:
            return False, "There is nothing saved for that day."
        return True, "Deleted."
    if action == "delete_all":
        entries.clear()
        return True, "Every check-in is deleted from this device."
    if action == "export":
        if not entries:
            return False, "There is nothing to export yet."
        out["export"] = export_text(entries, req.get("format"))
        return True, "The file is ready."
    if action in ("import", "import_check"):
        found = read_file(req.get("text"))
        if found is None:
            return False, "That file is not an Undersleep check-in export."
        replaced = sum(1 for d in found if d in entries and entries[d] != found[d])
        if len(set(found) | set(entries)) > MAX_ENTRIES:
            return False, "There is not room for all of that file."
        if action == "import_check":
            out["replaces"] = replaced
            return True, "The file holds %s; %d would replace a day already saved." % (_count(len(found)), replaced)
        entries.update(found)
        return True, "Brought in %s." % _count(len(found))
    return False, "That did not work."


def handle(store_text, request_text):
    """One request. The reply holds the store to keep, the screen's words and the drawing extras."""
    try:
        store = load_store(store_text)
        req = json.loads(request_text)
        out = {}
        out["ok"], out["message"] = _act(store, req, out)
        entries = store["entries"]
        dates = sorted(entries, reverse=True)
        date = req.get("date") if valid_date(req.get("date")) else None
        with_times = [d for d in dates if "bed" in entries[d] or "wake" in entries[d]]
        earlier = [d for d in with_times if date and d < date] or with_times
        out.update({
            "store": store,
            "entry": entries.get(date),
            "last": {k: entries[earlier[0]][k] for k in ("bed", "wake") if k in entries[earlier[0]]} if earlier else None,
            "rows": [{"date": d, "words": words_for(entries[d])} for d in dates[:LISTED]],
            "total": len(entries),
            "scales": [{"field": f, "label": label, "words": list(words)} for f, label, words in SCALES],
            "tags": list(TAGS),
            "effects": effects(store, req.get("view")),
        })
        return json.dumps(out)
    except Exception:                  # noqa: BLE001 -- never let an error message carry what somebody wrote into a log
        return json.dumps({"ok": False, "message": "That did not work.", "failed": True})
