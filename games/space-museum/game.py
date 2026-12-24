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
  sign {first, second}               hang this room's sign (two words from the lists)
  card {slot, word}                  put a card word on one of this room's cases
  look {value}                       change a lit room's colours (0 to 3)
  hint                               open the next step of the suggestion ladder for this room's next unmet job
  use                                set up the whole answer (after the answer step is open)
  again                              close this room's suggestions
  difficulty {level}                 easy | normal | hard (told by the page, never saved)
  reset                              start over (everything)
"""

import json

import briefs
import catalogue
import hints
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
        self.known = set()          # finds already announced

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
        for oid in self.s.find_ids():
            if oid in self.known:
                continue
            self.known.add(oid)
            if oid not in self.s.new:
                self.s.new.append(oid)
                news.append("A find has arrived in the tray: %s." % self.cat.get(oid)["name"])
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

    # ---- words and colours -------------------------------------------------------------------------------------------
    def sign(self, first, second):
        if first not in rooms.SIGN_FIRST or second not in rooms.SIGN_SECOND:
            return self.view("Choose both words for the sign.", ok=False)
        if self.s.signs.get(self.s.room) == [first, second]:
            return self.view("The sign already says that.", ok=False)
        self.s.signs[self.s.room] = [first, second]
        return self.changed("The sign now says %s %s." % (first, second))

    def card(self, slot, word):
        if (self.s.room, slot) not in rooms.CASE_SLOTS or word not in rooms.CARD_WORDS:
            return self.view("A card goes on a case, with a word from the list.", ok=False)
        self.s.cards["%s.%s" % (self.s.room, slot)] = word
        return self.changed("Card on case: %s." % word)

    def look(self, value):
        if "%s.b" % self.s.room not in self.s.done:
            return self.view("Light this room's lamp first, then its colours are yours.", ok=False)
        if type(value) is not int or not 0 <= value < len(rooms.LOOKS):
            return self.view("There is no such look.", ok=False)
        if value:
            self.s.looks[self.s.room] = value
        else:
            self.s.looks.pop(self.s.room, None)
        return self.view("The room is in %s colours." % rooms.LOOKS[value])

    # ---- suggestions -------------------------------------------------------------------------------------------------
    def hint(self):
        job_id = hints.target(self.s)
        if job_id is None:
            return self.view("All three are done in this room.", ok=False)
        rung = self.s.rungs.get(job_id, 0)
        if rung >= hints.TOP:
            return self.view("That is every suggestion for this one.", ok=False)
        self.s.rungs[job_id] = 2 if self.difficulty == "easy" and rung == 0 else rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[self.s.rungs[job_id]])

    def use(self):
        job_id = hints.target(self.s)
        if job_id is None or self.s.rungs.get(job_id, 0) < 3:
            return self.view("Open the answer first.", ok=False)
        found = hints.answer(self.s, self.cat, job_id)
        if found is None:
            return self.view("No layout can be made from your collection yet.", ok=False)
        for oid in list(self.s.layout.get(self.s.room, {}).values()):
            layout.remove(self.s.layout, oid)
        for n, oid in enumerate(found):
            if oid:
                layout.place(self.s.layout, oid, self.s.room, str(n + 1))
                if oid in self.s.new:
                    self.s.new.remove(oid)
        return self.changed("The answer is set up. Anything else is back in the tray.")

    def again(self):
        job_id = hints.target(self.s)
        self.s.rungs.pop(job_id, None)
        return self.view("Suggestions are closed.")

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
    if action == "sign":
        return g.sign(request.get("first"), request.get("second"))
    if action == "card":
        return g.card(request.get("slot"), request.get("word"))
    if action == "look":
        return g.look(request.get("value"))
    if action == "hint":
        return g.hint()
    if action == "use":
        return g.use()
    if action == "again":
        return g.again()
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
    game.known = set(game.s.find_ids())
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
