"""Pattern Match -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  tape {id}                 put a tape on the receiver (all 36 are open from the start)
  step {by}                 the tape before or after (-1 or 1)
  next                      the next tape not yet cleared
  type {pattern}            mark the lines with this pattern; if it clears the tape, record it
  wipe                      empty the pattern field
  hint                      open the next rung of this tape's hint ladder (nudge, hint, answer); free
  use                       put the answer in the field (after the answer rung is open)
  again                     close this tape's hints and empty the field, to try it without them
  practice                  a new practice tape (the next in a fixed list)
  code {code}               the practice tape for a typed seed code
  difficulty {level}        easy | normal | hard (never saved; only changes the suggestion ladder)
  reset                     start over (everything)
"""

import json

import achievements
import check
import gen
import goals
import info
import matcher
import render
import tapes
import toolbox

SCHEMA = 1
MAX_PRACTICE = 200
MAX_NUMBER = 10 ** 6

# AN-17: the difficulty only changes the suggestion ladder (the highest rung it opens) and, on Easy, how much help still counts as none.
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}
difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone
UNAIDED_BELOW = {"easy": 3, "normal": 2, "hard": 2}   # a tape cleared with fewer rungs open than this counts as cleared without help


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _text(value):
    """A stored or typed pattern: text no longer than the matcher takes (plus a little, so the refusal can say so)."""
    return value[:matcher.MAX_PATTERN + 1] if isinstance(value, str) else ""


def tape_of(tape_id):
    """The tape for an id ("c2t3" or "p:PATTERNMATCH-XXXXX"), or None."""
    if not isinstance(tape_id, str):
        return None
    if tape_id.startswith("p:"):
        code = gen.normal_code(tape_id[2:])
        return gen.make(code) if code and tape_id == "p:" + code else None
    return tapes.BY_ID.get(tape_id)


def characters(n):
    return "%d character%s" % (n, "" if n == 1 else "s")


class Game:
    def __init__(self):
        self.current = tapes.ORDER[0]
        self.drafts = {}                 # tape id -> what is typed there
        self.best = {}                   # authored tape id -> the shortest pattern that has cleared it
        self.log = []                    # authored tape ids, in the order first cleared
        self.practice = {}               # seed code -> a pattern that cleared it
        self.next_code = 1
        self.tools = {}                  # tool id -> [tape id, the pattern that earned it]
        self.unaided = set()             # authored tape ids cleared with no Hint or Answer rung open
        self.rungs = {}                  # tape id -> hint rungs open now
        self.asked = {}                  # tape id -> most rungs ever opened
        self._judged = None              # (tape id, pattern, result)

    # ---- the receiver --------------------------------------------------------------------------------------------------
    @property
    def tape(self):
        return tape_of(self.current)

    def pattern(self):
        return self.drafts.get(self.current, "")

    def judged(self):
        key = (self.current, self.pattern())
        if self._judged is None or self._judged[0] != key:
            self._judged = (key, check.judge(key[1], self.tape))
        return self._judged[1]

    def put(self, tape_id):
        self.current = tape_id
        return self.view("%s is on the receiver." % self.tape["title"])

    def type(self, pattern):
        if not isinstance(pattern, str):
            return self.view("A pattern is text.", ok=False)
        pattern = _text(pattern)
        if pattern:
            self.drafts[self.current] = pattern
        else:
            self.drafts.pop(self.current, None)
        result = self.judged()
        if result["cleared"]:
            return self.view(self._record(pattern, result))
        return self.view(self._words(result), ok=result["status"] in ("ok", "empty"))

    def _words(self, result):
        if result["status"] == "empty":
            return "Type a pattern. The lines mark themselves as you type."
        if result["status"] != "ok":
            return result["error"]
        counts = result["counts"]
        parts = []
        if counts["missed"]:
            parts.append("%d to keep still missed" % counts["missed"])
        if counts["static"]:
            parts.append("%d static still caught" % counts["static"])
        if counts["wrong_pull"]:
            parts.append("%d pulled out the wrong thing" % counts["wrong_pull"])
        if parts:
            return ", ".join(parts) + "."
        hidden = result["hidden"]
        example = hidden["example"]
        kind = "should be kept" if example["keep"] else "is static"
        if example["keep"] and example["caught"]:
            kind = "should give a different value"
        return ("Every line you can see is right, but the second tape of unseen lines slips on %d of %d. One is “%s”, which %s."
                % (hidden["bad"], hidden["total"], example["text"], kind))

    def _record(self, pattern, result):
        """Keep what a clearing pattern earns. Returns the sentence to show."""
        tape = self.tape
        new_tools = [t for t in result["tools"] if t in toolbox.IDS and t not in self.tools]
        for tool in new_tools:
            self.tools[tool] = [self.current, pattern]
        tail = ""
        if new_tools:
            names = [t[2] for t in toolbox.TOOLS if t[0] in new_tools]
            tail = " New in the Toolbox: %s." % ", ".join(names)
        if tape["chapter"] is None:
            code = tape["code"]
            fresh = code not in self.practice
            if fresh and len(self.practice) >= MAX_PRACTICE:
                self.practice.pop(next(iter(self.practice)))
            if fresh or len(pattern) < len(self.practice[code]):
                self.practice[code] = pattern
            return ("Practice tape cleared." if fresh else "Still clear.") + tail
        tape_id = tape["id"]
        fresh = tape_id not in self.best
        if self.rungs.get(tape_id, 0) < UNAIDED_BELOW[difficulty]:
            self.unaided.add(tape_id)
        had_par = not fresh and len(self.best[tape_id]) <= tapes.par(tape)
        if fresh:
            self.log.append(tape_id)
        if fresh or len(pattern) < len(self.best[tape_id]):
            self.best[tape_id] = pattern
        par = tapes.par(tape)
        mark = " Par mark earned." if len(pattern) <= par and not had_par else ""
        if fresh:
            return "Tape cleared! The clean messages are in the Signal Log.%s%s" % (mark, tail)
        return "Still clear. Your shortest here is %s; par is %d.%s%s" % (characters(len(self.best[tape_id])), par, mark, tail)

    # ---- hints ---------------------------------------------------------------------------------------------------------
    def hint(self):
        rung = self.rungs.get(self.current, 0)
        if rung >= TOP_RUNG[difficulty]:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "That is every hint there is for this tape.", ok=False)
        rung = 2 if difficulty == "easy" and rung == 0 else rung + 1
        self.rungs[self.current] = rung
        self.asked[self.current] = max(rung, self.asked.get(self.current, 0))
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung])

    def use(self):
        if min(self.rungs.get(self.current, 0), TOP_RUNG[difficulty]) < 3:
            return self.view("Open the answer first.", ok=False)
        return self.type(self.tape["ref"])

    def again(self):
        self.rungs.pop(self.current, None)
        self.drafts.pop(self.current, None)
        return self.view("Hints are closed and the field is empty. Clear it again in your own time.")

    # ---- practice ------------------------------------------------------------------------------------------------------
    def new_practice(self):
        code = gen.code_number(self.next_code)
        while code in self.practice and self.next_code < MAX_NUMBER:
            self.next_code += 1
            code = gen.code_number(self.next_code)
        self.next_code = min(MAX_NUMBER, self.next_code + 1)
        return self.put("p:" + code)

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != tapes.ORDER[0]:
            data["current"] = self.current
        if self.drafts:
            data["drafts"] = dict(self.drafts)
        if self.best:
            data["best"] = dict(self.best)
            data["log"] = list(self.log)
        if self.practice:
            data["practice"] = dict(self.practice)
        if self.next_code != 1:
            data["next_code"] = self.next_code
        if self.tools:
            data["tools"] = {tool: list(pair) for tool, pair in self.tools.items()}
        if self.unaided:
            data["unaided"] = sorted(self.unaided)
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.asked:
            data["asked"] = dict(self.asked)
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved patterns are run again, not trusted."""
        data = data if isinstance(data, dict) else {}
        self.__init__()

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def listed(key):
            value = data.get(key)
            return value if isinstance(value, list) else []

        if tape_of(data.get("current")):
            self.current = data["current"]
        for tape_id, text in list(table("drafts").items())[:300]:
            if tape_of(tape_id) and _text(text):
                self.drafts[tape_id] = _text(text)
        best = table("best")
        order = [i for i in listed("log") if isinstance(i, str)]
        for tape_id in order + [i for i in tapes.ORDER if i not in order]:
            tape = tapes.BY_ID.get(tape_id)
            text = _text(best.get(tape_id))
            if tape and text and tape_id not in self.best and check.clears(text, tape):
                self.best[tape_id] = text
                self.log.append(tape_id)
        for code, text in list(table("practice").items())[-MAX_PRACTICE:]:
            if gen.normal_code(code) == code and _text(text) and check.clears(_text(text), gen.make(code)):
                self.practice[code] = _text(text)
        self.next_code = _int(data.get("next_code"), 1, default=1)
        for tool, pair in table("tools").items():
            if tool not in toolbox.IDS or not (isinstance(pair, (list, tuple)) and len(pair) == 2):
                continue
            tape, text = tape_of(pair[0]), _text(pair[1])
            if not tape or not text:
                continue
            judged = check.judge(text, tape)
            if judged["cleared"] and tool in judged["tools"]:
                self.tools[tool] = [pair[0], text]
        self.unaided = {i for i in listed("unaided") if isinstance(i, str) and i in self.best}
        for key, target in (("rungs", self.rungs), ("asked", self.asked)):
            for tape_id, n in list(table(key).items())[:400]:
                if tape_of(tape_id) and _int(n, 1, 3):
                    target[tape_id] = n
        for tape_id, n in self.rungs.items():
            self.asked[tape_id] = max(n, self.asked.get(tape_id, 0))

    # ---- the view ------------------------------------------------------------------------------------------------------
    def pars(self):
        return [i for i, text in self.best.items() if len(text) <= tapes.par(tapes.BY_ID[i])]

    def facts(self):
        return achievements.facts(list(self.best), self.pars(), list(self.tools), self.unaided, self.asked, len(self.practice))

    def _tape_view(self):
        tape = self.tape
        judged = self.judged()
        practice = tape["chapter"] is None
        rung = min(self.rungs.get(self.current, 0), TOP_RUNG[difficulty])
        best = self.practice.get(tape.get("code")) if practice else self.best.get(tape["id"])
        return {"id": tape["id"], "title": tape["title"], "story": tape["story"], "practice": practice, "code": tape.get("code", ""),
                "chapter": None if practice else tape["chapter"] + 1, "number": tape["number"], "labels": list(tape["labels"]),
                "chapter_name": "Practice Static" if practice else tapes.CHAPTERS[tape["chapter"]]["name"],
                "intro": "A tape made from its code. The same code always makes the same tape." if practice else tapes.CHAPTERS[tape["chapter"]]["intro"],
                "pattern": self.pattern(), "status": judged["status"], "error": judged["error"], "lines": judged["lines"],
                "counts": judged["counts"], "cleared_now": judged["cleared"], "cleared": best is not None, "best": best or "",
                "par": None if practice else tapes.par(tape), "par_mark": bool(best) and not practice and len(best) <= tapes.par(tape),
                "note": tape["log"] if best is not None else "",
                "hint": {"rung": rung, "nudge": tape["nudge"] if rung >= 1 else "", "hint": tape["hint"] if rung >= 2 else "",
                         "answer": tape["ref"] if rung >= 3 else ""}}

    def _chapters(self):
        out = []
        pars = set(self.pars())
        for number, chapter in enumerate(tapes.CHAPTERS):
            rows = [{"id": t["id"], "number": t["number"], "title": t["title"], "cleared": t["id"] in self.best, "par": t["id"] in pars,
                     "current": t["id"] == self.current} for t in chapter["tapes"]]
            out.append({"number": number + 1, "name": chapter["name"], "tapes": rows, "done": sum(1 for r in rows if r["cleared"]), "total": len(rows)})
        return out

    def _log(self):
        out = []
        for tape_id in self.log:
            tape = tapes.BY_ID[tape_id]
            lines = [text for text, keep, _w in check.lines_of(tape) if keep]
            out.append({"id": tape_id, "title": tape["title"], "chapter": tapes.CHAPTERS[tape["chapter"]]["name"], "number": tape["number"],
                        "lines": lines, "note": tape["log"], "pattern": self.best[tape_id]})
        return out

    def view(self, message="", ok=True):
        facts = self.facts()
        cleared = len(self.best)
        return {"ok": ok, "message": message, "difficulty": difficulty, "hint_top": TOP_RUNG[difficulty], "tape": self._tape_view(), "chapters": self._chapters(),
                "totals": {"cleared": cleared, "total": tapes.TOTAL, "percent": int(100 * cleared / tapes.TOTAL), "tools": len(self.tools),
                           "tools_total": toolbox.TOTAL, "pars": len(self.pars()), "practice": len(self.practice)},
                "sky": render.sky_svg(tapes.CHAPTERS, self.best, "Sky map: %d of %d stars lit." % (cleared, tapes.TOTAL)),
                "log": self._log(), "toolbox": toolbox.shelf(self.tools), "goals": goals.next_goals(facts), "info": info.view(),
                "achievements": achievements.view(facts), "achievements_summary": achievements.summary(facts)}


game = Game()


def set_difficulty(level):
    global difficulty
    if level not in TOP_RUNG:
        return game.view("That is not a difficulty.", ok=False)
    difficulty = level
    return game.view("")


def _dispatch(g, action, request):
    if action == "difficulty":
        return set_difficulty(request.get("level"))
    if action == "open":
        return g.view()
    if action == "reset":
        g.__init__()
        return g.view("Starting over.")
    if action == "tape":
        if not tape_of(request.get("id")):
            return g.view("There is no such tape.", ok=False)
        return g.put(request["id"])
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        if not by:
            return g.view("There is no such tape.", ok=False)
        at = tapes.ORDER.index(g.current) if g.current in tapes.BY_ID else (-1 if by > 0 else 0)
        return g.put(tapes.ORDER[(at + by) % tapes.TOTAL])
    if action == "next":
        at = tapes.ORDER.index(g.current) + 1 if g.current in tapes.BY_ID else 0
        waiting = [i for i in tapes.ORDER[at:] + tapes.ORDER[:at] if i not in g.best]
        if not waiting:
            return g.view("Every tape is cleared. Practice Static has as many more as you like.", ok=False)
        return g.put(waiting[0])
    if action == "type":
        return g.type(request.get("pattern"))
    if action == "wipe":
        g.drafts.pop(g.current, None)
        return g.view("The field is empty.")
    if action == "hint":
        return g.hint()
    if action == "use":
        return g.use()
    if action == "again":
        return g.again()
    if action == "practice":
        return g.new_practice()
    if action == "code":
        code = gen.normal_code(request.get("code"))
        if not code:
            return g.view("A code is five letters and digits, such as %s." % gen.code_number(1).split("-")[1], ok=False)
        return g.put("p:" + code)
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
        refresh = getattr(js.window, "patternMatchRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
