"""Fog Rescue -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  wood {id}                 walk into a wood (its chapter must be open)
  step {by}                 the wood before or after (-1 or 1), among the open ones
  next                      the next open wood not yet cleared
  light {n}                 move the flame to lantern n (0 is the first in reading order)
  back                      step back one lantern
  restore                   put the wood back to the start
  check                     can everyone still be brought home from here? (free)
  hint                      open the next rung of this wood's hint ladder (nudge, hint, answer); free
  route                     light the whole remaining route (after the answer rung is open)
  difficulty {level}        easy, normal or hard: how much help is shown, and the bar for a flame mark; never the rules
  reset                     start over (everything)
"""

import json

import achievements
import cast
import goals
import info
import render
import solver
import wood
import woods

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
SLACK = {"easy": 2, "normal": 0, "hard": 0}       # lanterns over the fewest that still earn a flame mark
MAX_SEQUENCE = 200
MAX_NUMBER = 10 ** 9

_WOODS, _DEAD = {}, {}


def wood_of(wood_id):
    if wood_id not in _WOODS:
        _WOODS[wood_id] = wood.Wood(woods.BY_ID[wood_id])
    return _WOODS[wood_id]


def route_from(wood_id, state):
    """The shortest route home from here (None if there is none), remembered."""
    key = (wood_id, state)
    if key not in _DEAD:
        if len(_DEAD) > 4000:
            _DEAD.clear()
        _DEAD[key] = solver.solve(wood_of(wood_id), state)
    return _DEAD[key]


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def lanterns(n):
    return "%d lantern%s" % (n, "" if n == 1 else "s")


def listed(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


class Game:
    def __init__(self):
        self.current = woods.ORDER[0]
        self.seq = {}                    # wood id -> lanterns lit in the walk now standing there
        self.best = {}                   # wood id -> the shortest walk that has brought everyone home
        self.tags = set()                # wood ids with a flame mark
        self.rungs = {}                  # wood id -> hint rungs open
        self.tally = {"lit": 0, "backs": 0, "restores": 0}
        self.waited = False
        self.difficulty = "normal"       # the page tells the engine; never saved
        self.trails = None               # what the last action made everyone walk (for the page's animation)

    # ---- the wood ------------------------------------------------------------------------------------------------------
    @property
    def wood(self):
        return wood_of(self.current)

    def sequence(self):
        return self.seq.get(self.current, [])

    def state(self):
        return self.wood.play(self.sequence())

    def done_in(self, chapter):
        return sum(1 for w in woods.CHAPTERS[chapter]["woods"] if w["id"] in self.best)

    def open_chapter(self, chapter):
        return chapter == 0 or self.done_in(chapter - 1) >= woods.OPEN_AT

    def open_ids(self):
        return [i for i in woods.ORDER if self.open_chapter(woods.CHAPTER_OF[i]) or i in self.best]

    def labels(self):
        return cast.who(self.wood.kinds, self.wood.names)

    def enter(self, wood_id):
        self.current = wood_id
        return self.view("%s. %s" % (woods.BY_ID[wood_id]["name"], self._progress()))

    def _progress(self):
        state = self.state()
        if self.wood.home(state):
            return "Everyone is home here."
        lost = [name for name, pos in zip(self.labels(), state[1:]) if pos != self.wood.cabin]
        return "%s %s lost." % (listed(lost), "is" if len(lost) == 1 else "are")

    # ---- moving the flame ----------------------------------------------------------------------------------------------
    def _walked(self, before, after):
        cabin = self.wood.cabin
        out = []
        for name, was, now in zip(self.labels(), before[1:], after[1:]):
            if was != now:
                out.append("%s is home." % name if now == cabin else "%s moves to %s." % (name, self.wood.name_of(now)))
        return " ".join(out) or "Nobody moves."

    def _light(self, n):
        """Light lantern n if it is allowed: (done, the sentence to show)."""
        state = self.state()
        if self.wood.home(state):
            return False, "Everyone is home. Restore the wood to walk it again."
        step = self.wood.light(state, n)
        if step is None:
            if n == state[0]:
                return False, "Your flame is already on that lantern."
            if _int(n, 0, len(self.wood.lanterns) - 1) is None:
                return False, "There is no such lantern."
            return False, "Lantern %d is too far for the flame to jump from here." % (n + 1)
        if len(self.sequence()) >= MAX_SEQUENCE:
            return False, "That is a very long walk. Restore the wood and set out again."
        self.seq.setdefault(self.current, []).append(n)
        self.tally["lit"] += 1
        self.trails = step[1]
        if self.wood.home(step[0]):
            return True, "Lantern %d lit. %s" % (n + 1, self._record())
        return True, "Lantern %d lit. %s" % (n + 1, self._walked(state, step[0]))

    def light(self, n):
        done, message = self._light(n)
        return self.view(message, ok=done)

    def _record(self):
        """Keep what reaching home earns. Returns the sentence to show."""
        walk = list(self.sequence())
        data = woods.BY_ID[self.current]
        fresh = self.current not in self.best
        was_open = [self.open_chapter(i) for i in range(len(woods.CHAPTERS))]
        had_mark = self.current in self.tags
        if fresh or len(walk) < len(self.best[self.current]):
            self.best[self.current] = walk
        if len(walk) <= data["par"] + SLACK[self.difficulty]:
            self.tags.add(self.current)
        out = "Everyone is home, with %s." % lanterns(len(walk))
        if self.current in self.tags and not had_mark:
            out += " Flame mark earned."
        for i, chapter in enumerate(woods.CHAPTERS):
            if self.open_chapter(i) and not was_open[i]:
                out += " A new part of the forest is open: %s." % chapter["name"]
        return out

    def _was_stuck(self):
        state = self.state()
        return not self.wood.home(state) and route_from(self.current, state) is None

    def back(self):
        if not self.sequence():
            return self.view("You are at the start already.", ok=False)
        stuck = self._was_stuck()
        self.seq[self.current].pop()
        if not self.seq[self.current]:
            del self.seq[self.current]
        self.tally["backs"] += 1
        self.waited = self.waited or stuck
        return self.view("One lantern back.")

    def restore(self):
        if not self.sequence():
            return self.view("The wood is at its start already.", ok=False)
        stuck = self._was_stuck()
        del self.seq[self.current]
        self.tally["restores"] += 1
        self.waited = self.waited or stuck
        return self.view("The wood is as you found it.")

    def check(self):
        state = self.state()
        if self.wood.home(state):
            return self.view("Everyone is home already.")
        route = route_from(self.current, state)
        if route is None:
            return self.view("No. From here nobody can bring everyone home. Step back or Restore; nothing is lost.")
        if self.difficulty == "hard":
            return self.view("Yes, everyone can still get home from here.")
        return self.view("Yes. From here it takes %s at the fewest." % lanterns(len(route)))

    # ---- hints ---------------------------------------------------------------------------------------------------------
    def hint(self):
        if self.wood.home(self.state()):
            return self.view("Everyone is home here. There is nothing to suggest.", ok=False)
        rung = self.rungs.get(self.current, 0)
        if rung >= 3:
            return self.view("That is every suggestion there is for this wood.", ok=False)
        self.rungs[self.current] = rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung + 1])

    def route(self):
        if self.rungs.get(self.current, 0) < 3:
            return self.view("Open the answer first.", ok=False)
        route = route_from(self.current, self.state())
        if not route:
            return self.view("There is no route from here. Step back or Restore.", ok=False)
        trails = [[] for _ in self.wood.kinds]
        for n in route:
            done, message = self._light(n)
            if not done:
                return self.view(message, ok=False)
            trails = [a + list(b) for a, b in zip(trails, self.trails)]
        self.trails = trails
        return self.view(message)

    def _hint_view(self, state):
        rung = self.rungs.get(self.current, 0)
        out = {"rung": rung, "nudge": "", "hint": "", "answer": "", "ghost": None, "route": []}
        if not rung or self.wood.home(state):
            return out
        route = route_from(self.current, state)
        if route is None:
            out["nudge"] = "From here nobody can bring everyone home. Step back or Restore the wood; nothing is lost."
            return out
        out["nudge"] = self._nudge(state, route)
        if rung >= 2:
            out["hint"] = "Light lantern %d next." % (route[0] + 1)
            out["ghost"] = route[0]
        if rung >= 3:
            out["answer"] = "Light %s, in that order." % ", then ".join(str(n + 1) for n in route)
            out["route"] = route
        return out

    def _nudge(self, state, route):
        now = state
        for i, n in enumerate(route):
            after = self.wood.light(now, n)[0]
            for k, kind in enumerate(self.wood.kinds):
                if after[k + 1] != now[k + 1]:
                    lead = "First walk the flame closer, then think about" if i else "Think about"
                    return "%s %s first. %s" % (lead, self.labels()[k], cast.KINDS[kind][1])
            now = after
        return "Look at who can see each lantern."

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != woods.ORDER[0]:
            data["current"] = self.current
        if self.seq:
            data["seq"] = {k: list(v) for k, v in self.seq.items()}
        if self.best:
            data["best"] = {k: list(v) for k, v in self.best.items()}
        if self.tags:
            data["tags"] = sorted(self.tags)
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if any(self.tally.values()):
            data["tally"] = dict(self.tally)
        if self.waited:
            data["waited"] = True
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved walks are walked again, not trusted."""
        data = data if isinstance(data, dict) else {}
        level = self.difficulty
        self.__init__()
        self.difficulty = level

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def walk_of(wood_id, walk):
            if wood_id not in woods.BY_ID or not isinstance(walk, (list, tuple)) or not 0 < len(walk) <= MAX_SEQUENCE:
                return None
            if any(_int(n, 0, 99) is None for n in walk):
                return None
            return list(walk) if wood_of(wood_id).play(walk) is not None else None

        for wood_id, walk in table("best").items():
            walk = walk_of(wood_id, walk)
            if walk and wood_of(wood_id).home(wood_of(wood_id).play(walk)):
                self.best[wood_id] = walk
        for wood_id, walk in table("seq").items():
            walk = walk_of(wood_id, walk)
            if walk:
                self.seq[wood_id] = walk
        tags = data.get("tags")
        for wood_id in tags if isinstance(tags, list) else []:
            if isinstance(wood_id, str) and wood_id in self.best and len(self.best[wood_id]) <= woods.BY_ID[wood_id]["par"] + SLACK["easy"]:
                self.tags.add(wood_id)
        for wood_id, n in table("rungs").items():
            if wood_id in woods.BY_ID and _int(n, 1, 3):
                self.rungs[wood_id] = n
        for key in self.tally:
            self.tally[key] = _int(table("tally").get(key), 0, default=0)
        self.waited = data.get("waited") is True
        current = data.get("current")
        if isinstance(current, str) and current in self.open_ids():
            self.current = current

    # ---- the view ------------------------------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(list(self.best), list(self.tags), self.waited)

    def _preview(self, state, n):
        """What lighting lantern n would do, as much as the difficulty shows: (words, ghost positions)."""
        if self.difficulty == "hard" or self.wood.home(state):
            return "", []
        after = self.wood.light(state, n)[0]
        movers = [(k, name, after[k + 1]) for k, name in enumerate(self.labels()) if after[k + 1] != state[k + 1]]
        if not movers:
            return "Nobody would move.", []
        if self.difficulty == "normal":
            return "%s would move." % listed([m[1] for m in movers]), []
        words = "; ".join("%s to %s" % (name, "the cabin" if cell == self.wood.cabin else self.wood.name_of(cell)) for _k, name, cell in movers)
        ghosts = [{"kind": self.wood.kinds[k], "col": cell % self.wood.w, "row": cell // self.wood.w} for k, _name, cell in movers]
        return "Would walk: %s." % words, ghosts

    def _wood_view(self):
        wd, data = self.wood, woods.BY_ID[self.current]
        state = self.state()
        chapter = woods.CHAPTER_OF[self.current]
        home = wd.home(state)
        lamps = []
        for n, cell in enumerate(wd.lanterns):
            row, col = wd.rc(cell)
            reach = not home and n in wd.links[state[0]]
            preview, ghosts = self._preview(state, n) if reach else ("", [])
            lamps.append({"n": n, "col": col, "row": row, "cell": wd.name_of(cell), "flame": n == state[0], "reach": reach,
                          "cabin": cell == wd.cabin, "preview": preview, "ghosts": ghosts})
        creatures = []
        for k, (kind, name, cell) in enumerate(zip(wd.kinds, self.labels(), state[1:])):
            row, col = wd.rc(cell)
            trail = self.trails[k] if self.trails else ()
            creatures.append({"key": "%s:%d" % (self.current, k), "kind": kind, "name": name, "col": col, "row": row, "cell": wd.name_of(cell),
                              "home": cell == wd.cabin, "trail": [[c % wd.w, c // wd.w] for c in trail]})
        cabin_row, cabin_col = wd.rc(wd.cabin)
        label = "%s, a wood %d tiles wide and %d tall. The cabin is at %s." % (data["name"], wd.w, wd.h, wd.name_of(wd.cabin))
        return {"id": self.current, "name": data["name"], "chapter": chapter + 1, "chapter_name": woods.CHAPTERS[chapter]["name"],
                "intro": woods.CHAPTERS[chapter]["intro"], "number": int(self.current.split("w")[1]), "w": wd.w, "h": wd.h, "glow": wd.glow,
                "reach": wd.reach, "par": data["par"], "used": len(self.sequence()), "walk": [n + 1 for n in self.sequence()],
                "home": home, "cleared": self.current in self.best, "best": len(self.best.get(self.current, ())),
                "tag": self.current in self.tags, "cabin": {"col": cabin_col, "row": cabin_row},
                "svg": render.board_svg(wd, state[0], label), "lanterns": lamps, "creatures": creatures,
                "open": [[c % wd.w, c // wd.w] for c in sorted(wd.open)], "lit": [[c % wd.w, c // wd.w] for c in wd.lit_cells(state[0])],     # for the text view
                "kinds": [{"kind": k, "label": cast.KINDS[k][0], "rule": cast.KINDS[k][1]} for k in wood.KINDS if k in wd.kinds],
                "hint": self._hint_view(state)}

    def _chapters(self):
        out = []
        for i, chapter in enumerate(woods.CHAPTERS):
            opened = self.open_chapter(i)
            rows = [{"id": w["id"], "number": n + 1, "name": w["name"], "cleared": w["id"] in self.best, "tag": w["id"] in self.tags,
                     "open": opened or w["id"] in self.best, "current": w["id"] == self.current} for n, w in enumerate(chapter["woods"])]
            need = "" if opened else "Opens when %d woods of %s are cleared (%d so far)." % (
                woods.OPEN_AT, woods.CHAPTERS[i - 1]["name"], self.done_in(i - 1))
            out.append({"number": i + 1, "name": chapter["name"], "open": opened, "need": need, "woods": rows, "done": self.done_in(i),
                        "total": len(rows)})
        return out

    def _cards(self):
        """The Lost and Found board: one card per cleared wood, with who came home."""
        out = []
        for wood_id in woods.ORDER:
            if wood_id in self.best:
                wd = wood_of(wood_id)
                out.append({"id": wood_id, "name": woods.BY_ID[wood_id]["name"], "tag": wood_id in self.tags, "used": len(self.best[wood_id]),
                            "home": [{"kind": k, "name": name} for k, name in zip(wd.kinds, cast.who(wd.kinds, wd.names))]})
        return out

    def _cast(self):
        counts = {}
        met = set()
        for wood_id in self.best:
            wd = wood_of(wood_id)
            met.update(wd.names)
            for kind in wd.kinds:
                counts[kind] = counts.get(kind, 0) + 1
        kinds = [{"id": k, "label": cast.KINDS[k][0], "line": cast.KINDS[k][1], "count": counts.get(k, 0)} for k in wood.KINDS]
        people = [{"id": i, "name": name if i in met else "Not met yet", "line": line if i in met else "", "met": i in met}
                  for i, (name, line) in cast.TRAVELLERS.items()]
        return {"kinds": kinds, "travellers": people, "met": len(met), "total": len(people)}

    def view(self, message="", ok=True):
        facts = self.facts()
        cleared = len(self.best)
        people = self._cast()
        creatures_home = sum(k["count"] for k in people["kinds"] if k["id"] != "traveller")
        out = {"ok": ok, "message": message, "difficulty": self.difficulty, "wood": self._wood_view(), "chapters": self._chapters(),
               "totals": {"cleared": cleared, "total": woods.TOTAL, "percent": int(100 * cleared / woods.TOTAL), "creatures": creatures_home,
                          "travellers": people["met"], "travellers_total": people["total"], "tags": len(self.tags), "lit": self.tally["lit"],
                          "backs": self.tally["backs"], "restores": self.tally["restores"]},
               "cards": self._cards(), "cast": people, "icons": {k: render.icon(k) for k in wood.KINDS},
               "forest": render.forest_svg(woods.CHAPTERS, self.best, "Forest map: %d of %d paths lit." % (cleared, woods.TOTAL)),
               "goals": goals.next_goals(facts), "info": info.view(), "achievements": achievements.view(facts),
               "achievements_summary": achievements.summary(facts)}
        self.trails = None
        return out


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.difficulty
        g.__init__()
        g.difficulty = level
        return g.view("Starting over.")
    if action == "wood":
        wood_id = request.get("id")
        if not isinstance(wood_id, str) or wood_id not in woods.BY_ID:
            return g.view("There is no such wood.", ok=False)
        if wood_id not in g.open_ids():
            return g.view(g._chapters()[woods.CHAPTER_OF[wood_id]]["need"], ok=False)
        return g.enter(wood_id)
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        ids = g.open_ids()
        if not by or g.current not in ids:
            return g.view("There is no such wood.", ok=False)
        return g.enter(ids[(ids.index(g.current) + by) % len(ids)])
    if action == "next":
        at = woods.ORDER.index(g.current) + 1
        ids = set(g.open_ids())
        waiting = [i for i in woods.ORDER[at:] + woods.ORDER[:at] if i in ids and i not in g.best]
        if not waiting:
            return g.view("Every wood is cleared. The forest is quiet tonight.", ok=False)
        return g.enter(waiting[0])
    if action == "light":
        return g.light(_int(request.get("n"), default=-1))
    if action == "back":
        return g.back()
    if action == "restore":
        return g.restore()
    if action == "check":
        return g.check()
    if action == "hint":
        return g.hint()
    if action == "route":
        return g.route()
    if action == "difficulty":
        if request.get("level") not in LEVELS:
            return g.view("Difficulty is easy, normal or hard.", ok=False)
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
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "fogRescueRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
