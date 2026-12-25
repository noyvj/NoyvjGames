"""Undersleep -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Every request is {"action": ..., "level": "easy"|"normal"|"hard"?, ...}; every reply is the whole view plus "message" and "ok".
An unknown action returns {"error": ...}. Actions come from the ACTIONS tables of the modules imported below.
"""

import json

import achievements
import blockjobs
import compare
import cards
import day
import events
import hints
import info
import modes
import personal
import receipts
import rooms
import shop
import slots
import story
import undo
import view
import week
import world
from world import S

ACTIONS = dict(day.ACTIONS)


def _intro_seen(value):
    return value if isinstance(value, bool) else None


world.keep("intro_seen", lambda: False, _intro_seen)


def _open(_req):
    return ""


def _dismiss_intro(_req):
    S["intro_seen"] = True
    return ""


def _reset(_req):
    world.reset()
    return "Started over."


ACTIONS.update({"open": _open, "dismiss_intro": _dismiss_intro, "reset": _reset})


def register(module):
    ACTIONS.update(getattr(module, "ACTIONS", {}))


register(events)
register(shop)
register(hints)
register(modes)
register(story)
register(personal)
register(blockjobs)
register(week)
register(rooms)
register(slots)
ACTIONS.update({name: undo.watched(ACTIONS[name]) for name in undo.CHANGES})
register(undo)
view.parts.append(events.view_part)
view.parts.append(shop.view_part)
view.parts.append(achievements.view_part)
view.parts.append(hints.view_part)
view.parts.append(info.view_part)
view.parts.append(modes.view_part)
view.parts.append(story.view_part)
view.parts.append(personal.view_part)
view.parts.append(cards.view_part)
view.parts.append(week.view_part)
view.parts.append(rooms.view_part)
view.parts.append(compare.view_part)
view.parts.append(slots.view_part)
view.parts.append(undo.view_part)
view.home_of = shop.placed_for
day.after_run.append(receipts.after_run)      # last, after every module that adds lines
view.parts.append(receipts.view_part)
view.spots_of = rooms.spots_of


def handle(request_json):
    try:
        req = json.loads(request_json) if isinstance(request_json, str) else dict(request_json)
    except (TypeError, ValueError):
        return json.dumps({"error": "bad request"})
    if not isinstance(req, dict):
        return json.dumps({"error": "bad request"})
    action = ACTIONS.get(req.get("action")) if isinstance(req.get("action"), str) else None
    if action is None:
        return json.dumps({"error": "unknown action %r" % (req.get("action"),)})
    for key in ("id", "kind", "field", "anchor", "value"):
        if isinstance(req.get(key), (list, dict)):
            req[key] = None               # no action takes a list or object, so a bad one is simply "nothing"
    level = req.get("level") if req.get("level") in world.LEVELS else "normal"
    S["level_now"] = level
    want = req.get("want")
    S["want"] = tuple(w for w in want if isinstance(w, str)) if isinstance(want, list) else ()
    del day.LIVED[:]
    result = action(req)
    ok = True
    if isinstance(result, tuple):
        ok, result = result
    selected = world.number(req.get("selected"), 0, 30)
    out = view.build(level, selected)
    out["ok"], out["message"] = ok, result
    return json.dumps(out)


def get_state():
    state = world.save()
    earned = achievements.earned()
    if state and earned:
        state["achievements_earned"] = earned      # written for the hub's dashboard, never read back
    return state


def load_state(data):
    if hasattr(data, "to_py"):
        data = data.to_py()
    world.load(data)
    try:
        import js                        # the page redraws after the save widget loads a save
        js.window.undersleepRefresh()
    except Exception:                    # noqa: BLE001 -- not running in a browser
        pass
