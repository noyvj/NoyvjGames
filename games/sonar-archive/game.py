"""Sonar Archive -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  difficulty {level}      easy | normal | hard (display only, never saved; the page remembers it)
  start {chart}           put a chart on the table ("c1-1" ... "c6-6", or "drift-17")
  send {inst}             hear marked instrument number `inst` (free)
  send_all                hear every marked instrument (free)
  ping {cell}             sound a square of your own (gives up the Silent star); on an instrument's square it sends that instrument
  mark {cell, to}         echo | water | clear
  check                   show which marks are wrong (gives up the Unaided star)
  hint                    one step at a time: where to look, what follows and why, then the move made for you
  restart                 wipe this chart's marks and pings
  leave                   put the chart away
  reset                   start the whole game over
"""

import json

import hints
import info
import logic
import species
import state as states
import view as views
import waters

game = states.State()
level = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "difficulty": level, "levels": views.levels(level), "chart": views.chart_view(game, level),
           "done": views.done(game), "board": views.board(game), "catalogue": views.catalogue(game), "stats": views.stats(game),
           "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def _after(message, **extra):
    """Every move ends here: a chart whose contact marks are exactly right is filed."""
    cid = game.run["id"]
    if game.check_done():
        title = waters.chart(cid)["title"]
        return view("Chart filed: %s." % title, filed=True, **extra)
    return view(message, **extra)


def set_level(chosen):
    global level
    if chosen not in views.LEVELS:
        return view("That is not a difficulty.", ok=False)
    level = chosen
    return view("%s." % chosen.title())


def start(cid):
    if not waters.known(cid):
        return view("There is no such chart.", ok=False)
    game.start(cid)
    return view("%s is on the table." % game.chart["title"])


def send(index):
    run = game.run
    if not run or states.whole(index, 0, len(game.chart["instruments"]) - 1) is None:
        return view("", ok=False)
    inst, number = game.chart["readings"][index]
    game.send(index)
    name = waters.instrument_name(inst, game.chart["n"])
    words = "%s: %s." % (name[0].upper() + name[1:], views._unit(inst, number))
    return _after(words, pinged={"inst": index})


def send_all():
    run = game.run
    if not run:
        return view("", ok=False)
    for index in range(len(game.chart["instruments"])):
        if index not in run["sent"]:
            run["sent"].add(index)
    run["last"] = None
    run["rung"] = 0
    return _after("Every marked instrument has been heard.", pinged={"inst": "all"})


def ping(cell):
    if not game.run or states.whole(cell, 0, game.chart["n"] ** 2 - 1) is None:
        return view("", ok=False)
    chart = game.chart
    for index, inst in enumerate(chart["instruments"]):
        if inst[0] in ("s", "d") and inst[1] == cell:
            return send(index)
    if cell in game.run["own"]:
        return view("You have already sounded that square.", ok=False)
    number = game.ping(cell)
    at = waters.square_name(cell, chart["n"])
    if number == 0:
        words = "%s: something is directly below. It does not move." % at
    else:
        words = "%s: %s." % (at, views._unit(("s", cell), number))
    return _after(words, pinged={"cell": cell})


def mark(cell, to):
    if not game.run or to not in ("echo", "water", "clear") or states.whole(cell, 0, game.chart["n"] ** 2 - 1) is None:
        return view("", ok=False)
    at = waters.square_name(cell, game.chart["n"])
    if not game.mark(cell, to):
        why = "An instrument floats there, in open water." if game.chart["buoys"] >> cell & 1 else "Your ping already told you what is there."
        return view("%s: %s" % (at, why), ok=False, refused=True)
    words = {"echo": "marked contact", "water": "marked water", "clear": "cleared"}[to]
    return _after("%s %s." % (at, words))


def fill(cells, to):
    """The third step of a suggestion: mark every square it named."""
    for cell in cells:
        game.mark(cell, to)
    return _after("Marked for you.")


def check():
    run = game.run
    if not run:
        return view("There is no chart on the table.", ok=False)
    solution = game.chart["solution"]
    wrong = (run["echo"] & ~solution) | (run["water"] & solution)
    run["checked"] = True
    run["flag"] = wrong
    if wrong:
        number = logic.count(wrong)
        return view("%d mark%s wrong, shown with a cross." % (number, " is" if number == 1 else "s are"), wrong=number)
    return view("Every mark so far is right.", wrong=0)


def hint():
    run = game.run
    if not run:
        return view("There is no chart on the table.", ok=False)
    run["hinted"] = True
    if run["rung"] < 2:
        run["rung"] += 1
        tip = hints.suggestion(game)
        return view(tip["look"] if run["rung"] == 1 else tip["say"])
    move = hints.suggestion(game)["move"]
    if move["action"] == "send":
        return send(move["inst"])
    if move["action"] == "fill":
        run["rung"] = 0
        return fill(move["cells"], move["to"])
    return mark(move["cell"], move["to"])


def restart():
    if not game.run:
        return view("There is no chart on the table.", ok=False)
    game.start(game.run["id"])
    return view("A clean chart. Take your time.")


def leave():
    if not game.run and not game.done:
        return view("", ok=False)
    game.run = None
    game.done = None
    return view("Back to the chart list.")


def _dispatch(action, request):
    if action == "open":
        return view()
    if action == "difficulty":
        return set_level(request.get("level"))
    if action == "start":
        return start(request.get("chart"))
    if action == "send":
        return send(request.get("inst"))
    if action == "send_all":
        return send_all()
    if action == "ping":
        return ping(request.get("cell"))
    if action == "mark":
        return mark(request.get("cell"), request.get("to"))
    if action == "check":
        return check()
    if action == "hint":
        return hint()
    if action == "restart":
        return restart()
    if action == "leave":
        return leave()
    if action == "reset":
        game.__init__()
        return view("An empty archive. Every chart is open.")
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
        refresh = getattr(js.window, "sonarArchiveRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass


__all__ = ["handle", "get_state", "load_state", "species"]
