"""Airlock Sorter -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock: the page counts down the
view's `limit_ms` and sends `timeout` when it ends.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  speed {level}           practice | slower | normal | faster (never saved; the page remembers it)
  start {shift}           put a shift on the belt (a shift already there is put away)
  sort {bin, parcel}      send the parcel to stores | lab | airlock; `parcel` is the index it was shown with, so a late press is ignored
  timeout {parcel}        the airlock cycled: the parcel goes to the catch net
  next                    carry on after a miss, or start the clock
  hint                    one suggestion at a time: the line that applies, then the bin; stops this parcel's clock
  leave                   put the shift away (counts and patches are kept)
  reset                   start the whole game over
"""

import json

import belt
import info
import parcels
import shifts
import state as states
import view as views

game = states.State()
speed = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "speed": speed, "dock": views.dock(game, speed), "summary": views.summary(game), "board": views.board(game),
           "speeds": views.speeds(speed, game), "bins": views.bins(), "stats": views.stats(game), "goals": views.goals(game), "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def set_speed(level):
    global speed
    if level not in belt.SPEEDS:
        return view("That is not a speed.", ok=False)
    changed = level != speed
    speed = level
    run = game.run
    if run and changed:
        if level == "practice":
            run["relaxed"] = True
            if run["waiting"] == "ready":
                run["waiting"] = ""
        elif run["waiting"] == "":
            run["waiting"] = "ready"          # a clock never starts under a parcel you are already looking at
    return view("%s." % belt.SPEED_WORDS[level])


def start(shift_id):
    if not isinstance(shift_id, str) or shift_id not in shifts.BY_ID:
        return view("There is no such shift.", ok=False)
    game.start(shift_id, speed)
    return view("Shift %d, %s. Read the card." % (shifts.number(shift_id), shifts.BY_ID[shift_id]["title"]))


def answer(chosen, index):
    run = game.run
    if not run or run["waiting"] or states.whole(index) != run["index"]:
        return view("", ok=False)          # a late press or a clock that ran out after the parcel had gone
    shift = game.shift
    right, line, parcel = game.send(chosen, speed)
    words = parcels.line_words(shift["rules"][line])
    if right:
        text = "Right: %s." % parcels.BIN_WORDS[chosen]
    else:
        start_of = "The airlock cycled first." if chosen is None else "Not the %s." % parcels.BIN_WORDS[chosen]
        text = "%s Into the catch net. Line %d applies: %s." % (start_of, line + 1, words)
    feedback = {"right": right, "text": text, "line": line + 1, "bin": shift["rules"][line][1],
                "parcel": ", ".join(parcels.tags(parcel, shifts.shows(shift)))}
    return view(text, feedback=feedback, finished=game.run is None)


def carry_on():
    if not game.run or not game.run["waiting"]:
        return view("", ok=False)
    game.run["waiting"] = ""
    return view("")


def hint():
    run = game.run
    if not run or run["waiting"] or run["hint"] >= 2:
        return view("There is no parcel waiting for a suggestion.", ok=False)
    run["hint"] += 1
    run["relaxed"] = True
    return view(views.hint_box(game.shift, game.parcel, run["hint"], "")["text"])


def leave():
    if not game.run and not game.summary:
        return view("", ok=False)
    game.run = None
    game.summary = None
    return view("Back to the shift board.")


def _dispatch(action, request):
    if action == "open":
        return view()
    if action == "speed":
        return set_speed(request.get("level"))
    if action == "start":
        return start(request.get("shift"))
    if action == "sort":
        chosen = request.get("bin")
        if chosen not in parcels.BINS:
            return view("There is no such door.", ok=False)
        return answer(chosen, request.get("parcel"))
    if action == "timeout":
        if speed == "practice" or (game.run and game.run["hint"]):
            return view("", ok=False)
        return answer(None, request.get("parcel"))
    if action == "next":
        return carry_on()
    if action == "hint":
        return hint()
    if action == "leave":
        return leave()
    if action == "reset":
        game.__init__()
        return view("A fresh sleeve. Every shift is open.")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(action, request))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data, speed)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page: a no-op."""
    try:
        import js
        refresh = getattr(js.window, "airlockSorterRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
