"""Water Works -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                       the current view
  valley {id}                look at a valley of an open chapter
  step {by}                  the valley before or after (-1 or 1), among the open ones
  next                       the next open valley not yet settled
  buy {item}                 buy a channel or a part (a new channel starts at up to 50 percent)
  remove {item}              take it out again, with its money back
  dial {channel, value|by}   set a bought channel's share, in steps of 10
  undo                       take back the last change on this map
  restart                    empty this map (stamps already earned stay)
  year {year}                look at the "normal" or the "dry" year
  hint                       open the next step of the suggestion ladder
  use                        carry out the whole answer (after the answer step is open)
  again                      close this valley's suggestions
  difficulty {level}         easy | normal | hard (told by the page, never saved; only changes the suggestion ladder)
  reset                      start over (everything)
"""

import json

import achievements
import hints
import model
import state
import valleys
import view

difficulty = "normal"
UNDO_DEPTH = 60


class Game:
    def __init__(self):
        self.s = state.State()
        self.year = "normal"
        self.history = {}           # valley id -> earlier plans (not saved)

    @property
    def valley(self):
        return valleys.BY_ID[self.s.current]

    def view(self, message="", ok=True):
        return view.build(self.s, self.year, difficulty, message, ok)

    # ---- moving ------------------------------------------------------------------------------------------------------
    def open_ids(self):
        done = self.s.done()
        return [i for i in valleys.ORDER if valleys.is_open(valleys.BY_ID[i]["chapter"], done)]

    def put(self, vid):
        self.s.current = vid
        self.year = "normal"
        return self.view("%s is on the table." % self.valley["name"])

    def go(self, vid):
        if not isinstance(vid, str) or vid not in valleys.BY_ID:
            return self.view("There is no such valley.", ok=False)
        if vid not in self.open_ids():
            number = valleys.BY_ID[vid]["chapter"]
            return self.view("That chapter opens when %d valleys of %s are settled." % (
                valleys.NEED_TO_OPEN, valleys.CHAPTERS[number - 1]["name"]), ok=False)
        return self.put(vid)

    def next_open(self):
        ids = self.open_ids()
        at = ids.index(self.s.current) + 1 if self.s.current in ids else 0
        done = self.s.done()
        waiting = [i for i in ids[at:] + ids[:at] if i not in done and i != self.s.current]
        if not waiting:
            return self.view("Every open valley is settled. Try for Common ground and Fair share.", ok=False)
        return self.put(waiting[0])

    # ---- building ----------------------------------------------------------------------------------------------------
    def change(self, plan, words, counted=True):
        """Put a changed plan on the map, keep what it proves and say what happened."""
        vid = self.s.current
        before = self.s.plan()
        if plan == before:
            return self.view(words, ok=False)
        history = self.history.setdefault(vid, [])
        history.append(state.copy_plan(before))
        del history[:-UNDO_DEPTH]
        if counted:
            self.s.tally = min(state.MAX_TALLY, self.s.tally + 1)
        self.s.put(plan)
        return self.view(self._after(vid, words))

    def _after(self, vid, words):
        opened = [c for c in range(len(valleys.CHAPTERS)) if valleys.is_open(c, self.s.done())]
        stamp, met = self.s.record(vid)
        out = [words]
        if stamp:
            out.append("Stamp earned: %s!" % model.STAMP_NAMES[stamp])
        if met:
            name, does, _voice = state.person_of(self.valley)
            out.append("You met %s, who %s." % (name, does))
        for c in range(len(valleys.CHAPTERS)):
            if c not in opened and valleys.is_open(c, self.s.done()):
                out.append("%s is now open." % valleys.CHAPTERS[c]["name"])
        return " ".join(out)

    def buy(self, item):
        plan = state.copy_plan(self.s.plan())
        table = model.costs(self.valley)
        if not isinstance(item, str) or item not in table:
            return self.view("There is nothing like that to buy here.", ok=False)
        if item in plan["buy"]:
            return self.view("That is already bought.", ok=False)
        total = model.cost(self.valley, plan["buy"]) + table[item]
        if total > model.limit(self.valley["budget"]):
            return self.view("The clerk will not lend that much. Remove something first.", ok=False)
        plan["buy"].append(item)
        channel = next((c for c in self.valley["channels"] if c[0] == item), None)
        if channel:
            free = 100 - sum(plan["dials"].get(c[0], 0) for c in self.valley["channels"] if c[1] == channel[1])
            plan["dials"][item] = max(0, min(50, free))
        words = "Bought %s." % hints.item_name(self.valley, item)
        if total > self.valley["budget"]:
            words += " That is over the budget, and the clerk minds."
        return self.change(plan, words)

    def remove(self, item):
        plan = state.copy_plan(self.s.plan())
        if not isinstance(item, str) or item not in plan["buy"]:
            return self.view("That is not on the map.", ok=False)
        plan["buy"].remove(item)
        plan["dials"].pop(item, None)
        return self.change(plan, "Removed %s. Its money is back." % hints.item_name(self.valley, item))

    def dial(self, channel, value=None, by=None):
        plan = state.copy_plan(self.s.plan())
        row = next((c for c in self.valley["channels"] if c[0] == channel), None)
        if not row or channel not in plan["buy"]:
            return self.view("Buy the channel before setting its share.", ok=False)
        now = plan["dials"].get(channel, 0)
        if value is None and isinstance(by, int) and not isinstance(by, bool):
            value = now + max(-100, min(100, by))
        if isinstance(value, bool) or not isinstance(value, int):
            return self.view("A share is a number from 0 to 100.", ok=False)
        others = sum(plan["dials"].get(c[0], 0) for c in self.valley["channels"] if c[1] == row[1] and c[0] != channel)
        value = max(0, min(100 - others, value - value % model.STEP))
        if value == now:
            return self.view("The channels at that fork already take all they can." if value else "The share is already 0.", ok=False)
        plan["dials"][channel] = value
        return self.change(plan, "%s now takes %d%%." % (hints.item_name(self.valley, channel).replace("the ", "The ", 1), value))

    def undo(self):
        history = self.history.get(self.s.current)
        if not history:
            return self.view("There is nothing to undo on this map.", ok=False)
        self.s.put(history.pop())
        return self.view(self._after(self.s.current, "Undone."))

    def restart(self):
        self.history.pop(self.s.current, None)
        self.s.drafts.pop(self.s.current, None)
        self.s.rungs.pop(self.s.current, None)
        return self.view("The map is empty again. Stamps you earned stay.")

    # ---- suggestions -------------------------------------------------------------------------------------------------
    def hint(self):
        top = hints.TOP_RUNG[difficulty]
        rung = min(self.s.rungs.get(self.s.current, 0), top)
        if rung >= top:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else
                             "That is every suggestion there is for this valley.", ok=False)
        rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
        self.s.rungs[self.s.current] = rung
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung])

    def use(self):
        if min(self.s.rungs.get(self.s.current, 0), hints.TOP_RUNG[difficulty]) < 3:
            return self.view("Open the answer first.", ok=False)
        goal, reaches = hints.target(self.valley, self.s.stamps.get(self.s.current, 0))
        return self.change(state.copy_plan(goal), "The %s plan is on the map." % reaches)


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
    if action == "valley":
        return g.go(request.get("id"))
    if action == "step":
        by = request.get("by")
        if by not in (-1, 1) or isinstance(by, bool):
            return g.view("There is no such valley.", ok=False)
        ids = g.open_ids()
        at = ids.index(g.s.current) if g.s.current in ids else 0
        return g.put(ids[(at + by) % len(ids)])
    if action == "next":
        return g.next_open()
    if action == "buy":
        return g.buy(request.get("item"))
    if action == "remove":
        return g.remove(request.get("item"))
    if action == "dial":
        return g.dial(request.get("channel"), request.get("value"), request.get("by"))
    if action == "undo":
        return g.undo()
    if action == "restart":
        return g.restart()
    if action == "year":
        if request.get("year") not in model.YEARS:
            return g.view("A year is normal or dry.", ok=False)
        g.year = request["year"]
        return g.view("Showing a %s year." % g.year)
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
        refresh = getattr(js.window, "waterWorksRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
