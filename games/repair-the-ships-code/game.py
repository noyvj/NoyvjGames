"""Repair the Ship's Code -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). The player's code runs only inside sandbox.py, only when Run is pressed, under a
counted step budget. Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                     the current view
  level {id}               open a system
  next                     open the next system not yet fixed
  edit {code}              keep what is typed in the editor (it does not run)
  run {code}               run every test of this system against the code (code is optional)
  reset                    put the broken code back and start this system fresh (it stays fixed if it was)
  read {test}              note that a test was opened and read
  swap {token, option}     tap mode: put `option` where tappable word number `token` is
  line {key, option}       tap mode: rewrite a whole line another way
  hint                     open the next rung: nudge, hint, answer
  apply                    after the answer rung: put the repaired code in the editor (Run still has to be pressed)
  restart                  erase everything
  difficulty {level}       easy | normal | hard (never saved; only changes the suggestion ladder)
"""

import json

import achievements
import check
import hints
import levels
import state as states
import tokens
import view as views
from sandbox_limits import MAX_SOURCE


difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so restart and load leave it alone
UNAIDED_UP_TO = {"easy": 2, "normal": 1, "hard": 1}   # a system fixed with at most this many rungs counts as fixed without help


class Game:
    def __init__(self):
        self.state = states.fresh()
        self.results = {}          # level id -> (code that ran, result). Not saved: loading never runs code.
        self.read_pending = False  # a failing or unrun test was opened since the last Run. Not saved.

    # ---- helpers ------------------------------------------------------------------------------------------------------
    @property
    def lid(self):
        return self.state["current"]

    @property
    def level(self):
        return levels.BY_ID[self.lid]

    @property
    def code(self):
        return self.state["code"].get(self.lid, self.level["code"])

    def set_code(self, code):
        if code == self.level["code"]:
            self.state["code"].pop(self.lid, None)
        else:
            self.state["code"][self.lid] = code

    def attempt(self):
        return self.state["attempt"].setdefault(self.lid, {"runs": 0, "rung": 0})

    def view(self, message="", ok=True):
        kept = self.results.get(self.lid)
        result = kept[1] if kept else None
        return views.build(self.state, result, bool(kept) and kept[0] != self.code, message, ok, difficulty)

    # ---- actions ------------------------------------------------------------------------------------------------------
    def open_level(self, lid):
        if not isinstance(lid, str) or lid not in levels.BY_ID:
            return self.view("There is no such system.", ok=False)
        self.state["current"] = lid
        self.read_pending = False
        return self.view("%s: %s" % (self.level["title"], self.level["system"]))

    def next_level(self):
        order = levels.ORDER
        start = order.index(self.lid)
        for step in range(1, len(order) + 1):
            lid = order[(start + step) % len(order)]
            if lid not in self.state["fixed"]:
                return self.open_level(lid)
        return self.view("Every system is online. Well done.", ok=False)

    def edit(self, code):
        if not isinstance(code, str):
            return self.view("That is not code.", ok=False)
        if len(code) > MAX_SOURCE:
            return self.view("The code is too long for this system (the limit is %d characters)." % MAX_SOURCE, ok=False)
        self.set_code(code.replace("\r\n", "\n").replace("\t", "    "))
        return self.view()

    def run(self, code=None):
        if code is not None:
            reply = self.edit(code)
            if not reply["ok"]:
                return reply
        lv, lid = self.level, self.lid
        attempt = self.attempt()
        attempt["runs"] += 1
        self.state["tally"]["runs"] += 1
        if self.read_pending:
            self.state["careful"] += 1
            self.read_pending = False
        result = check.run_level(lv, self.code, levels.helper_trees(lid))
        self.results[lid] = (self.code, result)
        green = sum(1 for t in result["tests"] if t["ok"])
        if green > self.state["green"].get(lid, 0):
            self.state["green"][lid] = green
        if result["error"]:
            return self.view("Line %d: %s" % (result["error"]["line"], result["error"]["plain"]))
        total = len(result["tests"])
        if not check.passes(result):
            stopped = next((t["error"] for t in result["tests"] if t["error"] and t["error"]["kind"] in ("steps", "big")), None)
            words = " " + stopped["plain"] if stopped else ""
            return self.view("%d of %d tests pass.%s" % (green, total, words))
        self.succeed(lid, attempt)
        words = "All %d tests pass. %s is online." % (total, lv["title"])
        if len(self.state["fixed"]) == levels.TOTAL:
            words += " That was the last one: the Wren is awake."
        return self.view(words)

    def succeed(self, lid, attempt):
        def add(key):
            if lid not in self.state[key]:
                self.state[key].append(lid)

        add("fixed")
        if attempt["runs"] == 1:
            add("clean")
        if attempt["rung"] <= UNAIDED_UP_TO[difficulty]:
            add("unaided")
        if tidy(levels.BY_ID[lid], self.code):
            add("tidy")

    def reset(self):
        self.state["code"].pop(self.lid, None)
        self.state["attempt"].pop(self.lid, None)
        self.results.pop(self.lid, None)
        self.read_pending = False
        return self.view("The broken code is back. Your fixed systems stay fixed.")

    def read(self, i):
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(self.level["tests"]):
            return self.view("There is no such test.", ok=False)
        kept = self.results.get(self.lid)
        row = kept[1]["tests"][i] if kept and not kept[1]["error"] else None
        if row is None or not row["ok"]:
            self.read_pending = True
        return self.view()

    def swap(self, token, option):
        if isinstance(token, bool) or not isinstance(token, int) or not isinstance(option, str):
            return self.view("That choice is not on offer.", ok=False)
        code = tokens.swap(self.code, token, option, levels.helper_code(self.lid))
        if code is None or len(code) > MAX_SOURCE:
            return self.view("That choice is not on offer.", ok=False)
        self.set_code(code)
        return self.view("Changed to %s." % option if option else "Removed.")

    def line(self, key, option):
        code = None
        if isinstance(key, int) and not isinstance(key, bool) and isinstance(option, str):
            code = tokens.choose_block(self.code, self.level["choices"], key, option)
        if code is None:
            return self.view("That choice is not on offer.", ok=False)
        self.set_code(code)
        return self.view("Line rewritten.")

    def hint(self):
        attempt = self.attempt()
        if attempt["rung"] >= hints.TOP_RUNG[difficulty]:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "That is every hint there is for this system.", ok=False)
        attempt["rung"] = 2 if difficulty == "easy" and attempt["rung"] == 0 else attempt["rung"] + 1
        self.state["tally"]["hints"] += 1
        self.state["rungs"][self.lid] = max(attempt["rung"], self.state["rungs"].get(self.lid, 0))
        return self.view(("Nudge opened.", "Hint opened.", "Answer opened.")[attempt["rung"] - 1])

    def apply(self):
        if min(self.state["attempt"].get(self.lid, {}).get("rung", 0), hints.TOP_RUNG[difficulty]) < 3:
            return self.view("Open the answer first.", ok=False)
        self.state["tally"]["applied"] += 1
        self.set_code(self.level["fix"])
        return self.view("The repaired code is in the editor. Press Run to bring the system online.")


def tidy(lv, code):
    """Did the repair touch only the buggy lines? Compared with blank lines and trailing spaces ignored."""
    def lines(text):
        return [ln.rstrip() for ln in text.split("\n") if ln.strip()]

    return lines(code) == lines(lv["fix"])


game = Game()


def _dispatch(g, action, request):
    if action == "difficulty":
        return set_difficulty(request.get("level"))
    if action == "open":
        return g.view()
    if action == "level":
        return g.open_level(request.get("id"))
    if action == "next":
        return g.next_level()
    if action == "edit":
        return g.edit(request.get("code"))
    if action == "run":
        return g.run(request.get("code"))
    if action == "reset":
        return g.reset()
    if action == "read":
        return g.read(request.get("test"))
    if action == "swap":
        return g.swap(request.get("token"), request.get("option"))
    if action == "line":
        return g.line(request.get("key"), request.get("option"))
    if action == "hint":
        return g.hint()
    if action == "apply":
        return g.apply()
    if action == "restart":
        g.__init__()
        return g.view("Starting over.")
    return {"error": "unknown action " + repr(action)}


def set_difficulty(level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return game.view("That is not a difficulty.", ok=False)
    difficulty = level
    return game.view("")


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError, RecursionError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(game, action, request))


def get_state():
    data = states.pack(game.state)
    earned = achievements.earned(achievements.facts(game.state))
    if data and earned:
        data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
    return data


def load_state(data):
    game.__init__()
    game.state = states.unpack(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded. Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "shipCodeRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
