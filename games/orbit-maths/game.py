"""Orbit Maths -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                 the current view
  sheet {id}           open a sheet (every stage and sheet is open from the start)
  next                 the next sheet not yet ticked
  answer {text}        check a number answer; answer {option} checks a pick (option is its number, 0 up)
  peek                 show the first line of the method (offered after a wrong answer)
  hint                 open the next rung of this sheet's hint ladder (nudge, hint, answer); free
  difficulty {level}   easy | normal | hard, told to the engine by the page (a per-browser choice, never saved)
  calc {text}          the calculator panel: exact arithmetic
  reset                start over (everything)
"""

import json

import calc
import catalog
import check
import goals
import hints
import notebook
import rocket
import sheet_view
import units

SCHEMA = 1
MAX_COUNT = 10 ** 9
# easy | normal | hard, told to the engine by the page and never saved. Normal is the game as designed; the level only changes the hint ladder.
difficulty = "normal"
DIFFICULTIES = ("easy", "normal", "hard")


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _ids(value, known):
    """A saved list of ids: known ones only, once each, in order."""
    out = []
    for item in value if isinstance(value, list) else []:
        if isinstance(item, str) and item in known and item not in out:
            out.append(item)
    return out


class Game:
    def __init__(self):
        self.current = catalog.ALL[0]["id"]
        self.ticked = []          # sheet ids, in the order they were ticked
        self.first = []           # ids answered right with the very first answer
        self.tries = {}           # id -> wrong answers so far (never a penalty)
        self.peeked = []          # ids whose first method line was asked for
        self.rungs = {}           # id -> hint rungs opened (1 to 3)
        self.hints_used = 0       # presses of the hint button, shown in the tally
        self.calc_result = None   # the last calculation (not saved)

    # ---- sheets ------------------------------------------------------------------------------------------------------
    def sheet(self):
        return catalog.BY_ID[self.current]

    def label_of(self, sheet):
        return "Stage %d %s, item %d of %d" % (sheet["stage"] + 1, catalog.STAGES[sheet["stage"]]["name"], sheet["number"], catalog.PER_STAGE)

    def open_sheet(self, sid):
        if not isinstance(sid, str) or sid not in catalog.BY_ID:
            return self.view("There is no such sheet.", ok=False)
        self.current = sid
        self.calc_result = None
        return self.view("%s: %s" % (self.label_of(self.sheet()), self.sheet()["title"]))

    def next_sheet(self):
        ids = [s["id"] for s in catalog.ALL]
        start = ids.index(self.current) + 1 if self.current in ids else 0
        waiting = [i for i in ids[start:] + ids[:start] if i not in self.ticked]
        if not waiting:
            return self.view("Every item on the checklist is ticked.", ok=False)
        return self.open_sheet(waiting[0])

    # ---- answering ----------------------------------------------------------------------------------------------------
    def answer(self, request):
        sheet = self.sheet()
        sid = sheet["id"]
        if sid in self.ticked:
            return self.view("This item is already ticked.", ok=False)
        if sheet["kind"] == "pick":
            option = _int(request.get("option"), 0, len(sheet["options"]) - 1)
            if option is None:
                return self.view("Choose one of the answers.", ok=False)
            kind, why = ("right" if option == catalog.winner(sheet) else "wrong"), ""
        else:
            kind, why = check.judge_number(catalog.solve(sheet), sheet["places"], request.get("text"))
        if kind == "unread":
            return self.view(why, ok=False)
        if kind == "wrong":
            self.tries[sid] = min(MAX_COUNT, self.tries.get(sid, 0) + 1)
            return self.view("Not yet. Nothing is lost: try again as often as you like.")
        return self.tick(sheet)

    def tick(self, sheet):
        sid = sheet["id"]
        first_go = not self.tries.get(sid) and self.rungs.get(sid, 0) < 3
        self.ticked.append(sid)
        if first_go:
            self.first.append(sid)
        self.tries.pop(sid, None)
        if sid in self.peeked:
            self.peeked.remove(sid)
        return self.view("Ticked. %s Part of the rocket lights up." % (
            "That is %s." % (sheet["answer"] if sheet["kind"] == "pick" else units.with_word(sheet["answer"], sheet["unit"]))))

    def peek(self):
        sid = self.current
        if sid in self.ticked:
            return self.view("The whole method is on the sheet.", ok=False)
        if sid not in self.peeked:
            self.peeked.append(sid)
        return self.view("First line of the method: " + self.sheet()["method"][0])

    def hint(self):
        """Open the next rung of this sheet's ladder. Free, counted once per press."""
        sheet = self.sheet()
        sid = sheet["id"]
        if sid in self.ticked:
            return self.view("This item is already ticked.", ok=False)
        rung = min(self.rungs.get(sid, 0), hints.rung_cap(difficulty))
        new = hints.next_rung(rung, difficulty)
        if new is None:
            if difficulty == "hard":
                return self.view("Hard has no answer step. The Difficulty panel can switch to Normal or Easy if you want it.", ok=False)
            return self.view("That is every hint there is for this item.", ok=False)
        self.rungs[sid] = new
        self.hints_used = min(MAX_COUNT, self.hints_used + 1)
        words = {1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened: the method is shown."}[new]
        if new == 2 and rung == 0:
            words = "Nudge and hint opened."
        return self.view(words)

    # ---- facts ---------------------------------------------------------------------------------------------------------
    def pages(self):
        return notebook.filled({catalog.BY_ID[i]["page"] for i in self.ticked if i in catalog.BY_ID})

    def facts(self):
        """The numbers the goals and the achievements are read from."""
        counts = self.stage_counts()
        return {"ticked": len([i for i in self.ticked if i in catalog.BY_ID]), "best_stage": max(counts),
                "stages_lit": sum(1 for c in counts if c >= catalog.PER_STAGE), "first": len(self.first), "pages": len(self.pages())}

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != catalog.ALL[0]["id"]:
            data["current"] = self.current
        if self.ticked:
            data["ticked"] = list(self.ticked)
        if self.first:
            data["first"] = list(self.first)
        if self.tries:
            data["tries"] = dict(sorted(self.tries.items()))
        if self.peeked:
            data["peeked"] = sorted(self.peeked)
        rungs = {k: n for k, n in sorted(self.rungs.items()) if n}
        if rungs:
            data["rungs"] = rungs
        if self.hints_used:
            data["hints_used"] = self.hints_used
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default."""
        data = data if isinstance(data, dict) else {}
        self.__init__()
        known = catalog.BY_ID
        current = data.get("current")
        if isinstance(current, str) and current in known:
            self.current = current
        self.ticked = _ids(data.get("ticked"), known)
        self.first = [i for i in _ids(data.get("first"), known) if i in self.ticked]
        raw = data.get("tries") if isinstance(data.get("tries"), dict) else {}
        self.tries = {k: _int(v, 1) for k, v in raw.items() if k in known and k not in self.ticked and _int(v, 1)}
        self.peeked = [i for i in _ids(data.get("peeked"), known) if i not in self.ticked]
        raw = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {k: _int(v, 1, 3) for k, v in raw.items() if k in known and _int(v, 1, 3)}
        self.hints_used = _int(data.get("hints_used"), default=0)

    # ---- the view ----------------------------------------------------------------------------------------------------
    def stage_counts(self):
        counts = [sum(1 for s in catalog.in_stage(i) if s["id"] in self.ticked) for i in range(len(catalog.STAGES))]
        return counts + [0] * (len(rocket.NAMES) - len(counts))

    def _stages(self):
        out = []
        for i, stage in enumerate(catalog.STAGES):
            sheets = [{"id": s["id"], "number": s["number"], "title": s["title"], "ticked": s["id"] in self.ticked,
                       "current": s["id"] == self.current} for s in catalog.in_stage(i)]
            out.append({"number": i + 1, "name": stage["name"], "blurb": stage["blurb"], "done": sum(1 for s in sheets if s["ticked"]),
                        "total": len(sheets), "sheets": sheets})
        return out

    def _totals(self):
        done = len([i for i in self.ticked if i in catalog.BY_ID])
        lit = sum(1 for c in self.stage_counts() if c >= catalog.PER_STAGE)
        return {"ticked": done, "total": catalog.TOTAL, "percent": 100 * done // catalog.TOTAL, "stages_lit": lit, "stages": len(catalog.STAGES)}

    def _notebook(self):
        stage_of = {}
        for s in catalog.ALL:
            name = catalog.STAGES[s["stage"]]["name"]
            if name not in stage_of.setdefault(s["page"], []):
                stage_of[s["page"]].append(name)
        return notebook.view(set(self.pages()), stage_of)

    def view(self, message="", ok=True):
        sheet = self.sheet()
        return {"ok": ok, "message": message,
                "sheet": sheet_view.view(sheet, sheet["id"] in self.ticked, self.tries.get(sheet["id"], 0), sheet["id"] in self.peeked,
                                         catalog.STAGES[sheet["stage"]]["name"], self.label_of(sheet)),
                "stages": self._stages(), "totals": self._totals(), "pad": rocket.pad_svg(self.stage_counts()),
                "calc": self.calc_result, "goals": goals.next_goals(self.facts()), "notebook": self._notebook(), "difficulty": difficulty,
                "hint": hints.view(sheet, sheet["id"] in self.ticked, self.rungs.get(sheet["id"], 0), difficulty),
                "hints_used": self.hints_used, "pages": len(self.pages())}


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "sheet":
        return g.open_sheet(request.get("id"))
    if action == "next":
        return g.next_sheet()
    if action == "answer":
        return g.answer(request)
    if action == "peek":
        return g.peek()
    if action == "calc":
        result, note = calc.calculate(request.get("text"))
        g.calc_result = {"result": result, "note": note}
        return g.view("Calculator: " + (result or note), ok=bool(result))
    if action == "hint":
        return g.hint()
    if action == "difficulty":
        global difficulty
        level = request.get("level")
        if level not in DIFFICULTIES:
            return g.view("That is not a difficulty.", ok=False)
        difficulty = level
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
        refresh = getattr(js.window, "orbitMathsRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
