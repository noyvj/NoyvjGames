"""Anomaly Catalogue -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view, see view.py):
  open                      the current view
  difficulty {level}        easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  room {id}                 go to a room ("r01".."r24"); floors above the Lobby open at 3 of 4 rooms below
  next                      go to the next open room that is not fully surveyed
  tap {x, y}                a tap on either frame, in drawing units (360 by 270)
  spot {key, frame}         the list view's tap: the object `key` in the "last" or "now" list
  file {kind}               name the kind of the thing just tapped; a wrong kind costs nothing
  close                     put the unfiled thing aside
  compare                   count one flip between the two frames (the page does the flipping)
  lens {x, y}               Look closer: count it and give the box to magnify
  hint                      open the next rung of the hint ladder (nudge, hint, answer); free
  catalogue                 the view plus the Field Catalogue
  reset                     start over (everything)
"""

import json
import math

import hints
import rooms
import scene
import state as state_module
import view as view_module

LEVELS = ("easy", "normal", "hard")
LENS_W, LENS_H = 120, 90
difficulty = "normal"


def _number(value, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= high:
        return None
    return float(value)


class Game:
    def __init__(self):
        self.state = state_module.State()
        self.pending = None            # the anomaly tapped and waiting for its kind (never saved)

    def view(self, message="", ok=True):
        return view_module.build(self.state, difficulty, self.pending, message, ok)

    def refuse(self, message):
        return self.view(message, ok=False)

    # ---- rooms ---------------------------------------------------------------------------------------------------------
    def goto(self, rid):
        if rid not in rooms.BY_ID:
            return self.refuse("There is no such room.")
        if not self.state.room_open(rid):
            floor = rooms.BY_ID[rid]["floor"]
            return self.refuse("That floor opens when %d rooms of the %s are surveyed." % (rooms.OPEN_AT, rooms.FLOOR_NAMES[floor - 1]))
        self.state.current = rid
        self.pending = None
        return self.view("Room %d, %s." % (rooms.NUMBER[rid], rooms.BY_ID[rid]["name"]))

    def next_room(self):
        start = rooms.ORDER.index(self.state.current)
        for step in range(1, len(rooms.ORDER)):
            rid = rooms.ORDER[(start + step) % len(rooms.ORDER)]
            if self.state.room_open(rid) and not self.state.surveyed(rid):
                return self.goto(rid)
        return self.refuse("Every room you can enter is surveyed.")

    # ---- looking and filing ----------------------------------------------------------------------------------------------
    def _touch(self, anomaly):
        """A tap or a list press. Every one counts; only a real difference opens a note."""
        rid = self.state.current
        self.state.taps += 1
        if anomaly is None:
            self.pending = None
            return self.view("Nothing different there.")
        if self.state.is_filed(rid, anomaly["id"]):
            self.pending = None
            return self.view("Already filed: entry %d, %s, %s." % (anomaly["number"], scene.KIND_NAMES[anomaly["kind"]].lower(), anomaly["name"]))
        self.pending = anomaly
        return self.view("Something is different here. What kind is it?")

    def tap(self, x, y):
        if x is None or y is None:
            return self.refuse("That tap is outside the room.")
        here = next((a for a in rooms.anomalies(self.state.current) if any(scene.inside(r, x, y) for r in a["rects"])), None)
        return self._touch(here)

    def spot(self, key, frame):
        last, now = scene.frames(rooms.BY_ID[self.state.current])
        if frame not in ("last", "now") or not any(o["id"] == key for o in (last if frame == "last" else now)):
            return self.refuse("There is nothing by that name in this frame.")
        return self._touch(next((a for a in rooms.anomalies(self.state.current) if a["id"] == key), None))

    def file(self, kind):
        anomaly = self.pending
        if anomaly is None:
            return self.refuse("Tap something that has changed first.")
        if kind != anomaly["kind"]:
            return self.refuse("Not that, try another.")
        s = self.state
        rid = s.current
        floor = rooms.BY_ID[rid]["floor"]
        above_was_open = floor < 6 and s.floor_open(floor + 1)
        s.filed.setdefault(rid, []).append(anomaly["id"])
        s.rungs.pop(rid, None)
        self.pending = None
        message = "Filed: entry %d, %s, %s." % (anomaly["number"], scene.KIND_NAMES[kind].lower(), anomaly["name"])
        if s.surveyed(rid):
            message += " Room surveyed."
        if floor < 6 and not above_was_open and s.floor_open(floor + 1):
            message += " The %s is now open." % rooms.FLOOR_NAMES[floor + 1]
        return self.view(message)

    def close(self):
        self.pending = None
        return self.view("Left for later.")

    def compare(self):
        self.state.compares += 1
        return self.view("")

    def lens(self, x, y):
        if x is None or y is None:
            return self.refuse("That is outside the room.")
        self.state.lens += 1
        out = self.view("Looking closer.")
        out["lens"] = [round(min(max(x - LENS_W / 2, 0), scene.W - LENS_W), 1), round(min(max(y - LENS_H / 2, 0), scene.H - LENS_H), 1), LENS_W, LENS_H]
        return out

    # ---- hints -----------------------------------------------------------------------------------------------------------
    def hint(self):
        s = self.state
        rid = s.current
        if s.surveyed(rid):
            return self.refuse("This room is surveyed. There is nothing left to point at.")
        rung = min(s.rungs.get(rid, 0), hints.cap(difficulty))
        if rung >= hints.cap(difficulty):
            if difficulty == "hard":
                return self.refuse("Hard has no answer step. The Difficulty choice can switch to Normal or Easy if you want it.")
            return self.refuse("That is every hint there is for this one.")
        s.rungs[rid] = rung + 1
        s.hinted.add(rid)
        return self.view({0: "Nudge opened.", 1: "Hint opened.", 2: "Answer opened."}[rung])


game = Game()


def _dispatch(g, action, request):
    global difficulty
    if action == "open":
        return g.view()
    if action == "difficulty":
        level = request.get("level")
        if level not in LEVELS:
            return g.refuse("That is not a difficulty.")
        difficulty = level
        return g.view()
    if action == "room":
        rid = request.get("id")
        return g.goto(rid if isinstance(rid, str) else None)
    if action == "next":
        return g.next_room()
    if action == "tap":
        return g.tap(_number(request.get("x"), scene.W), _number(request.get("y"), scene.H))
    if action == "spot":
        return g.spot(request.get("key"), request.get("frame"))
    if action == "file":
        return g.file(request.get("kind"))
    if action == "close":
        return g.close()
    if action == "compare":
        return g.compare()
    if action == "lens":
        return g.lens(_number(request.get("x"), scene.W), _number(request.get("y"), scene.H))
    if action == "hint":
        return g.hint()
    if action == "catalogue":
        out = g.view()
        out["catalogue"] = view_module.catalogue(g.state)
        return out
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    return game.state.to_dict()


def load_state(data):
    game.state.load(data)
    game.pending = None
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "anomalyCatalogueRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
