"""Food Bank -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                       the current view
  week {id}                  look at a week of an open season
  step {by}                  the week before or after (-1 or 1), among the open ones
  next                       the next open week not yet covered
  day {day}                  look at a day, 1 (Monday) to 7
  select {family}            pick the household whose box is being packed
  schedule {family, day}     book (or move) that household's delivery or collection
  add {family, item}         put one of a food in the box
  take {family, item}        take one out
  clear {family}             cancel that household's box
  clearfrom {day}            cancel every box on that day or later
  restart                    empty this week (stamps already earned stay)
  undo                       take back the last change in this week
  hint                       open the next step of the suggestion ladder
  use                        put the planned week on the board (after the answer step is open)
  again                      close this week's suggestions
  difficulty {level}         easy | normal | hard (told by the page, never saved; only changes the suggestion ladder)
  reset                      start over (everything)
"""

import json

import achievements
import foods
import hints
import households
import model
import state
import view
import weeks

difficulty = "normal"
UNDO_DEPTH = 80


def _whole(value, low, high):
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None


class Game:
    def __init__(self):
        self.s = state.State()
        self.day = 1
        self.selected = ""
        self.history = {}           # week id -> earlier plans (not saved)
        self._arrive()

    @property
    def week(self):
        return weeks.BY_ID[self.s.current]

    def _arrive(self):
        first = self.week["families"][0]
        self.selected = first["id"]
        self.day = min(first["days"])

    def view(self, message="", ok=True):
        return view.build(self.s, self.day, self.selected, difficulty, message, ok)

    def no(self, message):
        return self.view(message, ok=False)

    # ---- moving ------------------------------------------------------------------------------------------------------
    def open_ids(self):
        done = self.s.done()
        return [i for i in weeks.ORDER if weeks.is_open(weeks.BY_ID[i]["season"], done)]

    def put(self, wid):
        self.s.current = wid
        self._arrive()
        return self.view("%s is on the board." % self.week["name"])

    def go(self, wid):
        if not isinstance(wid, str) or wid not in weeks.BY_ID:
            return self.no("There is no such week.")
        if wid not in self.open_ids():
            number = weeks.BY_ID[wid]["season"]
            return self.no("That season opens when %d weeks of %s are covered." % (weeks.NEED_TO_OPEN, weeks.SEASONS[number - 1]["name"]))
        return self.put(wid)

    def next_open(self):
        ids = self.open_ids()
        at = ids.index(self.s.current) + 1 if self.s.current in ids else 0
        done = self.s.done()
        waiting = [i for i in ids[at:] + ids[:at] if i not in done and i != self.s.current]
        if not waiting:
            return self.no("Every open week is covered. Try for Full weeks and par.")
        return self.put(waiting[0])

    def look(self, day):
        if _whole(day, 1, 7) is None:
            return self.no("There is no such day.")
        self.day = day
        return self.view("Looking at %s." % model.DAYS[day - 1])

    def family(self, hid):
        return model.family_in(self.week, hid if isinstance(hid, str) else self.selected)

    def select(self, hid):
        family = model.family_in(self.week, hid) if isinstance(hid, str) else None
        if not family:
            return self.no("That household is not on this week's list.")
        self.selected = family["id"]
        box = self.s.plan().get(family["id"])
        if box:
            self.day = box["day"]
        elif self.day not in family["days"]:
            self.day = min(family["days"])
        return self.view("Packing for %s." % households.BY_ID[family["id"]]["name"])

    # ---- packing -----------------------------------------------------------------------------------------------------
    def change(self, plan, words, counted=False):
        """Put a changed plan on the board, keep what it proves and say what happened."""
        wid = self.s.current
        before = self.s.plan()
        if plan == before:
            return self.no(words)
        history = self.history.setdefault(wid, [])
        history.append(state.copy_plan(before))
        del history[:-UNDO_DEPTH]
        if counted:
            self.s.tally = min(state.MAX_TALLY, self.s.tally + 1)
        self.s.put(plan)
        return self.view(self._after(wid, words))

    def _after(self, wid, words):
        opened = [n for n in range(len(weeks.SEASONS)) if weeks.is_open(n, self.s.done())]
        stamp, met = self.s.record(wid)
        out = [words]
        if stamp:
            out.append("Stamp earned: %s!" % model.STAMP_NAMES[stamp])
        if met:
            out.append("New in your Neighbours Book: %s." % ", ".join(next(p["name"] for p in households.PEOPLE if p["id"] == i) for i in met))
        for n in range(len(weeks.SEASONS)):
            if n not in opened and weeks.is_open(n, self.s.done()):
                out.append("%s is now open." % weeks.SEASONS[n]["name"])
        return " ".join(out)

    def _free_day(self, family, plan):
        """The day to book a new box on: the day being looked at if it works, else the first that does."""
        for day in [self.day] + sorted(family["days"]):
            if day in family["days"] and (family["days"][day] != "van" or model.van_load(self.week, plan)[day - 1] < self.week["van"]):
                return day
        return 0

    def schedule(self, hid, day):
        family = self.family(hid)
        if not family:
            return self.no("That household is not on this week's list.")
        name = households.BY_ID[family["id"]]["name"]
        if _whole(day, 1, 7) is None or day not in family["days"]:
            return self.no("%s cannot be reached that day." % name)
        plan = state.copy_plan(self.s.plan())
        box = plan.get(family["id"])
        if box and box["day"] == day:
            return self.no("That is already the day.")
        plan[family["id"]] = {"day": day, "items": box["items"] if box else []}
        why = model.problem(self.week, plan)
        if why:
            return self.no(why)
        self.selected = family["id"]
        self.day = day
        way = "The van goes to" if family["days"][day] == "van" else "Collection booked for"
        return self.change(plan, "%s %s on %s." % (way, name, model.DAYS[day - 1]), counted=True)

    def add(self, hid, item):
        family = self.family(hid)
        if not family:
            return self.no("That household is not on this week's list.")
        if not isinstance(item, str) or item not in foods.BY_ID:
            return self.no("There is no such food.")
        house = households.BY_ID[family["id"]]
        food = foods.BY_ID[item]
        why = foods.blocked(house, food)
        if why:
            if foods.is_diet_block(house, food):
                self.s.tried.add(self.s.current)
            self.selected = family["id"]
            return self.no(why + " It stays on the shelf.")
        plan = state.copy_plan(self.s.plan())
        box = plan.get(family["id"])
        if box is None:
            day = self._free_day(family, plan)
            if not day:
                return self.no("The van is full on every day %s can be reached. Move another box first." % house["name"])
            box = plan[family["id"]] = {"day": day, "items": []}
        if len(box["items"]) >= model.BOX_LIMIT:
            return self.no("The box is full: it holds %d things." % model.BOX_LIMIT)
        box["items"].append(item)
        why = model.problem(self.week, plan)
        if why:
            return self.no("%s %s would not fit the plan." % (why, food["name"]))
        lot = model.allocate(self.week, plan)["boxes"][family["id"]][-1][1]
        self.selected = family["id"]
        self.day = box["day"]
        source = "from the donation shelf" if lot is not None else "bought for $%d" % food["price"]
        words = "%s in the box, %s." % (food["name"], source)
        if model.status(family, box) == model.MET and model.status(family, {"items": box["items"][:-1]}) < model.MET:
            words += " %s: every need is met." % house["name"]
        return self.change(plan, words, counted=True)

    def take(self, hid, item):
        family = self.family(hid)
        plan = state.copy_plan(self.s.plan())
        box = plan.get(family["id"]) if family else None
        if not box or item not in box["items"]:
            return self.no("That is not in the box.")
        box["items"].remove(item)
        return self.fitted(plan, "%s back on the shelf." % foods.BY_ID[item]["name"])

    def clear(self, hid):
        family = self.family(hid)
        plan = state.copy_plan(self.s.plan())
        if not family or family["id"] not in plan:
            return self.no("There is no box to cancel.")
        del plan[family["id"]]
        return self.fitted(plan, "%s: box cancelled." % households.BY_ID[family["id"]]["name"])

    def fitted(self, plan, words):
        """Removing something can never make the plan cost more, but it is checked all the same."""
        why = model.problem(self.week, plan)
        if why:
            return self.no(why)
        return self.change(plan, words)

    def clear_from(self, day):
        if _whole(day, 1, 7) is None:
            return self.no("There is no such day.")
        plan = {h: b for h, b in state.copy_plan(self.s.plan()).items() if b["day"] < day}
        if plan == self.s.plan():
            return self.no("Nothing is booked from %s on." % model.DAYS[day - 1])
        return self.fitted(plan, "Cleared every box from %s on." % model.DAYS[day - 1])

    def undo(self):
        history = self.history.get(self.s.current)
        if not history:
            return self.no("There is nothing to undo in this week.")
        self.s.put(history.pop())
        return self.view(self._after(self.s.current, "Undone."))

    def restart(self):
        wid = self.s.current
        if self.s.plan():
            self.history.setdefault(wid, []).append(state.copy_plan(self.s.plan()))
        self.s.drafts.pop(wid, None)
        self.s.rungs.pop(wid, None)
        self.s.tried.discard(wid)
        self._arrive()
        return self.view("The week is empty again. Stamps you earned stay.")

    # ---- suggestions -------------------------------------------------------------------------------------------------
    def hint(self):
        top = hints.TOP_RUNG[difficulty]
        rung = min(self.s.rungs.get(self.s.current, 0), top)
        if rung >= top:
            return self.no("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else
                           "That is every suggestion there is for this week.")
        rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
        self.s.rungs[self.s.current] = rung
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung])

    def use(self):
        if min(self.s.rungs.get(self.s.current, 0), hints.TOP_RUNG[difficulty]) < 3:
            return self.no("Open the answer first.")
        return self.change(state.copy_plan(self.week["plan"]), "The planned week is on the board.", counted=True)


game = Game()


def set_difficulty(level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return game.no("That is not a difficulty.")
    difficulty = level
    return game.view("")


def _dispatch(g, action, request):
    get = request.get
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "week":
        return g.go(get("id"))
    if action == "step":
        by = get("by")
        if by not in (-1, 1) or isinstance(by, bool):
            return g.no("There is no such week.")
        ids = g.open_ids()
        at = ids.index(g.s.current) if g.s.current in ids else 0
        return g.put(ids[(at + by) % len(ids)])
    if action == "next":
        return g.next_open()
    if action == "day":
        return g.look(get("day"))
    if action == "select":
        return g.select(get("family"))
    if action == "schedule":
        return g.schedule(get("family"), get("day"))
    if action == "add":
        return g.add(get("family"), get("item"))
    if action == "take":
        return g.take(get("family"), get("item"))
    if action == "clear":
        return g.clear(get("family"))
    if action == "clearfrom":
        return g.clear_from(get("day"))
    if action == "undo":
        return g.undo()
    if action == "restart":
        return g.restart()
    if action == "hint":
        return g.hint()
    if action == "use":
        return g.use()
    if action == "again":
        g.s.rungs.pop(g.s.current, None)
        return g.view("Suggestions are closed.")
    if action == "difficulty":
        return set_difficulty(get("level"))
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
    earned = achievements.earned(achievements.facts(game.s))
    if earned:
        data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
    if data:
        data["schema"] = state.SCHEMA
    return data


def load_state(data):
    game.__init__()
    game.s.load(data)
    game._arrive()
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "foodBankRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
