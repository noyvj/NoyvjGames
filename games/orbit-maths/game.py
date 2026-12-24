"""Orbit Maths -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                 the current view
  sheet {id}           open a sheet (every stage and sheet is open from the start)
  next                 the next sheet not yet ticked
  answer {text}        check a number answer; answer {option} checks a pick (option is its number, 0 up)
  peek                 show the first line of the method (offered after a wrong answer)
  calc {text}          the calculator panel: exact arithmetic
  reset                start over (everything)
"""

import json

import calc
import catalog
import check
import rocket
import sheet_view
import units

SCHEMA = 1
MAX_COUNT = 10 ** 9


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
        first_go = not self.tries.get(sid)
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

    def view(self, message="", ok=True):
        sheet = self.sheet()
        return {"ok": ok, "message": message,
                "sheet": sheet_view.view(sheet, sheet["id"] in self.ticked, self.tries.get(sheet["id"], 0), sheet["id"] in self.peeked,
                                         catalog.STAGES[sheet["stage"]]["name"], self.label_of(sheet)),
                "stages": self._stages(), "totals": self._totals(), "pad": rocket.pad_svg(self.stage_counts()),
                "calc": self.calc_result}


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
