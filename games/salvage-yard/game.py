"""Salvage Yard -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  difficulty {level}      easy | normal | hard (display only, never saved; the page remembers it)
  start {job}             put a job on the bench ("c1-1" ... "c5-6", or "odd-17" for an Odd Lot)
  sort {item, to}         send pile part `item` to keep (the tray) | scrap
  fit {part}              fit a tray part
  unfit                   take the last part out again
  restart                 put this job back in pieces
  hint                    one step at a time: where to look, then the move, then the move made for you
  leave                   put the job away (the shelf is kept)
  reset                   start the whole game over
"""

import json

import build
import info
import parts
import state as states
import view as views

game = states.State()
level = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "difficulty": level, "levels": views.levels(level), "bench": views.bench(game, level),
           "done": views.done(game), "board": views.board(game), "shelf": views.shelf(game), "catalogue": views.catalogue(game),
           "stats": views.stats(game), "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def set_level(chosen):
    global level
    if chosen not in views.LEVELS:
        return view("That is not a difficulty.", ok=False)
    level = chosen
    return view("%s." % chosen.title())


def start(jid):
    if not build.known(jid):
        return view("There is no such job.", ok=False)
    game.start(jid)
    return view("%s is on the bench. Sort the pile." % game.job["title"])


def sort(index, to):
    run = game.run
    if not run or game.phase != "sort" or to not in states.TO:
        return view("", ok=False)
    pile = game.job["pile"]
    if states.whole(index, 0, len(pile) - 1) is None or index in run["sorted"]:
        return view("", ok=False)
    if not game.sort(index, to):
        return view(views.wrong_sort(pile[index], to), ok=False, refused=True)
    words = "Into the tray." if to == "keep" else "Into the scrap crate."
    if game.phase == "fit":
        words += " The pile is sorted. Now fit the parts."
    return view(words)


def fit(part):
    run = game.run
    if not run or game.phase != "fit" or not isinstance(part, str) or part not in game.job["needs"]:
        return view("", ok=False)
    job = game.job
    refused = game.fit(part)
    if refused:
        return view(views.refusal(job, part, *refused), ok=False, refused=True)
    if game.run is None:
        return view("%s is whole again." % job["title"], restored=True)
    return view("The %s clicks into place." % views.name_of(job, part), fitted=part)


def unfit():
    job = game.job
    part = game.unfit()
    if part is None:
        return view("There is nothing to take out.", ok=False)
    return view("The %s comes out again." % views.name_of(job, part))


def hint():
    run = game.run
    if not run:
        return view("There is nothing on the bench.", ok=False)
    run["hinted"] = True
    if run["rung"] < 2:
        run["rung"] += 1
        look, say, _move = views.suggestion(game)
        return view(look if run["rung"] == 1 else say)
    move = views.suggestion(game)[2]
    if move["action"] == "sort":
        return sort(move["item"], move["to"])
    return fit(move["part"])


def restart():
    if not game.run:
        return view("There is nothing on the bench.", ok=False)
    game.start(game.run["job"])
    return view("Back in pieces. Take your time.")


def leave():
    if not game.run and not game.done:
        return view("", ok=False)
    game.run = None
    game.done = None
    return view("Back to the job board.")


def _dispatch(action, request):
    if action == "open":
        return view()
    if action == "difficulty":
        return set_level(request.get("level"))
    if action == "start":
        return start(request.get("job"))
    if action == "sort":
        return sort(request.get("item"), request.get("to"))
    if action == "fit":
        return fit(request.get("part"))
    if action == "unfit":
        return unfit()
    if action == "restart":
        return restart()
    if action == "hint":
        return hint()
    if action == "leave":
        return leave()
    if action == "reset":
        game.__init__()
        return view("A bare shelf. Every job is open.")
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
        refresh = getattr(js.window, "salvageYardRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass


__all__ = ["handle", "get_state", "load_state", "parts"]
