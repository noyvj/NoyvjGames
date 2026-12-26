"""get_state() and load_state(): the save contract with the shared save widget (cleaning and merging a saved dict)."""

import json

import signal_runstate as runstate
from signal_ledger import backfill, clean_ledger, file_entry, ledger
from signal_puzzle import board_for, daily_puzzle, practice_seed, puzzle_for_seed
from signal_records import (
    _DEFAULT_SETTINGS, _clean_cell_list, _clean_record, _day_key, _finished, _parse_day_key, _verify_against_puzzle,
    achievement_ids_earned, compute_stats, evaluate_achievements,
)
from signal_rules import (
    ACHIEVEMENT_IDS, DAILY_MODES, EPOCH, PRESETS, PRESET_ORDER, SCHEMA, _is_int, parse_date,
)
from signal_session import _prune_days, _today


# --------------------------------------------------------------------------
# Save / load (shared/save-widget.js contract)


def _json_copy(value):
    return json.loads(json.dumps(value))


def get_state():
    today = runstate._last_today or _today()
    derived = {}
    for m in DAILY_MODES:
        st = compute_stats(m, "daily", today)
        derived[m] = st
    data = {
        "schema": SCHEMA,
        "stats": derived,
        "days": _json_copy(runstate.S["days"]),
        "practice": _json_copy(runstate.S["practice"]),
        "practice_stats": _json_copy(runstate.S["practice_stats"]),
        "settings": dict(runstate.S["settings"]),
        "earned": dict(runstate.S["earned"]),
        "flags": dict(runstate.S["flags"]),
        "onboarding_seen": runstate.S["onboarding_seen"],
        "session": _json_copy(runstate.S["session"]),
        "achievements_earned": achievement_ids_earned(),
    }
    if ledger():                       # only when something is in it, so an older save's shape is unchanged
        data["ledger"] = _json_copy(ledger())
    return data


def _rank(rec):
    """Ordering key for merging two records of the same puzzle: a daily beats
    an archive replay (so local progress is never overwritten by a remote
    archive replay), finished beats in-progress, a win beats a loss, fewer
    pings beats more. Ties fall back to the canonical JSON so the merge is
    commutative."""
    kind_daily = 1 if rec["kind"] == "daily" else 0
    finished = _finished(rec)
    return (
        kind_daily,
        1 if finished else 0,
        1 if rec["result"] == "won" else 0,
        -rec["pings_used"] if finished else rec["pings_used"],
        json.dumps(rec, sort_keys=True),
    )


def _merge_days(local, incoming):
    merged = dict(local)
    for key, rec in incoming.items():
        if key not in merged or _rank(rec) > _rank(merged[key]):
            merged[key] = rec
    return merged


def _clean_settings(raw):
    out = dict(_DEFAULT_SETTINGS)
    if not isinstance(raw, dict):
        return out
    mode = raw.get("mode")
    if isinstance(mode, str) and mode in DAILY_MODES:
        out["mode"] = mode
    for key in ("assist_shading", "ascii_share", "show_streaks"):
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]
    last = raw.get("last_preset")
    if isinstance(last, str) and last in PRESETS:
        out["last_preset"] = last
    return out


# A count past this is a hand edit: huge integers reach the page as BigInt, which its JSON.stringify cannot write.
MAX_COUNT = 10 ** 9


def _is_count(value):
    return _is_int(value) and 0 <= value <= MAX_COUNT


def _clean_practice_stats(raw):
    out = {}
    for key in PRESET_ORDER:
        budget = PRESETS[key]["budget"]
        entry = raw.get(key) if isinstance(raw, dict) else None
        played = won = 0
        hist = [0] * budget
        if isinstance(entry, dict):
            if _is_count(entry.get("played")):
                played = entry["played"]
            if _is_count(entry.get("won")) and entry["won"] <= played:
                won = entry["won"]
            h = entry.get("pings_hist")
            if isinstance(h, list) and len(h) == budget and all(_is_count(x) for x in h):
                hist = list(h)
        out[key] = {"played": played, "won": won, "pings_hist": hist}
    return out


def _clean_earned(raw):
    out = {}
    if isinstance(raw, dict):
        for key, value in raw.items():
            if isinstance(key, str) and key in ACHIEVEMENT_IDS and isinstance(value, str) and parse_date(value):
                out[key] = value
    return out


def _clean_days(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for key, rec in raw.items():
        parsed = _parse_day_key(key)
        if parsed is None:
            continue
        clean = _clean_record(rec, ("daily", "archive"), expected_mode=parsed[1])
        if clean is not None:
            out[key] = clean
    return out


def _open_day_keys(session):
    """Day keys of the puzzle that was open: here and now, and in the save's own `session`."""
    keys = set()
    cur = runstate._cur
    if cur is not None and cur["type"] != "practice":
        keys.add(_day_key(cur["date"], cur["mode"]))
    if isinstance(session, dict):
        date, mode = session.get("date"), session.get("mode")
        if isinstance(date, str) and isinstance(mode, str) and _parse_day_key(_day_key(date, mode)):
            if EPOCH <= date <= (runstate._last_today or _today()):
                keys.add(_day_key(date, mode))
    return keys


def _recheck_days(days, keys):
    """Recompute the stored readings (and a claimed win) of these puzzles from the real transmitters."""
    for key in keys:
        if key in days:
            _verify_against_puzzle(days[key], daily_puzzle(*_parse_day_key(key)))


def _restore_session(raw):
    """Before the engine boots, take up the puzzle the save had open, so a reload resumes a practice or archive game
    (and markers placed before the first ping). A save loaded during play never moves the player."""
    if runstate._cur is not None or not isinstance(raw, dict):
        return
    kind, date, mode = raw.get("type"), raw.get("date"), raw.get("mode")
    if kind not in ("daily", "archive", "practice") or not isinstance(mode, str) or mode not in PRESETS:
        return
    if date is not None and parse_date(date) is None:
        return
    marks = _clean_cell_list(raw.get("marks", []), board_for(mode), PRESETS[mode]["k"], True)
    runstate.S["session"] = {"type": kind, "date": date, "mode": mode, "marks": marks or []}


def _recheck_practice(rec):
    if rec is not None:
        _verify_against_puzzle(rec, puzzle_for_seed(rec["mode"], practice_seed(rec["mode"], rec["code"])))


def _notify_ui():
    """Tell app.js the state changed under it (a save was just loaded)."""
    try:
        import js  # noqa: WPS433
        callback = getattr(js.window, "signalOnStateLoaded", None)
        if callback:
            callback()
    except Exception:  # noqa: BLE001 -- no browser, or the UI is not up yet
        pass


def load_state(data):
    """Merge a saved state in (inverse of get_state). Returns True if the
    data was usable. Junk never raises: bad fields are dropped one by one.
    Days are unioned (never lost), earned achievements are unioned, practice
    counters take the larger value, settings come from the save. Streaks and
    stats are recomputed from `days`, never trusted from the blob."""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            return False
    if not isinstance(data, dict):
        return False
    schema = data.get("schema", SCHEMA)
    if not _is_int(schema) or schema < 1 or schema > SCHEMA:
        return False
    # FY-65: the open puzzle's readings are re-checked on both sides BEFORE the merge ranks them, so a hand-edited record
    # can neither keep fake readings nor push out a real one with a fake win.
    incoming_days = _clean_days(data.get("days"))
    open_keys = _open_day_keys(data.get("session"))
    _recheck_days(runstate.S["days"], open_keys)
    _recheck_days(incoming_days, open_keys)
    runstate.S["days"] = _merge_days(runstate.S["days"], incoming_days)
    incoming_stats = _clean_practice_stats(data.get("practice_stats"))
    for key in PRESET_ORDER:
        mine, theirs = runstate.S["practice_stats"][key], incoming_stats[key]
        mine["played"] = max(mine["played"], theirs["played"])
        mine["won"] = min(max(mine["won"], theirs["won"]), mine["played"])
        mine["pings_hist"] = [max(a, b) for a, b in zip(mine["pings_hist"], theirs["pings_hist"])]
    if runstate.S["practice"] is None:
        runstate.S["practice"] = _clean_record(data.get("practice"), ("practice",))
    _recheck_practice(runstate.S["practice"])
    for key, value in _clean_earned(data.get("earned")).items():
        if key not in runstate.S["earned"] or value < runstate.S["earned"][key]:
            runstate.S["earned"][key] = value
    if isinstance(data.get("settings"), dict):
        runstate.S["settings"] = _clean_settings(data["settings"])
    flags = data.get("flags")
    if isinstance(flags, dict) and flags.get("shared") is True:
        runstate.S["flags"]["shared"] = True
    if data.get("onboarding_seen") is True:
        runstate.S["onboarding_seen"] = True
    for key, entry in clean_ledger(data.get("ledger")).items():
        file_entry(key, entry)
    _restore_session(data.get("session"))
    _prune_days()
    backfill()
    evaluate_achievements()
    _notify_ui()
    return True
