"""Signal's replay (Z-14): feed a recorded run (seed + the player's accepted requests) back through the real engine and
return the board after every step, so the Replay panel can play, pause, step and scrub it.

The record format, its validation and its share code live in shared/replay.py (the page writes that file next to this one
in Pyodide's file system; the tests put shared/ on sys.path). This module only adds what is Signal-specific: the schema,
how a seed text becomes an "open this puzzle" request, and a SANDBOX so a replay can never touch the player's save.

A Signal record's seed is a date ("2026-10-05", with mode easy or hard) or a practice code ("P-E4K7Q2", mode easy hard
wide bigsky; the preset letter in the code and the mode must agree). Its inputs are the requests the engine accepted:
ping {r, c}, mark {r, c}, clear_marks, commit, give_up. Nothing else can be in a record.

Safety rules (tested):
  - the replay runs inside _sandbox(): a fresh player state, the clock set to the puzzle's own day, and the player's real
    state, current puzzle and clock put back afterwards even if something raises. Nothing is ever saved, no stats or
    achievements change, no event (leaderboard report) leaves this module.
  - a puzzle dated in the future is refused (it would show an answer before it is broadcast), and so is TODAY's daily
    until the viewer has finished it themselves (a crafted code with give_up must not be a free peek at the answer).
  - a hostile record is refused by shared.replay.validate before the engine is called.
"""

import datetime
import json
import re
from contextlib import contextmanager

import replay as shared_replay

import signal_runstate as runstate
from signal_actions import handle_dict
from signal_puzzle import parse_practice_code
from signal_records import _day_key, _finished, _fresh_state
from signal_rules import DAILY_MODES, EPOCH, parse_date, set_clock, utc_today

SCHEMA = {
    "game": "signal",
    "actions": ["ping", "mark", "clear_marks", "commit", "give_up"],
    "args": {"ping": ["r", "c"], "mark": ["r", "c"]},
    "max_inputs": 120,
    "max_arg": 63,
}

# What a replay frame keeps of the engine's view: enough to redraw the board, the readings and the result.
FRAME_KEYS = ("session", "board", "pings", "marks", "status", "pings_left", "possible", "truth", "guess", "result")

_DATE_SEED = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def slim_frame(resp):
    view = resp.get("view") if isinstance(resp, dict) else None
    return {key: view[key] for key in FRAME_KEYS} if view else None


def _refuse(error, message):
    return {"ok": False, "error": error, "message": message}


def _start(rec):
    """(requests that open the record's puzzle, the day the sandbox clock shows) or (None, an error dict)."""
    seed, mode = rec["seed"], rec["mode"]
    if _DATE_SEED.match(seed):
        if mode not in DAILY_MODES or parse_date(seed) is None or seed < EPOCH:
            return None, _refuse("seed", "That replay is for a puzzle Signal never broadcast.")
        today = max(utc_today(), EPOCH)
        if seed > today:
            return None, _refuse("future", "That puzzle has not been broadcast yet.")
        live = runstate.S["days"].get(_day_key(seed, mode)) if runstate.S else None
        if seed == today and not (live is not None and _finished(live)):
            return None, _refuse("today", "Finish today's puzzle first, then you can watch a replay of it.")
        return [{"action": "boot"}, {"action": "open", "date": seed, "mode": mode}], seed
    parsed = parse_practice_code(seed)
    if parsed is None or parsed[0] != mode:
        return None, _refuse("seed", "That replay's practice code does not match its mode.")
    return [{"action": "boot"}, {"action": "practice", "code": parsed[1]}], EPOCH


@contextmanager
def _sandbox(day, assist):
    """A fresh engine state for the length of a replay; the player's own state is restored afterwards, whatever happens."""
    saved = (runstate.S, runstate._cur, runstate._last_today, runstate._clock)
    try:
        fresh = _fresh_state()
        fresh["settings"]["assist_shading"] = assist
        runstate.S, runstate._cur, runstate._last_today = fresh, None, None
        set_clock(lambda: datetime.date.fromisoformat(day))
        yield
    finally:
        runstate.S, runstate._cur, runstate._last_today, runstate._clock = saved


def replay_record(record):
    """Replay a record (a dict). Returns shared.replay.replay's answer ({ok, frames, steps, rejected, record}) or
    {ok: False, error, message}. The player's save, stats, achievements and current puzzle are never changed."""
    checked = shared_replay.validate(record, SCHEMA)
    if not checked["ok"]:
        return _refuse(checked["reason"], checked["message"])
    rec = checked["record"]
    start, day = _start(rec)
    if start is None:
        return day
    assist = bool(runstate.S["settings"].get("assist_shading", True)) if runstate.S else True
    with _sandbox(day, assist):
        return shared_replay.replay(handle_dict, rec, SCHEMA, start, slim_frame)


def replay_run(text):
    """The one entry point the page calls: JSON text of a record in, JSON text of the answer out. Never raises."""
    try:
        if not isinstance(text, str) or len(text) > shared_replay.MAX_JSON_LEN:
            return json.dumps(_refuse("too-long", "That replay is too large."))
        return json.dumps(replay_record(json.loads(text)))
    except Exception as exc:  # noqa: BLE001 -- the page must never see a raw traceback
        return json.dumps(_refuse("engine", "The replay could not run (%s)." % exc))
