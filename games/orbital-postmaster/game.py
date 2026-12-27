"""Orbital Postmaster -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  difficulty {level}      easy | normal | hard (what the plan predicts; never saved, the page remembers it)
  start {round}           put a round on the desk ("r1-1" ... "r6-6", or "night-17")
  go {station}            add a stop (there must be a lane from the last one)
  load {stop, parcel}     tick or untick a parcel to load at that stop; the order ticked is the order loaded
  undo                    take off the last stop
  cut {keep}              keep stops 0..keep and drop the rest ("re-route from here")
  launch                  fly the plan; the reply has "replay". A run that leaves parcels changes nothing but the desk's `failed` flag
  hint                    one step at a time: a nudge, the next stop, then the next stop put in for you
  restart                 an empty plan for the round on the desk
  leave                   put the round away
  reset                   start the whole game over
"""

import json

import hints
import info
import sim
import state as states
import view as views

game = states.State()
level = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "difficulty": level, "levels": views.levels(level), "desk": views.desk(game, level),
           "done": views.done(game), "board": views.board(game), "album": views.album(game), "register": views.register(game),
           "stats": views.stats(game), "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def refuse(message):
    return view(message, ok=False)


def set_level(chosen):
    global level
    if chosen not in views.LEVELS:
        return refuse("That is not a difficulty.")
    level = chosen
    return view("%s." % chosen.title())


def start(rid):
    if not states.known(rid):
        return refuse("There is no such round.")
    game.start(rid)
    return view("%s is on the desk." % game.round["title"])


def go(station):
    if not game.bench:
        return refuse("There is no round on the desk.")
    if not isinstance(station, str) or not game.go(station):
        return refuse("There is no lane from your last stop to that station.")
    stops = game.bench["stops"]
    return view("Stop %d: %s." % (len(stops) - 1, views.network.BY_ID[station]["name"]))


def load(stop, parcel):
    if not game.bench:
        return refuse("There is no round on the desk.")
    if states.whole(stop, 0, len(game.bench["stops"]) - 1) is None or states.whole(parcel, 0, 20) is None or not game.toggle(stop, parcel):
        return refuse("That parcel does not wait at that stop.")
    item = sim.parcel(game.round, parcel)
    on = parcel in game.bench["stops"][stop][1]
    return view("The %s will %sbe loaded here." % (item["name"], "" if on else "not "))


def undo():
    if not game.bench or len(game.bench["stops"]) < 2:
        return refuse("There is no stop to take off.")
    game.cut(len(game.bench["stops"]) - 2)
    return view("Last stop taken off.")


def cut(keep):
    if not game.bench or states.whole(keep, 0, len(game.bench["stops"]) - 1) is None:
        return refuse("There is no such stop.")
    game.cut(keep)
    return view("Re-routing from %s." % ("the start" if keep == 0 else "stop %d" % keep))


def launch():
    if not game.bench:
        return refuse("There is no round on the desk.")
    rnd = game.round
    stops = [[s, list(l)] for s, l in game.bench["stops"]]
    frames, tug, success = game.launch()
    report = views.replay(rnd, stops, frames, tug, success)
    left = len(rnd["parcels"]) - len(tug.done)
    if success:
        return view("Delivered: %s." % rnd["title"], replay=report, delivered=True)
    words = frames[-1]["fail"][1] if frames[-1]["fail"] else "%d parcel%s not delivered." % (left, " is" if left == 1 else "s are")
    return view(words, replay=report, delivered=False)


def hint():
    bench = game.bench
    if not bench:
        return refuse("There is no round on the desk.")
    rnd = game.round
    bench["hinted"] = True
    if bench["rung"] == 0:
        bench["rung"] = 1
        return view(hints.nudge(rnd), hint=True)
    if bench["rung"] == 1:
        bench["rung"] = 2
        return view(hints.say(rnd, bench["stops"]), hint=True)
    step = hints.move(rnd, bench["stops"])
    if step is None:
        return view(hints.say(rnd, bench["stops"]), hint=True)
    words = hints.say(rnd, bench["stops"])
    station, loads = step["stop"]
    if step["keep"] < 0:
        bench["stops"][:] = [[station, loads]]
    else:
        bench["stops"][step["keep"] + 1:] = [[station, loads]]
    return view("Put in for you. " + words, hint=True)


def restart():
    if not game.bench:
        return refuse("There is no round on the desk.")
    game.start(game.bench["id"])
    return view("An empty plan. Take your time.")


def leave():
    if not game.bench and not game.done:
        return refuse("")
    game.bench = None
    game.done = None
    return view("Back to the sorting room.")


def _dispatch(action, request):
    if action == "open":
        return view()
    if action == "difficulty":
        return set_level(request.get("level"))
    if action == "start":
        return start(request.get("round"))
    if action == "go":
        return go(request.get("station"))
    if action == "load":
        return load(request.get("stop"), request.get("parcel"))
    if action == "undo":
        return undo()
    if action == "cut":
        return cut(request.get("keep"))
    if action == "launch":
        return launch()
    if action == "hint":
        return hint()
    if action == "restart":
        return restart()
    if action == "leave":
        return leave()
    if action == "reset":
        game.__init__()
        return view("An empty sorting room. Every round is open.")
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
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page: a no-op."""
    try:
        import js
        refresh = getattr(js.window, "orbitalPostmasterRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass


__all__ = ["handle", "get_state", "load_state"]
