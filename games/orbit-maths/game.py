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
  practice {stage}     open the current Practice Pad sheet of a stage (1 to 5)
  practice_next {stage}   the next practice sheet (the old one is put away)
  practice_seed {text}    use a typed seed; practice_new picks a new one
  launch               once every stage is lit: watch Heron go (again as often as you like)
  calc {text}          the calculator panel: exact arithmetic
  reset                start over (everything)
"""

import json

import achievements
import calc
import catalog
import check
import gen
import hints
import info
import notebook
import practice as practice_pad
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
        self.practice = practice_pad.Practice()
        self.practice_first = 0   # practice sheets answered right first time
        self.launched = False
        self.answers_seen = False  # the third hint step has been opened on some sheet (the Second Opinion achievement)
        self.calc_result = None   # the last calculation (not saved)

    # ---- sheets ------------------------------------------------------------------------------------------------------
    def sheet(self):
        if self.current in catalog.BY_ID:
            return catalog.BY_ID[self.current]
        return self.practice.sheet(int(self.current.split(":")[1]))

    def is_ticked(self, sheet):
        if sheet.get("practice"):
            return self.practice.is_done(sheet["stage"])
        return sheet["id"] in self.ticked

    def label_of(self, sheet):
        if sheet.get("real"):
            return "Real figures, sheet %d of %d" % (sheet["number"], len(catalog.REAL))
        if sheet.get("practice"):
            return "Practice Pad, %s, sheet %d (seed %s)" % (catalog.STAGES[sheet["stage"]]["name"], sheet["number"], self.practice.seed)
        return "Stage %d %s, item %d of %d" % (sheet["stage"] + 1, catalog.STAGES[sheet["stage"]]["name"], sheet["number"], catalog.PER_STAGE)

    def open_sheet(self, sid):
        if not isinstance(sid, str) or sid not in catalog.BY_ID:
            return self.view("There is no such sheet.", ok=False)
        self.current = sid
        self.calc_result = None
        return self.view("%s: %s" % (self.label_of(self.sheet()), self.sheet()["title"]))

    def open_practice(self, stage, advance=False):
        number = _int(stage, 1, len(catalog.STAGES))
        if number is None:
            return self.view("There is no such stage.", ok=False)
        index = number - 1
        if advance:
            self._forget(gen.practice_id(index, self.practice.number[index]))
            self.practice.advance(index)
        self.current = gen.practice_id(index, self.practice.number[index])
        self.calc_result = None
        return self.view("%s: %s" % (self.label_of(self.sheet()), self.sheet()["title"]))

    def _forget(self, sid):
        """Drop the marks of a practice sheet that is put away."""
        self.tries.pop(sid, None)
        self.rungs.pop(sid, None)
        if sid in self.peeked:
            self.peeked.remove(sid)

    def _reseed(self, message, ok=True):
        """After a seed change, a practice sheet on show is replaced by the new seed's first one."""
        for sid in [k for k in list(self.tries) + list(self.rungs) + list(self.peeked) if k.startswith("x:")]:
            self._forget(sid)
        if ok and self.current.startswith("x:"):
            index = int(self.current.split(":")[1])
            self.current = gen.practice_id(index, 1)
            self.calc_result = None
        return self.view(message, ok=ok)

    def launch(self):
        if self.facts()["stages_lit"] < len(catalog.STAGES):
            return self.view("Heron launches when every stage of the checklist is lit.", ok=False)
        self.launched = True
        return self.view("Liftoff. Heron is away, and every number on the checklist holds. Nicely done, numbers clerk.")

    def next_sheet(self):
        group = catalog.REAL if self.current.startswith("r") else catalog.ALL
        ids = [s["id"] for s in group]
        start = ids.index(self.current) + 1 if self.current in ids else 0
        waiting = [i for i in ids[start:] + ids[:start] if i not in self.ticked]
        if not waiting:
            return self.view("Every sheet in this set is ticked.", ok=False)
        return self.open_sheet(waiting[0])

    # ---- answering ----------------------------------------------------------------------------------------------------
    def answer(self, request):
        sheet = self.sheet()
        sid = sheet["id"]
        if self.is_ticked(sheet):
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
        if sheet.get("practice"):
            self.practice.record(sheet["stage"])
            self.practice_first += 1 if first_go else 0
        else:
            self.ticked.append(sid)
            if first_go:
                self.first.append(sid)
        self.tries.pop(sid, None)
        if sid in self.peeked:
            self.peeked.remove(sid)
        said = sheet["answer"] if sheet["kind"] == "pick" else units.with_word(sheet["answer"], sheet["unit"])
        if sheet.get("practice"):
            return self.view("Right: %s. Practice sheets solved: %d." % (said, self.practice.solved))
        if sheet.get("real"):
            return self.view("Ticked. That is %s." % said)
        lit = sum(1 for s in catalog.in_stage(sheet["stage"]) if s["id"] in self.ticked) == catalog.PER_STAGE
        tail = "The whole %s stage is lit." % catalog.STAGES[sheet["stage"]]["name"] if lit else "Part of the rocket lights up."
        return self.view("Ticked. That is %s. %s" % (said, tail))

    def peek(self):
        sid = self.current
        if self.is_ticked(self.sheet()):
            return self.view("The whole method is on the sheet.", ok=False)
        if sid not in self.peeked:
            self.peeked.append(sid)
        return self.view("First line of the method: " + self.sheet()["method"][0])

    def hint(self):
        """Open the next rung of this sheet's ladder. Free, counted once per press."""
        sheet = self.sheet()
        sid = sheet["id"]
        if self.is_ticked(sheet):
            return self.view("This item is already ticked.", ok=False)
        rung = min(self.rungs.get(sid, 0), hints.rung_cap(difficulty))
        new = hints.next_rung(rung, difficulty)
        if new is None:
            if difficulty == "hard":
                return self.view("Hard has no answer step. The Difficulty panel can switch to Normal or Easy if you want it.", ok=False)
            return self.view("That is every hint there is for this item.", ok=False)
        self.rungs[sid] = new
        if new >= 3:
            self.answers_seen = True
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
        checklist = {s["id"] for s in catalog.ALL}
        return {"ticked": sum(1 for i in self.ticked if i in checklist), "best_stage": max(counts),
                "half_stages": sum(1 for c in counts if c >= catalog.PER_STAGE // 2),
                "real": sum(1 for s in catalog.REAL if s["id"] in self.ticked), "answers_seen": 1 if self.answers_seen else 0,
                "stages_lit": sum(1 for c in counts if c >= catalog.PER_STAGE), "first": len(self.first) + self.practice_first, "practice": self.practice.solved,
                "launched": 1 if self.launched else 0, "pages": len(self.pages())}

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
        practice = self.practice.to_dict()
        if practice:
            data["practice"] = practice
        if self.practice_first:
            data["practice_first"] = self.practice_first
        if self.launched:
            data["launched"] = True
        if self.answers_seen:
            data["answers_seen"] = True
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default."""
        data = data if isinstance(data, dict) else {}
        self.__init__()
        known = catalog.BY_ID
        self.practice.load(data.get("practice"))
        live = {gen.practice_id(i, n) for i, n in enumerate(self.practice.number)}
        current = data.get("current")
        if isinstance(current, str) and (current in known or current in live):
            self.current = current
        self.ticked = _ids(data.get("ticked"), known)
        self.first = [i for i in _ids(data.get("first"), known) if i in self.ticked]
        raw = data.get("tries") if isinstance(data.get("tries"), dict) else {}
        open_ids = (set(known) - set(self.ticked)) | {i for i in live if not self.practice.is_done(int(i.split(":")[1]))}
        self.tries = {k: _int(v, 1) for k, v in raw.items() if k in open_ids and _int(v, 1)}
        self.peeked = _ids(data.get("peeked"), open_ids)
        raw = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {k: _int(v, 1, 3) for k, v in raw.items() if (k in known or k in live) and _int(v, 1, 3)}
        self.hints_used = _int(data.get("hints_used"), default=0)
        self.practice_first = _int(data.get("practice_first"), default=0)
        self.launched = data.get("launched") is True and self.facts()["stages_lit"] >= len(catalog.STAGES)
        self.answers_seen = data.get("answers_seen") is True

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
        done = self.facts()["ticked"]
        lit = sum(1 for c in self.stage_counts() if c >= catalog.PER_STAGE)
        return {"ticked": done, "total": catalog.TOTAL, "percent": 100 * done // catalog.TOTAL, "stages_lit": lit, "stages": len(catalog.STAGES)}

    def _notebook(self):
        stage_of = {}
        for s in catalog.ALL:
            name = catalog.STAGES[s["stage"]]["name"]
            if name not in stage_of.setdefault(s["page"], []):
                stage_of[s["page"]].append(name)
        return notebook.view(set(self.pages()), stage_of)

    def _real(self):
        return [{"id": s["id"], "number": s["number"], "title": s["title"], "ticked": s["id"] in self.ticked, "current": s["id"] == self.current}
                for s in catalog.REAL]

    def _practice(self):
        stages = [{"number": i + 1, "name": s["name"], "sheet": self.practice.number[i], "done": self.practice.is_done(i),
                   "current": self.current == gen.practice_id(i, self.practice.number[i])} for i, s in enumerate(catalog.STAGES)]
        return {"seed": self.practice.seed, "solved": self.practice.solved, "stages": stages}

    def view(self, message="", ok=True):
        sheet = self.sheet()
        ticked = self.is_ticked(sheet)
        return {"ok": ok, "message": message,
                "sheet": sheet_view.view(sheet, ticked, self.tries.get(sheet["id"], 0), sheet["id"] in self.peeked,
                                         catalog.STAGES[sheet["stage"]]["name"], self.label_of(sheet)),
                "stages": self._stages(), "totals": self._totals(), "pad": rocket.pad_svg(self.stage_counts(), launched=self.launched),
                "practice": self._practice(), "launch": {"available": self.facts()["stages_lit"] >= len(catalog.STAGES), "launched": self.launched},
                "calc": self.calc_result, "goals": achievements.next_goals(self.facts()), "real": self._real(),
                "achievements": achievements.view(self.facts()), "achievements_summary": achievements.summary(self.facts()), "notebook": self._notebook(), "difficulty": difficulty,
                "hint": hints.view(sheet, ticked, self.rungs.get(sheet["id"], 0), difficulty),
                "hints_used": self.hints_used, "info": info.view(), "pages": len(self.pages())}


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
    if action == "practice":
        return g.open_practice(request.get("stage"))
    if action == "practice_next":
        return g.open_practice(request.get("stage"), advance=True)
    if action == "practice_seed":
        ok, message = g.practice.set_seed(request.get("text") if isinstance(request.get("text"), str) else "")
        return g._reseed(message, ok)
    if action == "practice_new":
        return g._reseed(g.practice.new_seed())
    if action == "launch":
        return g.launch()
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
