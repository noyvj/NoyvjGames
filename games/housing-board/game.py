"""Housing Board -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                       the current view
  round {id}                 look at a round of an open chapter
  step {by}                  the round before or after (-1 or 1), among the open ones
  next                       the next open round not yet settled
  place {household, home}    put a household in a home (they leave any other home; whoever was there goes back to the list)
  remove {home}              take whoever is in that home out again
  undo                       take back the last change to this round
  restart                    empty this round (stamps and notes already earned stay)
  hear {voice}               a board member's rule was read (counts for Fair Hearing while nobody is placed)
  hint                       open the next step of the suggestion ladder
  use                        carry out the whole answer (after the answer step is open)
  again                      close this round's suggestions
  difficulty {level}         easy | normal | hard (told by the page, never saved; only changes the suggestion ladder)
  reset                      start over (everything)
"""

import json

import achievements
import hints
import people
import rounds
import rules
import state
import view
from voices import NAMES, VOICE_IDS

difficulty = "normal"
UNDO_DEPTH = 60


class Game:
    def __init__(self):
        self.s = state.State()
        self.history = {}           # round id -> earlier plans (not saved)

    @property
    def round(self):
        return rounds.BY_ID[self.s.current]

    def view(self, message="", ok=True):
        return view.build(self.s, difficulty, message, ok)

    # ---- moving ------------------------------------------------------------------------------------------------------
    def open_ids(self):
        done = self.s.done()
        return [i for i in rounds.ORDER if rounds.is_open(rounds.BY_ID[i]["chapter"], done)]

    def put(self, rid):
        self.s.current = rid
        return self.view("%s is on the table." % self.round["name"])

    def go(self, rid):
        if not isinstance(rid, str) or rid not in rounds.BY_ID:
            return self.view("There is no such round.", ok=False)
        if rid not in self.open_ids():
            number = rounds.BY_ID[rid]["chapter"]
            return self.view("That chapter opens when %d rounds of %s are settled." % (
                rounds.NEED_TO_OPEN, rounds.CHAPTERS[number - 1]["name"]), ok=False)
        return self.put(rid)

    def next_open(self):
        ids = self.open_ids()
        at = ids.index(self.s.current) + 1 if self.s.current in ids else 0
        done = self.s.done()
        waiting = [i for i in ids[at:] + ids[:at] if i not in done and i != self.s.current]
        if not waiting:
            return self.view("Every open round is settled. Try for Good Fit and Common Ground.", ok=False)
        return self.put(waiting[0])

    # ---- placing -----------------------------------------------------------------------------------------------------
    def change(self, plan, words, counted=False):
        """Put a changed plan on the table, keep what it proves and say what happened."""
        rid = self.s.current
        before = self.s.plan()
        if plan == before:
            return self.view("Nothing changed.", ok=False)
        history = self.history.setdefault(rid, [])
        history.append(before)
        del history[:-UNDO_DEPTH]
        if counted:
            self.s.tally = min(state.MAX_COUNT, self.s.tally + 1)
        self.s.put(plan)
        return self.view(self._after(rid, words))

    def _after(self, rid, words):
        opened = [c for c in range(len(rounds.CHAPTERS)) if rounds.is_open(c, self.s.done())]
        stamp, newly = self.s.record(rid)
        out = [words]
        if stamp:
            out.append("Stamp earned: %s!" % rules.STAMP_NAMES[stamp])
        if newly:
            names = [people.PEOPLE[h]["name"] for h in newly]
            out.append("New in the Case Book: %s." % ", ".join(names))
        for c in range(len(rounds.CHAPTERS)):
            if c not in opened and rounds.is_open(c, self.s.done()):
                out.append("%s is now open." % rounds.CHAPTERS[c]["name"])
        return " ".join(out)

    def place(self, household, home):
        person = next((h for h in self.round["households"] if h["id"] == household), None)
        where = next((h for h in self.round["homes"] if h["id"] == home), None)
        if not person or not where:
            return self.view("Choose a household and a home from this round.", ok=False)
        plan = self.s.plan()
        if plan.get(home) == household:
            return self.view("%s is already there." % person["name"], ok=False)
        plan = {k: v for k, v in plan.items() if v != household}
        plan[home] = household
        return self.change(plan, "%s: %s." % (where["name"], person["name"]), counted=True)

    def remove(self, home):
        plan = self.s.plan()
        if not isinstance(home, str) or home not in plan:
            return self.view("Nobody is in that home.", ok=False)
        who = people.PEOPLE[plan.pop(home)]["name"]
        return self.change(plan, "%s: back on the list." % who)

    def undo(self):
        history = self.history.get(self.s.current)
        if not history:
            return self.view("There is nothing to undo in this round.", ok=False)
        self.s.put(history.pop())
        return self.view(self._after(self.s.current, "Undone."))

    def restart(self):
        if not self.s.plan() and self.s.current not in self.s.rungs:
            return self.view("This round is already empty.", ok=False)
        if self.s.plan():
            self.s.resets = min(state.MAX_COUNT, self.s.resets + 1)
        self.history.pop(self.s.current, None)
        self.s.drafts.pop(self.s.current, None)
        self.s.rungs.pop(self.s.current, None)
        return self.view("The homes are empty again. Stamps and notes you earned stay.")

    def hear(self, voice):
        if voice not in VOICE_IDS:
            return self.view("There is no such voice.", ok=False)
        before = self.s.fair
        counted = self.s.hear(voice)
        words = "You heard the %s." % NAMES[voice]
        if counted and self.s.fair and not before:
            words += " A fair hearing: all five before anyone was placed."
        return self.view(words)

    # ---- suggestions -------------------------------------------------------------------------------------------------
    def hint(self):
        top = hints.TOP_RUNG[difficulty]
        rung = min(self.s.rungs.get(self.s.current, 0), top)
        if rung >= top:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else
                             "That is every suggestion there is for this round.", ok=False)
        rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
        self.s.rungs[self.s.current] = rung
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung])

    def use(self):
        if min(self.s.rungs.get(self.s.current, 0), hints.TOP_RUNG[difficulty]) < 3:
            return self.view("Open the answer first.", ok=False)
        return self.change(dict(self.round["best"]), "The suggested plan is on the table.", counted=True)


game = Game()


def set_difficulty(level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return game.view("That is not a difficulty.", ok=False)
    difficulty = level
    return game.view("")


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "round":
        return g.go(request.get("id"))
    if action == "step":
        by = request.get("by")
        if by not in (-1, 1) or isinstance(by, bool):
            return g.view("There is no such round.", ok=False)
        ids = g.open_ids()
        at = ids.index(g.s.current) if g.s.current in ids else 0
        return g.put(ids[(at + by) % len(ids)])
    if action == "next":
        return g.next_open()
    if action == "place":
        return g.place(request.get("household"), request.get("home"))
    if action == "remove":
        return g.remove(request.get("home"))
    if action == "undo":
        return g.undo()
    if action == "restart":
        return g.restart()
    if action == "hear":
        return g.hear(request.get("voice"))
    if action == "hint":
        return g.hint()
    if action == "use":
        return g.use()
    if action == "again":
        g.s.rungs.pop(g.s.current, None)
        return g.view("Suggestions are closed.")
    if action == "difficulty":
        return set_difficulty(request.get("level"))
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
    earned = achievements.earned(view.facts(game.s))
    if earned:
        data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
    if data:
        data["schema"] = state.SCHEMA
    return data


def load_state(data):
    game.__init__()
    game.s.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "housingBoardRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
