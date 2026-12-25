"""Three Sides of the Story -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back (view.py builds it).
`get_state()` / `load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random
source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  thread {id}               switch to ilse, dev, rosa or council
  pick {i}                  give answer i of the current scene
  rewind {to}               go back so that only the first `to` answers of this thread stand
  day {thread, day}         open a thread from the week map; a day already behind you rewinds to it
  compare {event}           mark a moment as compared (needs two sides seen)
  card {id}                 read a fact card
  hint                      open the next rung of this scene's hint ladder (nudge, hint, answer); free
  take                      walk to the scene the answer rung points at
  difficulty {level}        easy, normal or hard: how much help is shown; never the rules
  reset                     start over (everything)
"""

import json

import achievements
import events
import notebook
import view
from cards import CARDS
from events_week import EVENTS
from graph import choose, open_choices, start, walk
from reach import route_to
from story import PEOPLE, STORIES, THREADS, VIEWS

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
MAX_NUMBER = 10 ** 9
ALL_SCENES = {sid: s for t in THREADS for sid, s in STORIES[t]["scenes"].items()}
ALL_ENDINGS = [e for t in THREADS for e in STORIES[t]["endings"]]
VERSIONS_TOTAL = len(EVENTS) * len(VIEWS)


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Game:
    def __init__(self):
        self.current = VIEWS[0]
        self.paths = {t: [] for t in THREADS}      # the answers standing in each thread
        self.seen = set()                          # scene ids ever answered or arrived at
        self.endings = set()
        self.versions = {}                         # thread -> event id -> the reservoir bucket it was last told at
        self.compared = set()
        self.cards = set()
        self.rungs = {}                            # scene id (or "thread:end") -> hint rungs open
        self.rewinds = 0
        self.last = None                           # [thread, reservoir] of the latest ending reached
        self.difficulty = "normal"                 # the page tells the engine; never saved

    # ---- state ---------------------------------------------------------------------------------------------------------
    def states(self, thread):
        """The state before each standing answer, and the one after the last."""
        state = start(STORIES[thread])
        out = [state]
        for index in self.paths[thread]:
            state = choose(STORIES[thread], state, index)
            out.append(state)
        return out

    def carried(self):
        out = set()
        for thread in THREADS:
            out.update("%s:%s" % (thread, f) for f in walk(STORIES[thread], self.paths[thread])["flags"])
        return out

    def world_reservoir(self, thread, day, state):
        """This thread's own reservoir, moved by what the other people did earlier in the week (the council hears all of it)."""
        total = state["stats"]["reservoir"]
        before = 8 if thread == "council" else day
        for other in VIEWS:
            if other == thread:
                continue
            story = STORIES[other]
            sid = story["first"]
            for index in self.paths[other]:
                scene = story["scenes"][sid]
                choice = scene["choices"][index]
                if scene["day"] < before:
                    total += choice["do"].get("reservoir", 0)
                sid = choice["to"]
        return total

    def _arrive(self):
        """The scene on screen is now met: remember it, and how its moment was told."""
        thread = self.current
        state = self.states(thread)[-1]
        if state["ending"]:
            self.endings.add(state["ending"])
            self.last = [thread, self.world_reservoir(thread, 8, state)]
            return
        scene = STORIES[thread]["scenes"][state["scene"]]
        self.seen.add(scene["id"])
        if scene["event"]:
            level = events.bucket(self.world_reservoir(thread, scene["day"], state))
            self.versions.setdefault(thread, {})[scene["event"]] = level

    def met(self):
        return {n for sid in self.seen for n in ALL_SCENES[sid]["notes"]}

    def version_count(self):
        return sum(len(v) for v in self.versions.values())

    def facts(self):
        return {
            "days": sum(1 for t in VIEWS if any(ALL_SCENES[s]["day"] >= 2 for s in self.seen if s.startswith(t + "-"))),
            "weeks": sum(1 for t in VIEWS if any(e in self.endings for e in STORIES[t]["endings"])),
            "council": int(any(e in self.endings for e in STORIES["council"]["endings"])),
            "endings": len(self.endings), "compared": len(self.compared), "versions": self.version_count(), "notes": len(self.met()),
            "cards": len(self.cards), "rewinds": self.rewinds, "opinions": sum(1 for n in self.rungs.values() if n >= 3),
        }

    def totals(self):
        done = len(self.seen) + len(self.endings) + self.version_count() + len(self.met())
        whole = len(ALL_SCENES) + len(ALL_ENDINGS) + VERSIONS_TOTAL + len(notebook.ENTRIES)
        return {"scenes": len(self.seen), "scenes_total": len(ALL_SCENES), "endings": len(self.endings), "endings_total": len(ALL_ENDINGS),
                "compared": len(self.compared), "compared_total": len(EVENTS), "notes": len(self.met()), "notes_total": len(notebook.ENTRIES),
                "versions": self.version_count(), "versions_total": VERSIONS_TOTAL, "cards": len(self.cards), "cards_total": len(CARDS),
                "rewinds": self.rewinds, "percent": int(100 * done / whole)}

    def view(self, message="", ok=True):
        return view.build(self, message, ok)

    # ---- moving --------------------------------------------------------------------------------------------------------
    def enter(self, thread):
        self.current = thread
        self._arrive()
        return self.view("%s. %s." % (PEOPLE[thread]["name"], PEOPLE[thread]["role"]))

    def pick(self, index):
        state = self.states(self.current)[-1]
        if state["ending"]:
            return self.view("This week is over. Rewind to try another answer.", ok=False)
        if index not in open_choices(STORIES[self.current], state):
            return self.view("That answer is not open here.", ok=False)
        self._arrive()
        self.paths[self.current].append(index)
        self._arrive()
        after = self.states(self.current)[-1]
        if after["ending"]:
            return self.view("Ending: %s." % STORIES[self.current]["endings"][after["ending"]]["title"])
        return self.view("Answer given. Day %d." % STORIES[self.current]["scenes"][after["scene"]]["day"])

    def rewind(self, to):
        path = self.paths[self.current]
        to = _int(to, 0, len(path) - 1)
        if to is None:
            return self.view("There is nothing to rewind to there.", ok=False)
        del path[to:]
        self.rewinds += 1
        self._arrive()
        return self.view("Rewound. What you have collected stays.")

    def day(self, thread, day):
        if thread not in VIEWS or _int(day, 1, 7) is None:
            return self.view("There is no such day.", ok=False)
        start_of_day = (day - 1) * 2
        self.current = thread
        if start_of_day < len(self.paths[thread]):
            return self.rewind(start_of_day)
        self._arrive()
        if start_of_day > len(self.paths[thread]):
            return self.view("Play forward to reach day %d." % day)
        return self.view("Day %d." % day)

    def compare(self, event_id):
        sides = sum(1 for t in VIEWS if event_id in self.versions.get(t, {}))
        if event_id not in EVENTS or sides < 2:
            return self.view("Play this moment from a second side first.", ok=False)
        self.compared.add(event_id)
        return self.view("Compared: %s." % EVENTS[event_id]["name"])

    def read_card(self, card_id):
        if card_id not in CARDS:
            return self.view("There is no such card.", ok=False)
        self.cards.add(card_id)
        return self.view()

    # ---- hints ---------------------------------------------------------------------------------------------------------
    def _rung_key(self):
        state = self.states(self.current)[-1]
        return self.current + ":end" if state["ending"] else state["scene"]

    def target(self):
        """(thread, ending, route) for the first ending not yet reached, this thread first; None when all are."""
        for thread in [self.current] + [t for t in THREADS if t != self.current]:
            for ending in STORIES[thread]["endings"]:
                if ending not in self.endings:
                    route = route_to(STORIES[thread], ending, self.paths[thread])
                    if route:
                        return thread, ending, route
        return None

    def hint(self):
        key = self._rung_key()
        rung = self.rungs.get(key, 0)
        if rung >= 3:
            return self.view("That is every suggestion there is here.", ok=False)
        self.rungs[key] = rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung + 1])

    def hint_view(self):
        rung = self.rungs.get(self._rung_key(), 0)
        out = {"rung": rung, "nudge": "", "hint": "", "answer": "", "mark": None, "can_take": False}
        if not rung:
            return out
        found = self.target()
        if found is None:
            out["nudge"] = ("Every ending is reached. Try Compare, or open a fact card you have not read." if rung else "")
            return out
        thread, _ending, route = found
        story = STORIES[thread]
        last = walk(story, route[:-1])
        scene = story["scenes"][last["scene"]]
        final = scene["choices"][route[-1]]
        who = "the Council" if thread == "council" else PEOPLE[thread]["short"] + "'s week"
        out["nudge"] = "There is an ending in %s that you have not reached." % who
        if rung >= 2:
            out["hint"] = "It turns on day %d, on the last answer." % scene["day"]
        if rung >= 3:
            out["answer"] = "End %s by choosing: \"%s\"" % (who, final["say"])
            here = thread == self.current and self.paths[thread] == route[:-1]
            if here:
                out["mark"] = route[-1]
            out["can_take"] = not here
        return out

    def take(self):
        if self.rungs.get(self._rung_key(), 0) < 3:
            return self.view("Open the answer first.", ok=False)
        found = self.target()
        if found is None:
            return self.view("There is nowhere left to go.", ok=False)
        thread, _ending, route = found
        self.current = thread
        self.paths[thread] = route[:-1]
        self._arrive()
        self.rungs[self._rung_key()] = 3
        return self.view("Here is the answer's scene. The answers before it are chosen so that it is open.")

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != VIEWS[0]:
            data["current"] = self.current
        paths = {t: list(p) for t, p in self.paths.items() if p}
        if paths:
            data["paths"] = paths
        for key, value in (("seen", self.seen), ("endings", self.endings), ("compared", self.compared), ("cards", self.cards)):
            if value:
                data[key] = sorted(value)
        if self.versions:
            data["versions"] = {t: dict(v) for t, v in self.versions.items()}
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.rewinds:
            data["rewinds"] = self.rewinds
        if self.last:
            data["last"] = list(self.last)
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved answers are answered again, not trusted."""
        data = data if isinstance(data, dict) else {}
        level = self.difficulty
        self.__init__()
        self.difficulty = level

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def names(key, known):
            value = data.get(key)
            return {v for v in value if isinstance(v, str) and v in known} if isinstance(value, (list, tuple)) else set()

        for thread, path in table("paths").items():
            if thread not in THREADS or not isinstance(path, (list, tuple)):
                continue
            state = start(STORIES[thread])
            for index in path[:20]:
                if _int(index, 0, 9) is None or index not in open_choices(STORIES[thread], state):
                    break
                state = choose(STORIES[thread], state, index)
                self.paths[thread].append(index)
        self.seen = names("seen", ALL_SCENES)
        self.endings = names("endings", ALL_ENDINGS)
        self.cards = names("cards", CARDS)
        for thread, rows in table("versions").items():
            if thread not in VIEWS or not isinstance(rows, dict):
                continue
            kept = {e: v for e, v in rows.items() if e in EVENTS and v in ("high", "middle", "low")}
            if kept:
                self.versions[thread] = kept
        self.compared = {e for e in names("compared", EVENTS) if sum(1 for t in VIEWS if e in self.versions.get(t, {})) >= 2}
        keys = set(ALL_SCENES) | {t + ":end" for t in THREADS}
        for key, rung in table("rungs").items():
            if key in keys and _int(rung, 1, 3):
                self.rungs[key] = rung
        self.rewinds = _int(data.get("rewinds"), 0, default=0)
        last = data.get("last")
        if isinstance(last, (list, tuple)) and len(last) == 2 and last[0] in THREADS and _int(last[1], -100, 200) is not None:
            self.last = [last[0], last[1]]
        current = data.get("current")
        if current in THREADS:
            self.current = current


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.difficulty
        g.__init__()
        g.difficulty = level
        return g.view("Starting over.")
    if action == "thread":
        if request.get("id") not in THREADS:
            return g.view("There is no such thread.", ok=False)
        return g.enter(request["id"])
    if action == "pick":
        return g.pick(_int(request.get("i"), default=-1))
    if action == "rewind":
        return g.rewind(request.get("to"))
    if action == "day":
        return g.day(request.get("thread"), request.get("day"))
    if action == "compare":
        return g.compare(str(request.get("event")))
    if action == "card":
        return g.read_card(str(request.get("id")))
    if action == "hint":
        return g.hint()
    if action == "take":
        return g.take()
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


def resume_note():
    """One plain line for the hub's "Pick up where you stopped" strip (read by shared/last-played.js); "" before anything is answered."""
    path = game.paths[game.current]
    if not path:
        return ""
    state = game.states(game.current)[-1]
    who = "The Council" if game.current == "council" else PEOPLE[game.current]["short"] + "'s week"
    if state["ending"]:
        return "%s, finished: %s" % (who, STORIES[game.current]["endings"][state["ending"]]["title"])
    return "%s, day %d" % (who, STORIES[game.current]["scenes"][state["scene"]]["day"])


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "threeSidesRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
