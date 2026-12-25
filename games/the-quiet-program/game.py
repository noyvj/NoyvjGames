"""The Quiet Program -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view, built by view.py):
  open                      the current view
  evening {id}              sit down to an Evening (all are open)
  step {by}                 the Evening before or after (-1 or 1)
  next                      the next Evening not yet kept
  say {token}               add one advice line to this beat (the tokens are listed in plan.py)
  unsay {index}             take one of this beat's lines back
  send                      Wick carries out the beat (an empty beat lets it pass)
  back                      take the last beat back (or clear the lines not yet sent)
  restore                   put the Evening back to its start
  check                     can everything still be delivered from here? (free)
  hint                      open the next rung of this Evening's suggestion (nudge, hint, answer); free
  route                     send the whole suggested plan (after the answer rung is open)
  hour {n}                  a Quiet Hour has been heard
  ending {id}               choose (and see) one of the three endings, once the last Evening is delivered
  difficulty {level}        easy, normal or hard: how much help is shown, and the bar for a short-way mark; never the rules
  reset                     start over (everything)
"""

import json

import achievements
import evenings
import fragments
import plan
import solver
import story
import view as views

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
SLACK = {"easy": 2, "normal": 0, "hard": 0}       # lines over the fewest that still earn a short-way mark
RANK = {"quiet": 1, "mostly": 2, "delivered": 3}
MAX_NUMBER = 10 ** 9

_EVENINGS, _ROUTES = {}, {}


def evening_of(eid):
    if eid not in _EVENINGS:
        _EVENINGS[eid] = plan.Evening(evenings.BY_ID[eid])
    return _EVENINGS[eid]


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _sent_something(beats):
    return any(t[0] in (plan.SEND, plan.COPY) for lines in beats for t in lines)


class Game:
    def __init__(self):
        self.current = evenings.ORDER[0]
        self.plans = {}                  # evening id -> {"b": beats sent so far, "p": lines waiting to be sent}
        self.won = {}                    # evening id -> the best finished plan (it proves the grade)
        self.short = set()               # evening ids delivered in (nearly, on Easy) the fewest lines
        self.rungs = {}                  # evening id -> suggestion rungs open
        self.hours = set()
        self.endings = set()
        self.remembered = False
        self.tally = {"beats": 0, "backs": 0, "restores": 0}
        self.difficulty = "normal"       # the page tells the engine; never saved

    # ---- the Evening ---------------------------------------------------------------------------------------------------
    @property
    def evening(self):
        return evening_of(self.current)

    def beats(self):
        return self.plans.get(self.current, {}).get("b", [])

    def pending(self):
        return self.plans.get(self.current, {}).get("p", [])

    def state(self):
        return plan.replay(self.evening, self.beats())

    def route_from(self, state):
        """The suggested beats from here (None if nothing delivers everything), remembered."""
        key = (self.current, state)
        if key not in _ROUTES:
            if len(_ROUTES) > 500:
                _ROUTES.clear()
            _ROUTES[key] = solver.solve(self.evening, state)
        return _ROUTES[key]

    def grade_of(self, eid):
        if eid not in self.won:
            return ""
        ev = evening_of(eid)
        return plan.grade(ev, plan.replay(ev, self.won[eid]))

    def delivered(self):
        return {i for i in self.won if self.grade_of(i) == "delivered"}

    def lit(self):
        return {evenings.BY_ID[i]["at"] for i in self.delivered()}

    def fragments(self):
        return fragments.earned(self.delivered(), evenings.ORDER, self.hours, len(self.lit()))

    def facts(self):
        return achievements.facts(set(self.won), self.delivered(), self.fragments(), self.short, self.remembered, self.hours, self.endings,
                                  evenings.ORDER)

    def view(self, message="", ok=True):
        return views.build(self, message, ok)

    def enter(self, eid):
        self.current = eid
        return self.view("%s. Beat %d of %d." % (evenings.BY_ID[eid]["name"], min(self.state()[2], self.evening.beats), self.evening.beats))

    # ---- advice --------------------------------------------------------------------------------------------------------
    def say(self, token):
        lines = self.pending()
        why = plan.refusal(self.evening, self.state(), lines, token) if isinstance(token, str) else "Wick does not know that line."
        if why:
            return self.view(why, ok=False)
        self.plans.setdefault(self.current, {"b": [], "p": []})["p"].append(token)
        return self.view("Added: %s." % views.hints.line_words(token, 2))

    def unsay(self, index):
        lines = self.pending()
        if _int(index, 0, len(lines) - 1) is None:
            return self.view("There is no such line.", ok=False)
        gone = lines.pop(index)
        # a line that leaned on the removed one (a second send of a copy) is dropped too
        kept = []
        for token in lines:
            if not plan.refusal(self.evening, self.state(), kept, token):
                kept.append(token)
        self.plans[self.current]["p"] = kept
        self._tidy()
        return self.view("Taken back: %s." % views.hints.line_words(gone, 2))

    def _tidy(self):
        entry = self.plans.get(self.current)
        if entry and not entry["b"] and not entry["p"]:
            del self.plans[self.current]

    def _commit(self, lines):
        """Wick carries out one beat. Returns the sentence that says what happened."""
        ev = self.evening
        _state, events = plan.play(ev, self.state(), lines)
        entry = self.plans.setdefault(self.current, {"b": [], "p": []})
        entry["b"].append(list(lines))
        entry["p"] = []
        self.tally["beats"] += 1
        words = " ".join(views.event_words(e) for e in events) or "A quiet beat."
        if plan.finished(ev, self.state()):
            words += " " + self._record()
        return words

    def send(self):
        if plan.finished(self.evening, self.state()):
            return self.view("The Evening is over. Restore it to play it again.", ok=False)
        return self.view(self._commit(self.pending()))

    def _record(self):
        """Keep what a finished Evening earns."""
        ev, beats = self.evening, [list(b) for b in self.beats()]
        if not _sent_something(beats):
            return "The Evening ends with nothing sent. Restore it whenever you like."
        grade = plan.grade(ev, self.state())
        used = plan.lines_in(beats)
        had = self.grade_of(ev.id)
        before = len(self.fragments())
        if not had or RANK[grade] > RANK[had] or (grade == had and used < plan.lines_in(self.won[ev.id])):
            self.won[ev.id] = beats
        if grade != "delivered":
            return "The Evening is kept: %s." % ("mostly delivered" if grade == "mostly" else "a quiet one")
        out = "Everything is delivered."
        if used <= ev.data["par"] + SLACK[self.difficulty] and ev.id not in self.short:
            self.short.add(ev.id)
            out += " Short-way mark earned."
        if "forgets" in ev.faults and any(plan.REMEMBER in lines for lines in beats):
            self.remembered = True
        if len(self.fragments()) > before:
            out += " A memory fragment is kept."
        return out

    def back(self):
        entry = self.plans.get(self.current)
        if not entry:
            return self.view("This Evening is at its start already.", ok=False)
        if entry["p"]:
            entry["p"] = []
            self._tidy()
            return self.view("The lines you had not sent are cleared.")
        entry["b"].pop()
        self._tidy()
        self.tally["backs"] += 1
        return self.view("One beat back.")

    def restore(self):
        if self.current not in self.plans:
            return self.view("This Evening is at its start already.", ok=False)
        del self.plans[self.current]
        self.tally["restores"] += 1
        return self.view("The Evening is as you found it.")

    def check(self):
        state = self.state()
        if plan.grade(self.evening, state) == "delivered":
            return self.view("Everything is delivered already.")
        route = None if plan.finished(self.evening, state) else self.route_from(state)
        if route is None:
            return self.view("No. From here not everything can arrive. Step back or Restore; nothing is lost.")
        if self.difficulty == "hard":
            return self.view("Yes, everything can still be delivered.")
        return self.view("Yes. From here it takes %d advice lines at the fewest." % plan.lines_in(route))

    def hint(self):
        if plan.finished(self.evening, self.state()):
            return self.view("The Evening is over, so there is nothing to suggest.", ok=False)
        rung = self.rungs.get(self.current, 0)
        if rung >= 3:
            return self.view("That is every suggestion there is for this Evening.", ok=False)
        self.rungs[self.current] = rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung + 1])

    def route(self):
        if self.rungs.get(self.current, 0) < 3:
            return self.view("Open the answer first.", ok=False)
        state = self.state()
        route = None if plan.finished(self.evening, state) else self.route_from(state)
        if not route:
            return self.view("There is no plan from here. Step back or Restore.", ok=False)
        if self.pending():
            self.plans[self.current]["p"] = []
        message = ""
        for lines in route:
            message = self._commit(lines)
        return self.view(message)

    def hour(self, n):
        if _int(n, 1, len(story.QUIET_HOURS)) is None:
            return self.view("There is no such Quiet Hour.", ok=False)
        fresh = n not in self.hours
        self.hours.add(n)
        return self.view("A memory fragment is kept." if fresh else "")

    def ending(self, key):
        if key not in story.ENDING_IDS:
            return self.view("There is no such ending.", ok=False)
        if self.grade_of(evenings.LAST) != "delivered":
            return self.view("The endings open once the last Evening is delivered.", ok=False)
        self.endings.add(key)
        return self.view("")

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != evenings.ORDER[0]:
            data["current"] = self.current
        if self.plans:
            data["plans"] = {k: {"b": [list(b) for b in v["b"]], "p": list(v["p"])} for k, v in self.plans.items()}
        if self.won:
            data["won"] = {k: [list(b) for b in v] for k, v in self.won.items()}
        if self.short:
            data["short"] = sorted(self.short)
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.hours:
            data["hours"] = sorted(self.hours)
        if self.endings:
            data["endings"] = sorted(self.endings)
        if self.remembered:
            data["remembered"] = True
        if any(self.tally.values()):
            data["tally"] = dict(self.tally)
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved plans are played again, not trusted."""
        data = data if isinstance(data, dict) else {}
        level = self.difficulty
        self.__init__()
        self.difficulty = level

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def listed(key):
            value = data.get(key)
            return value if isinstance(value, list) else []

        def beats_of(eid, beats):
            if eid not in evenings.BY_ID or not isinstance(beats, list) or len(beats) > evening_of(eid).beats:
                return None
            state = plan.replay(evening_of(eid), beats)
            return None if state is None else ([list(b) for b in beats], state)

        for eid, beats in table("won").items():
            read = beats_of(eid, beats)
            if read and _sent_something(read[0]) and plan.finished(evening_of(eid), read[1]):
                self.won[eid] = read[0]
        for eid, entry in table("plans").items():
            if not isinstance(entry, dict):
                continue
            read = beats_of(eid, entry.get("b", []))
            if not read:
                continue
            said = []
            for token in entry.get("p", []) if isinstance(entry.get("p"), list) else []:
                if isinstance(token, str) and not plan.refusal(evening_of(eid), read[1], said, token):
                    said.append(token)
            if read[0] or said:
                self.plans[eid] = {"b": read[0], "p": said}
        delivered = self.delivered()
        for eid in listed("short"):
            if isinstance(eid, str) and eid in delivered and plan.lines_in(self.won[eid]) <= evenings.BY_ID[eid]["par"] + SLACK["easy"]:
                self.short.add(eid)
        for eid, n in table("rungs").items():
            if eid in evenings.BY_ID and _int(n, 1, 3):
                self.rungs[eid] = n
        self.hours = {n for n in listed("hours") if _int(n, 1, len(story.QUIET_HOURS))}
        if evenings.LAST in delivered:
            self.endings = {e for e in listed("endings") if isinstance(e, str) and e in story.ENDING_IDS}
        self.remembered = data.get("remembered") is True and any("forgets" in evenings.BY_ID[i].get("faults", ()) for i in delivered)
        for key in self.tally:
            self.tally[key] = _int(table("tally").get(key), 0, default=0)
        current = data.get("current")
        if isinstance(current, str) and current in evenings.BY_ID:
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
    if action == "evening":
        eid = request.get("id")
        if not isinstance(eid, str) or eid not in evenings.BY_ID:
            return g.view("There is no such Evening.", ok=False)
        return g.enter(eid)
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        if not by:
            return g.view("There is no such Evening.", ok=False)
        return g.enter(evenings.ORDER[(evenings.ORDER.index(g.current) + by) % evenings.TOTAL])
    if action == "next":
        at = evenings.ORDER.index(g.current) + 1
        waiting = [i for i in evenings.ORDER[at:] + evenings.ORDER[:at] if i not in g.won]
        if not waiting:
            return g.view("Every Evening is kept. The net is quiet and lit.", ok=False)
        return g.enter(waiting[0])
    if action == "say":
        return g.say(request.get("token"))
    if action == "unsay":
        return g.unsay(_int(request.get("index"), default=-1))
    if action in ("send", "back", "restore", "check", "hint", "route"):
        return getattr(g, action)()
    if action == "hour":
        return g.hour(_int(request.get("n"), default=0))
    if action == "ending":
        return g.ending(request.get("id"))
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
    """One plain line for the hub's "Pick up where you stopped" strip (read by shared/last-played.js)."""
    if not game.plans and not game.won:
        return ""
    return "%s; %d of %d Evenings kept" % (evenings.BY_ID[game.current]["name"], len(game.won), evenings.TOTAL)


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "quietProgramRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
