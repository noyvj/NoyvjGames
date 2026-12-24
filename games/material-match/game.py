"""Material Match -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back.
`get_state()` / `load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here
reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                          the current view, with the catalogue of figures and sources
  brief {id}                    look at a brief (all are open)
  next                          the next brief not yet cleared
  part {id}                     choose which part of the brief the next pick goes on
  put {material, part?}         put a material on a part
  take {part}                   take it off again
  check                         judge the picks; a wrong one costs nothing
  sort {by, descending}         order the shelf by name or by a property
  filter {family, clear, insulator, prop, op, limit}     show only some materials; clearfilter shows them all
  note {index}                  hear one point of view on this brief
  difficulty {level}            easy | normal | hard (never saved; only changes the hint ladder)
  hint                          the next rung of the hint ladder; useanswer puts the answer on the parts
  about                         the About panel's content
  reset                         start over (everything)
"""

import json

import achievements
import briefs
import check
import extras
import hints
import info
import materials
import shelf
import views

SCHEMA = 1
MAX_COUNT = 10 ** 9


def _count(value):
    if isinstance(value, bool) or not isinstance(value, int) or not 0 < value <= MAX_COUNT:
        return 0
    return value


def _ids(value, known):
    """A saved list of ids: strings the game knows, each once, in order."""
    out = []
    for item in value if isinstance(value, list) else []:
        if isinstance(item, str) and item in known and item not in out:
            out.append(item)
    return out


def _picks(bid, value):
    brief = briefs.BY_ID[bid]
    value = value if isinstance(value, dict) else {}
    return {p["id"]: value[p["id"]] for p in brief["parts"] if isinstance(value.get(p["id"]), str) and value[p["id"]] in materials.BY_ID}


difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


class Game:
    def __init__(self):
        self.brief = briefs.ALL[0]["id"]
        self.part = briefs.ALL[0]["parts"][0]["id"]
        self.picks = {}          # brief id -> {part id: material id} now on the parts
        self.best = {}           # brief id -> the last set of picks that cleared it
        self.cleared = []        # brief ids, in the order first cleared
        self.first = []          # cleared on the very first check
        self.tries = {}          # brief id -> times checked
        self.known = []          # materials that have been part of a working pick
        self.filtered = []       # briefs on which a filter was used
        self.notes = []          # points of view heard, as "brief:number"
        self.hints = {}          # brief id -> rungs of the hint ladder asked for
        self.sort = "name"
        self.descending = False
        self.filter = dict(shelf.NO_FILTER)
        self.verdict = None      # the last check of the brief on screen (not saved)
        self.unchecked = True    # no check yet since this brief was opened (not saved)

    def picks_of(self, bid):
        return self.picks.get(bid, self.best.get(bid, {}))

    # ---- choosing --------------------------------------------------------------------------------------------------
    def select(self, bid):
        self.brief = bid
        self.verdict = None
        self.unchecked = True
        parts = briefs.BY_ID[bid]["parts"]
        empty = [p["id"] for p in parts if p["id"] not in self.picks_of(bid)]
        self.part = empty[0] if empty else parts[0]["id"]

    def next_brief(self):
        order = [b["id"] for b in briefs.ALL]
        at = order.index(self.brief)
        for bid in order[at + 1:] + order[:at + 1]:
            if bid not in self.cleared:
                self.select(bid)
                return self.view("%s." % briefs.BY_ID[bid]["title"])
        return self.view("Every brief is cleared. The wall is full.", ok=False)

    def put(self, mid, part=None):
        brief = briefs.BY_ID[self.brief]
        part = part or self.part
        ids = [p["id"] for p in brief["parts"]]
        if mid not in materials.BY_ID or part not in ids:
            return self.view("That is not on the shelf.", ok=False)
        picks = self.picks[self.brief] = dict(self.picks_of(self.brief))
        picks[part] = mid
        self.verdict = None
        empty = [p for p in ids if p not in picks]
        self.part = empty[0] if empty else part
        name = next(p["name"] for p in brief["parts"] if p["id"] == part)
        return self.view("%s is on the %s." % (materials.name(mid), name.lower()))

    def take(self, part):
        picks = dict(self.picks_of(self.brief))
        if part not in picks:
            return self.view("There is nothing on that part.", ok=False)
        mid = picks.pop(part)
        self.picks[self.brief] = picks
        self.part = part
        self.verdict = None
        return self.view("%s is back on the shelf." % materials.name(mid))

    # ---- checking --------------------------------------------------------------------------------------------------
    def check(self):
        brief = briefs.BY_ID[self.brief]
        picks = dict(self.picks_of(self.brief))
        if len(picks) < len(brief["parts"]):
            return self.view("Put a material on every part first.", ok=False)
        self.tries[self.brief] = self.tries.get(self.brief, 0) + 1
        result = self.verdict = check.judge(brief, picks)
        first_look, self.unchecked = self.unchecked, False
        if not result["cleared"]:
            return self.view("Not yet. The notes say which figure misses; nothing is lost.")
        fresh = self.brief not in self.cleared
        if fresh:
            self.cleared.append(self.brief)
        if first_look and self.brief not in self.first:
            self.first.append(self.brief)
        self.best[self.brief] = picks
        for mid in picks.values():
            if mid not in self.known:
                self.known.append(mid)
        return self.view("Cleared: %s." % brief["title"] if fresh else "That works too.")

    # ---- the shelf -------------------------------------------------------------------------------------------------
    def set_sort(self, by, descending):
        if by not in shelf.SORTS:
            return self.view("The shelf cannot be sorted that way.", ok=False)
        self.sort, self.descending = by, descending is True
        words = "name" if by == "name" else materials.PROPS[by][0].lower()
        return self.view("Sorted by %s, %s first." % (words, "highest" if self.descending else "lowest"))

    def _mark_filtered(self):
        if self.brief not in self.filtered:
            self.filtered.append(self.brief)

    def set_filter(self, raw):
        self.filter = shelf.clean_filter(raw)
        if shelf.active(self.filter):
            self._mark_filtered()
        count = len(shelf.ordered(self.sort, self.descending, self.filter))
        return self.view("Showing %d of %d materials." % (count, materials.TOTAL))

    # ---- notes and hints -----------------------------------------------------------------------------------------
    def note(self, index):
        key = "%s:%s" % (self.brief, index)
        if isinstance(index, bool) or not isinstance(index, int) or key not in extras.ALL_NOTES:
            return self.view("There is no such note here.", ok=False)
        if key not in self.notes:
            self.notes.append(key)
        view = briefs.BY_ID[self.brief]["views"][index]
        return self.view("%s says: %s" % (view["who"], view["says"]))

    def hint(self):
        level = self.hints.get(self.brief, 0)
        if level >= hints.TOP_RUNG[difficulty]:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "Every rung is already showing.", ok=False)
        level = 1 if difficulty == "easy" and level == 0 else level        # AN-17: on Easy the first press opens two rungs
        self.hints[self.brief] = level + 1
        brief = briefs.BY_ID[self.brief]
        said = hints.shown(brief, self.part, level + 1)[-1]
        return self.view("%s: %s" % (said["label"], said["text"]))

    def use_answer(self):
        if min(self.hints.get(self.brief, 0), hints.TOP_RUNG[difficulty]) < hints.RUNGS:
            return self.view("Ask for the answer first.", ok=False)
        brief = briefs.BY_ID[self.brief]
        self.picks[self.brief] = dict(brief["answer"])
        self.verdict = None
        return self.view("On the parts: %s. Check the pick when you are ready." % hints.answer_words(brief))

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.brief != briefs.ALL[0]["id"]:
            data["brief"] = self.brief
        picks = {b: dict(p) for b, p in sorted(self.picks.items()) if p != self.best.get(b, {})}
        if picks:
            data["picks"] = picks
        if self.cleared:
            data["cleared"] = list(self.cleared)
            data["best"] = {b: dict(self.best[b]) for b in self.cleared}
        for key in ("first", "known", "filtered", "notes"):
            if getattr(self, key):
                data[key] = list(getattr(self, key))
        for key in ("tries", "hints"):
            if getattr(self, key):
                data[key] = dict(sorted(getattr(self, key).items()))
        if self.sort != "name" or self.descending:
            data["sort"] = [self.sort, self.descending]
        if shelf.active(self.filter):
            data["filter"] = dict(self.filter)
        earned = achievements.earned(self)
        if earned:
            data["achievements_earned"] = earned       # for the hub's pages; worked out again on load, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved picks are judged again against today's figures: a
        brief stays cleared only if its saved pick still works."""
        data = data if isinstance(data, dict) else {}
        self.__init__()
        best = data.get("best") if isinstance(data.get("best"), dict) else {}
        for bid in _ids(data.get("cleared"), briefs.BY_ID):
            picks = _picks(bid, best.get(bid))
            if check.judge(briefs.BY_ID[bid], picks)["cleared"]:
                self.cleared.append(bid)
                self.best[bid] = picks
        self.first = [b for b in _ids(data.get("first"), briefs.BY_ID) if b in self.cleared]
        self.known = _ids(data.get("known"), materials.BY_ID)
        for bid in self.cleared:
            self.known += [m for m in self.best[bid].values() if m not in self.known]
        self.filtered = _ids(data.get("filtered"), briefs.BY_ID)
        raw = data.get("picks") if isinstance(data.get("picks"), dict) else {}
        self.picks = {b: _picks(b, p) for b, p in raw.items() if b in briefs.BY_ID}
        raw = data.get("tries") if isinstance(data.get("tries"), dict) else {}
        self.tries = {b: _count(n) for b, n in raw.items() if b in briefs.BY_ID and _count(n)}
        self.notes = _ids(data.get("notes"), extras.ALL_NOTES)
        raw = data.get("hints") if isinstance(data.get("hints"), dict) else {}
        self.hints = {b: min(_count(n), hints.RUNGS) for b, n in raw.items() if b in briefs.BY_ID and _count(n)}
        sort = data.get("sort")
        if isinstance(sort, list) and len(sort) == 2 and sort[0] in shelf.SORTS:
            self.sort, self.descending = sort[0], sort[1] is True
        self.filter = shelf.clean_filter(data.get("filter"))
        bid = data.get("brief")
        self.select(bid if isinstance(bid, str) and bid in briefs.BY_ID else self.brief)

    def view(self, message="", ok=True):
        out = views.build(self, hints.TOP_RUNG[difficulty])
        out["difficulty"] = difficulty
        out["ok"], out["message"] = ok, message
        return out


game = Game()


def set_difficulty(g, level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return g.view("That is not a difficulty.", ok=False)
    difficulty = level
    return g.view("")


def _dispatch(g, action, request):
    if action == "difficulty":
        return set_difficulty(g, request.get("level"))
    def text(key):
        value = request.get(key)
        return value if isinstance(value, str) else ""

    if action == "open":
        out = g.view()
        out["catalog"] = views.catalog()
        return out
    if action == "about":
        out = g.view()
        out["about"] = info.about()
        return out
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "brief":
        if text("id") not in briefs.BY_ID:
            return g.view("There is no such brief.", ok=False)
        g.select(text("id"))
        return g.view("%s." % briefs.BY_ID[g.brief]["title"])
    if action == "next":
        return g.next_brief()
    if action == "part":
        if text("id") not in [p["id"] for p in briefs.BY_ID[g.brief]["parts"]]:
            return g.view("This brief has no such part.", ok=False)
        g.part = text("id")
        return g.view()
    if action == "put":
        return g.put(text("material"), text("part") or None)
    if action == "take":
        return g.take(text("part"))
    if action == "check":
        return g.check()
    if action == "note":
        return g.note(request.get("index"))
    if action == "hint":
        return g.hint()
    if action == "useanswer":
        return g.use_answer()
    if action == "sort":
        return g.set_sort(text("by"), request.get("descending"))
    if action == "filter":
        return g.set_filter(request)
    if action == "clearfilter":
        return g.set_filter({})
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about
    this game's view). Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "materialMatchRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
