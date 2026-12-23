"""Dead Reckoning's replay (FY-D4 / Z-14): feed a recorded passage (the chart's seed plus the player's accepted requests) back
through the real engine and return the plan and the reveal after every step, so the Replay panel can play, pause, step and scrub it.

The record format, its validation and its share code live in shared/replay.py (the page writes that file next to this one in
Pyodide's file system; the tests put shared/ on sys.path). This module only adds what is Dead Reckoning-specific: the schema, how
a seed (a chart id) opens its chart, how a schema input becomes an engine request, and a SANDBOX so a replay can never touch the
player's save.

A record's seed is a chart id: a campaign chart ("open-01"), a practice chart ("practice-3-1k9x2", two ships "practice-3t-...") or a
daily chart ("daily-2026-10-05"). Its mode is the chart's starting mode ("plan" or "watch"). Its inputs are the requests the
engine accepted, written as whole numbers (speed and hours in half units, deltas with an offset): see SCHEMA and to_request().
Nothing else can be in a record, so a code carries no text, name or account.

Safety rules (tested):
  - the replay runs inside _sandbox(): a fresh player state (a few charts counted as cleared so every helper is on, which makes a
    replay the same for every viewer) and the player's real state put back afterwards even if something raises. Nothing is saved,
    no stats or achievements change, nothing is sent anywhere.
  - a daily chart dated in the future is refused, and so is TODAY's daily until the viewer has finished it themselves (a crafted
    code must not be a free peek at an unfinished daily). Campaign and practice charts replay for anyone.
  - the par plan is not reachable: `use_par` and `show_par` are not in the schema.
  - a hostile record is refused by shared.replay.validate before the engine is called; frames hold the chart, the plan and the
    reveal text, never anything the engine keeps secret before the reveal."""

import json
from contextlib import contextmanager

import replay as shared_replay

import charts
import daily
import gen
import state

SCHEMA = {
    "game": "dead-reckoning",
    "actions": ["add_leg", "add_named", "add_wait", "nudge_heading", "nudge_speed", "nudge_hours", "remove_leg", "undo", "clear",
                "allow", "helper", "point", "clear_point", "sail", "set_mode", "take_fix", "anchor", "select_ship"],
    "args": {"add_named": ["h", "s", "t"], "nudge_heading": ["i", "d"], "nudge_speed": ["i", "d"], "nudge_hours": ["i", "d"],
             "remove_leg": ["i"], "allow": ["v"], "helper": ["k", "g"], "point": ["x", "y"], "set_mode": ["m"], "take_fix": ["k"],
             "select_ship": ["s"]},
    "max_inputs": 120,
    "max_arg": 65535,
}
DELTA_OFFSET = 1000                    # nudge deltas are written as delta (heading) or delta * 2 (speed, hours) plus this
MODES = ("plan", "watch")
_STATE_NAMES = ("meta", "run", "point", "today", "note", "_carry_note", "history", "_held")


def _refuse(error, message):
    return {"ok": False, "error": error, "message": message}


def to_request(item, g):
    """The engine request for one schema input (a cleaned dict), or None when it cannot be made (for example a fix index with no
    reading in sight)."""
    a = item["action"]
    if a in ("add_leg", "add_wait", "remove_leg", "undo", "clear", "sail", "anchor", "clear_point"):
        return dict(item)
    if a == "add_named":
        return {"action": "add_leg", "heading": item["h"], "speed": item["s"] / 2.0, "hours": item["t"] / 2.0}
    if a in ("nudge_heading", "nudge_speed", "nudge_hours"):
        field = a[len("nudge_"):]
        delta = item["d"] - DELTA_OFFSET
        return {"action": "nudge", "i": item["i"], "field": field, "delta": delta if field == "heading" else delta / 2.0}
    if a == "allow":
        return {"action": "allow", "value": item["v"] == 1}
    if a == "helper":
        return {"action": "helper", "kind": "current" if item["k"] == 1 else "naive", "target": "point" if item["g"] == 1 else "flag"}
    if a == "point":
        return {"action": "point", "x": item["x"] / 10.0, "y": item["y"] / 10.0}
    if a == "set_mode":
        return {"action": "set_mode", "mode": MODES[item["m"]] if item["m"] < len(MODES) else None}
    if a == "select_ship":
        return {"action": "select_ship", "ship": item["s"]}
    if a == "take_fix":
        readings = g._watch_view(g._chart())["readings"] if g.run is not None and g.run["phase"] == "plan" else []
        return {"action": "take_fix", "landmark": readings[item["k"]]["id"]} if item["k"] < len(readings) else None
    return None


def _signature(g):
    """What a request can change, so a step the engine ignored shows as skipped."""
    run = g.run
    return json.dumps([run, g.point], sort_keys=True, default=str)


def _slim(g, view):
    """What a replay frame keeps of the engine's view: the chart, the plan, the totals and (after the sail) the reveal words."""
    chart = view.get("chart") or {}
    out = {"phase": view.get("phase"), "svg": view.get("svg"), "legs": view.get("legs") or [], "legs2": view.get("legs2") or [],
           "allow": view.get("allow"), "sailed": view.get("sailed", 0), "name": chart.get("name"), "goal": chart.get("goal"),
           "mode": chart.get("mode"), "two": bool(chart.get("two")), "totals": view.get("totals"), "reveal": None, "ship": None}
    if view.get("fleet"):
        out["ship"] = view["fleet"]["active"]
    rev = view.get("reveal")
    if rev:
        out["reveal"] = {"title": rev["title"], "stars": rev["stars"], "stars_text": rev["stars_text"], "lines": rev["lines"],
                         "miss_nm": rev["miss_nm"], "arrived": rev["arrived"], "aground": rev["aground"]}
    return out


@contextmanager
def _sandbox(g, today):
    """A fresh engine state for the length of a replay; the player's own state is restored afterwards, whatever happens."""
    saved = {name: getattr(g, name) for name in _STATE_NAMES}
    try:
        fresh = state.new_meta()
        for cid in charts.ORDER[:g.CURRENT_HELPER_AFTER]:        # every viewer sees the same helpers, as the recorder had them
            fresh["charts"][cid] = dict(state.new_record(), stars=1, attempts=1)
        g.meta, g.run, g.point, g.today, g.note, g._carry_note, g.history = fresh, None, None, today, "", "", []
        g._held = {"run": None, "packs": []}
        yield
    finally:
        for name, value in saved.items():
            setattr(g, name, value)


def seed_kind(seed):
    """"campaign", "practice" or "daily" for a chart id the game can make, else None."""
    if charts.is_campaign_id(seed):
        return "campaign"
    if gen.is_practice_id(seed) and gen.parse_ex(seed) is not None:
        return "practice"
    if daily.is_daily_id(seed):
        return "daily"
    return None


def needs(text):
    """The lazy packs a record's chart needs, as JSON (the page loads them before calling run())."""
    try:
        seed = json.loads(text).get("seed")
        return json.dumps(charts.packs_for(seed) if isinstance(seed, str) and seed_kind(seed) else [])
    except (ValueError, AttributeError):
        return "[]"


def _open(g, rec, viewer_today, viewer_days):
    """Open the record's chart inside the sandbox. None when it opened, else an error dict."""
    seed, kind = rec["seed"], seed_kind(rec["seed"])
    if kind is None:
        return _refuse("seed", "That replay is for a chart this game does not have.")
    if any(not charts.pack_ready(p) for p in charts.packs_for(seed)):
        return _refuse("pack", "That part of the game has not finished loading. Try again in a moment.")
    if kind == "daily":
        date = daily.date_of(seed)
        if viewer_today is None or not daily.playable(date, viewer_today):
            return _refuse("future", "That daily chart is not out yet.")
        if date == viewer_today and date not in viewer_days:
            return _refuse("today", "Finish today's daily chart first, then you can watch a replay of it.")
    if not g._start(seed):
        return _refuse("start", "The replay could not open its chart.")
    if rec["mode"] in MODES and g.run["mode"] != rec["mode"] and rec["mode"] in g._chart().get("modes", ("plan",)):
        g.run["mode"] = rec["mode"]
    return None


def replay_record(g, record, viewer_today=None):
    """Replay a record (a dict) against the engine module `g` (game.py). Returns shared.replay.replay's answer ({ok, frames, steps,
    rejected, record}) or {ok: False, error, message}. The player's save, stats, achievements and plan are never changed."""
    checked = shared_replay.validate(record, SCHEMA)
    if not checked["ok"]:
        return _refuse(checked["reason"], checked["message"])
    rec = checked["record"]
    viewer_days = dict(g.meta.get("daily_days", {}))
    with _sandbox(g, viewer_today):
        failed = _open(g, rec, viewer_today, viewer_days)
        if failed:
            return failed

        def step(request):
            if request.get("action") == "open":      # the start step only shows the chart
                return {"ok": True, "message": None, "view": _slim(g, json.loads(g.handle('{"action":"open"}')))}
            engine_request = to_request(request, g)
            if engine_request is None:
                return {"ok": False, "message": "That step has nothing to act on.", "view": _slim(g, json.loads(g.handle('{"action":"open"}')))}
            before = _signature(g)
            answer = json.loads(g.handle(json.dumps(engine_request)))
            if answer.get("error"):
                return {"ok": False, "message": answer["error"], "view": None}
            return {"ok": _signature(g) != before, "message": None, "view": _slim(g, answer)}

        out = shared_replay.replay(step, rec, SCHEMA, [{"action": "open"}], lambda resp: resp.get("view"))
    if out.get("ok"):
        previous = None
        for frame in out["frames"]:
            view = frame.get("view")
            if view and view.get("svg") == previous:
                frame["view"] = dict(view, svg=None)     # unchanged chart: the page keeps the one before (frames stay small)
            elif view:
                previous = view.get("svg")
    return out


def run(g, text, viewer_today=None):
    """The one entry point game.py exposes as replay_run(): JSON text of a record in, JSON text of the answer out. Never raises."""
    try:
        if not isinstance(text, str) or len(text) > shared_replay.MAX_JSON_LEN:
            return json.dumps(_refuse("too-long", "That replay is too large."))
        return json.dumps(replay_record(g, json.loads(text), viewer_today if daily.valid_date(viewer_today) else None))
    except Exception as exc:  # noqa: BLE001 -- the page must never see a raw traceback
        return json.dumps(_refuse("engine", "The replay could not run (%s)." % exc))
