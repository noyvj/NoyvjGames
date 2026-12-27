"""Fogwalk -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  difficulty {level}      easy | normal | hard (display only, never saved; the page remembers it)
  start {valley}          go to a valley ("v1" ... "v12", or a Night walk "n-17"); a visit already begun carries on
  set {cell}              set a lantern down (with none spare, the oldest unkept one comes)
  lift {cell}             pick a lantern up
  pin {cell}              keep a lantern where it is (or stop keeping it)
  hint                    one step at a time: which way, what the rule is, then one move made for you (and again for the next)
  restart                 walk this valley again: lanterns back, map and catalogue kept
  leave                   go back to the gate list
  reset                   start the whole game over
"""

import json

import info
import landmarks
import planner
import state as states
import terrain
import view as views
import world

game = states.State()
level = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "difficulty": level, "levels": views.levels(level), "valley": views.valley_view(game, level),
           "board": views.board(game), "great_map": views.great_map(game), "catalogue": views.catalogue(game), "stats": views.stats(game),
           "info": info.view()}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def refused(message):
    return view(message, ok=False, refused=True)


def _report(result, made=""):
    """The words for what a move turned up."""
    lines = [made] if made else []
    if result["new"]:
        lines.append("Catalogued: " + ", ".join(landmarks.BY_ID[i]["name"] for i in result["new"]) + ".")
    if result["done"]:
        lines.append("Every landmark here is found." if game.current in world.CAMPAIGN else "Night walk finished.")
    if result["charted"]:
        lines.append("No fog left: the whole valley is on your map.")
    return view(" ".join(lines), new=result["new"], done=result["done"], charted=result["charted"])


def _cell(data):
    valley = game.valley
    return states.whole(data.get("cell"), 0, len(valley["ground"]) - 1) if valley else None


def _move(action, data):
    if game.run is None:
        return refused("Choose a valley first.")
    cell = _cell(data)
    if cell is None:
        return refused("That square is not in this valley.")
    why = {"set": game.place, "lift": game.lift, "pin": game.pin}[action](cell)
    if why:
        return refused(why)
    game.rung, game.said = 0, ""
    name = terrain.square_name(cell, game.valley["n"])
    made = {"set": "Lantern set at %s." % name, "lift": "Lantern picked up from %s." % name,
            "pin": ("The lantern at %s stays." if cell in game.run["pins"] else "The lantern at %s may be moved again.") % name}[action]
    return _report(game.look(), made)


def _hint():
    if game.run is None:
        return refused("Choose a valley first.")
    mark = game.aim()
    valley, run = game.valley, game.run
    if mark is None and planner.explore(valley, run["lamps"], game.seen()) is None:
        game.rung, game.said = 0, "There is nothing left to find or chart here."
        return view(game.said)
    run["hinted"] = True
    game.rung = min(game.rung + 1, 3)
    if game.rung == 1:
        if mark:
            way, steps = terrain.compass(valley, mark["cells"][0])
            game.said = "Try the thing %s of the gate, about %d steps out. Ask again for what it needs." % (way, steps)
        else:
            game.said = "Everything here is catalogued. Some ground is still in the fog. Ask again for how to chart it."
        return view(game.said)
    if game.rung == 2:
        if mark:
            game.said = "It is %s: %s Ask again and one move is made for you." % (landmarks.RULE_WORD[mark["rule"]].lower(), landmarks.RULE_TEXT[mark["rule"]])
        else:
            game.said = "Walk your lanterns toward the dark squares. Ask again and one move is made for you."
        return view(game.said)
    kept = run["pins"]                  # a suggestion never picks up a lantern the player is keeping
    move = planner.toward(valley, run["lamps"], mark, kept) if mark else planner.explore(valley, run["lamps"], game.seen(), kept)
    if move is None:
        game.said = "Lift the lanterns you have kept and ask again."
        return view(game.said)
    kind, cell = move
    getattr(game, {"set": "place", "lift": "lift"}[kind])(cell)
    game.said = "%s the lantern at %s. Ask again for the next move." % ("Set" if kind == "set" else "Picked up", terrain.square_name(cell, valley["n"]))
    reply = _report(game.look(), game.said)
    reply["moved"] = cell
    return reply


def _handle(data):
    global level
    action = data.get("action")
    if action == "open":
        return view()
    if action == "difficulty":
        if data.get("level") not in views.LEVEL_IDS:
            return refused("Unknown difficulty.")
        level = data["level"]
        return view()
    if action == "start":
        if not world.known(data.get("valley")):
            return refused("There is no such valley.")
        result = game.start(data["valley"])
        return _report(result, "%s. %s" % (game.valley["name"], game.valley["blurb"]))
    if action in ("set", "lift", "pin"):
        return _move(action, data)
    if action == "hint":
        return _hint()
    if action == "restart":
        if game.run is None:
            return refused("Choose a valley first.")
        game.again()
        return view("Back at the gate. Your map is still drawn.")
    if action == "leave":
        game.current = None
        game.rung, game.target, game.said = 0, None, ""
        return view()
    if action == "reset":
        game.__init__()
        return view("A clean book and a dark valley.")
    return {"error": "unknown action: %r" % (action,)}


def handle(text):
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"error": "not JSON"})
    if not isinstance(data, dict):
        return json.dumps({"error": "not a request"})
    return json.dumps(_handle(data))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page: a no-op."""
    try:
        import js
        refresh = getattr(js.window, "fogwalkRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
