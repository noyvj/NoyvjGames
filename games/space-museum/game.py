"""Space Museum -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                               the current view
  room {id}                          walk into a room
  step {by}                          the room before or after (-1 or 1)
  place {object, slot}               put a held object in a slot of this room (a full slot swaps, or sends its object to the tray)
  remove {object}                    send an object back to the tray
  seen                               mark every new arrival as looked at
  difficulty {level}                 easy | normal | hard (told by the page, never saved)
  reset                              start over (everything)
"""

import json

import briefs
import catalogue
import layout
import rooms
import state
import view

LEVELS = ("easy", "normal", "hard")


class Game:
    def __init__(self):
        self.s = state.State()
        self.cat = catalogue.Catalogue()
        self.difficulty = "normal"

    def view(self, message="", ok=True):
        return view.build(self.s, self.cat, self.difficulty, message, ok)

    # ---- progress ----------------------------------------------------------------------------------------------------
    def check_jobs(self):
        """Record every job the layout now meets. Returns sentences about what has just happened."""
        news = []
        for job_id, room, kind, _text, clauses, note in rooms.jobs():
            if job_id not in self.s.done and briefs.met(clauses, layout.placed(self.s.layout, room["id"], self.cat)):
                self.s.done.append(job_id)
                news.append("The %s lamp is lit." % room["name"] if kind == "b" else
                            "%s met in the %s." % (rooms.KIND_NAMES[kind], room["name"]))
                news.append(note)
        return news

    def changed(self, words):
        return self.view(" ".join([words] + self.check_jobs()))

    # ---- moving and placing ------------------------------------------------------------------------------------------
    def go(self, room_id):
        if not isinstance(room_id, str) or room_id not in rooms.BY_ID:
            return self.view("There is no such room.", ok=False)
        self.s.room = room_id
        return self.view("%s." % rooms.BY_ID[room_id]["name"])

    def step(self, by):
        if by not in (-1, 1) or isinstance(by, bool):
            return self.view("There is no such room.", ok=False)
        return self.go(rooms.ORDER[(rooms.ORDER.index(self.s.room) + by) % len(rooms.ORDER)])

    def held(self, oid):
        return isinstance(oid, str) and oid in self.s.held_ids() and self.cat.get(oid) is not None

    def place(self, oid, slot):
        if not self.held(oid):
            return self.view("That is not in your collection.", ok=False)
        if not layout.valid_slot(self.s.room, slot):
            return self.view("There is no such place in this room.", ok=False)
        if layout.where(self.s.layout, oid) == (self.s.room, slot):
            return self.view("It is already there.", ok=False)
        layout.place(self.s.layout, oid, self.s.room, slot)
        if oid in self.s.new:
            self.s.new.remove(oid)
        room = rooms.BY_ID[self.s.room]
        return self.changed("%s set on %s." % (self.cat.get(oid)["name"], rooms.slot_names(room)[int(slot) - 1]))

    def remove(self, oid):
        if not isinstance(oid, str) or not layout.remove(self.s.layout, oid):
            return self.view("That is not on display.", ok=False)
        obj = self.cat.get(oid)
        return self.changed("%s is back in the tray." % (obj["name"] if obj else "It"))

    def mark_seen(self):
        self.s.new = []
        return self.view("New arrivals noted.")


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        keep, level = g.cat, g.difficulty
        g.__init__()
        g.cat, g.difficulty = keep, level
        return g.view("The museum is as you first found it.")
    if action == "room":
        return g.go(request.get("id"))
    if action == "step":
        return g.step(request.get("by"))
    if action == "place":
        return g.place(request.get("object"), request.get("slot"))
    if action == "remove":
        return g.remove(request.get("object"))
    if action == "seen":
        return g.mark_seen()
    if action == "difficulty":
        if request.get("level") not in LEVELS:
            return g.view("That is not a difficulty.", ok=False)
        g.difficulty = request["level"]
        return g.view()
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    data = game.s.to_dict()
    if data:
        data["schema"] = state.SCHEMA
    return data


def load_state(data):
    game.s.load(data)
    game.check_jobs()
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "spaceMuseumRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
