"""Terminal Logs -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()`
are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., "level": "easy"|"normal"|"hard"?, ...}; every reply is the whole view):
  open                  the current view
  command {text}        a command, pressed or typed: list read search unlock run send help
  rewind {n}            keep the first n steps of this run (records of what you have seen are never removed)
  hint                  open the next step of the hint for the next move (nudge, hint, answer); free
  dismiss_intro         put the first-time note away
  reset                 start over (everything)
"""

import json

import achievements
import endings
import hints
import info
import render
import scripts
import shell
from fs import DIRS, DOORS

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
FILES = shell.FILES
MAX_HISTORY = 400
SCREEN_BLOCKS = 12

# Short daemon lines. They never carry anything needed to play (the Story toggle hides them).
DAEMON = {
    "hello": "tendd: hello. it has been a while. air, water, heat. take your time.",
    "read": "tendd: that one was kept carefully.",
    "unlock": "tendd: the door is open. i will not mind it being open.",
    "run": "tendd: done. i have written it in my round.",
    "send": "tendd: sent. whatever you choose next, i will keep what you have seen.",
    "rewind": "tendd: that is all right. we can do that bit again.",
}


def _int(value, low, high, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def key_files():
    """Files something else depends on (marked with a star on Easy)."""
    out = {key for _, key in DOORS.values()} | {e["know"] for e in endings.ENDINGS.values()}
    for name in scripts.SCRIPT_IDS:
        out.update(t[1] for t in scripts.needs(name) if t[0] == "read")
    return out


KEY_FILES = key_files()


class Game:
    def __init__(self):
        self.level = "normal"
        self.history = []          # the commands of this run that changed something
        self.world = shell.World()
        self.read = []             # every file ever read, in order first read
        self.ran = []              # every script ever run
        self.endings = []          # every ending ever reached
        self.rewinds = 0
        self.hints = {}            # next-move key -> hint steps opened
        self.intro_seen = False
        self.cwd = "tmp"           # which directory the file list shows; never saved
        self.screen = []           # [{cmd, lines}] ; never saved
        self.greet()

    def greet(self):
        self.screen = [{"cmd": "", "lines": [["head", "ORRERY-7 // survey ship Anselm // battery low, holding"],
                                             ["", "Start with a file below, or type help."], ["daemon", DAEMON["hello"]]]}]

    def put(self, cmd, lines):
        self.screen = (self.screen + [{"cmd": cmd, "lines": lines}])[-SCREEN_BLOCKS:]

    # ---- commands ----------------------------------------------------------------------------------------------------------------------
    def record(self):
        for path in sorted(self.world.read):
            if path not in self.read:
                self.read.append(path)
        for name in self.world.runs:
            if name not in self.ran:
                self.ran.append(name)
        if self.world.ending and self.world.ending not in self.endings:
            self.endings.append(self.world.ending)

    def command(self, text):
        command = shell.parse(text)
        if not command:
            self.put(str(text)[:80] if isinstance(text, str) else "", [["warn", "Unknown command. Try: help"]])
            return self.view("Unknown command.", ok=False)
        ok, changed, lines = self.world.execute(command)
        verb = command.split(" ")[0]
        args = command.split(" ")[1:]
        if verb == "list" and ok:
            self.cwd = args[0]
        if verb == "read" and args and self.world.exists(args[0]):
            self.cwd = FILES[args[0]]["dir"]
            if self.world.locked(args[0]):
                lines = lines + self.where(FILES[args[0]]["door"])
        if changed:
            self.history.append(command)
            self.record()
            if verb != "read" or len(self.world.read) % 5 == 1:
                lines = lines + [["daemon", DAEMON[verb]]]
        self.put(command, lines)
        return self.view(lines[0][1] if lines else "", ok=ok)

    def where(self, door):
        key = DOORS[door][1]
        if self.level == "easy":
            return [["", "The code is in %s." % key]]
        if self.level == "normal":
            return [["", "The code is somewhere in /%s." % FILES[key]["dir"]]]
        return []

    def rewind(self, n):
        n = _int(n, 0, len(self.history))
        if n is None or n == len(self.history):
            return self.view("There is nothing to rewind there.", ok=False)
        self.world, self.history = shell.replay(self.history[:n])
        self.rewinds += 1
        self.put("", [["ok", "Rewound to step %d. What you have read is still in your index." % n], ["daemon", DAEMON["rewind"]]])
        return self.view("Rewound to step %d." % n)

    # ---- hints -------------------------------------------------------------------------------------------------------------------------
    def _hint(self):
        step = hints.next_step(self.history, self.world, set(self.read), set(self.endings))
        return hints.describe(step, self.history, self.level)

    def hint(self):
        key = self._hint()["key"]
        if self.hints.get(key, 0) >= 3:
            return self.view("That is every step of this hint.", ok=False)
        self.hints[key] = self.hints.get(key, 0) + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[self.hints[key]])

    # ---- save --------------------------------------------------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(set(self.read), self.ran, self.endings, self.rewinds, self.hints)

    def to_dict(self):
        """Only what differs from a fresh game is written. A fresh game saves as {}."""
        data = {}
        for key, value in (("history", self.history), ("read", self.read), ("ran", self.ran), ("endings", self.endings)):
            if value:
                data[key] = list(value)
        if self.rewinds:
            data["rewinds"] = self.rewinds
        if self.hints:
            data["hints"] = dict(self.hints)
        if self.intro_seen:
            data["intro_seen"] = True
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # for the hub's dashboard; never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad part is skipped, never a crash."""
        data = data if isinstance(data, dict) else {}
        level = self.level
        self.__init__()
        self.level = level

        def listed(key):
            value = data.get(key)
            return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

        self.world, self.history = shell.replay(listed("history")[:MAX_HISTORY])
        self.read = list(dict.fromkeys(p for p in listed("read") if p in FILES))
        self.ran = list(dict.fromkeys(s for s in listed("ran") if s in scripts.SCRIPTS))
        self.endings = list(dict.fromkeys(e for e in listed("endings") if e in endings.ENDINGS))
        self.record()
        self.rewinds = _int(data.get("rewinds"), 0, 10 ** 6, 0)
        table = data.get("hints")
        if isinstance(table, dict):
            self.hints = {k: v for k, v in list(table.items())[:500] if isinstance(k, str) and len(k) < 80 and _int(v, 1, 3)}
        self.intro_seen = data.get("intro_seen") is True
        if self.history:
            self.put("", [["ok", "Session restored: %d steps." % len(self.history)]])

    # ---- the view ----------------------------------------------------------------------------------------------------------------------
    def _files(self, folder):
        rows = []
        for path in self.world.files_in(folder):
            locked = self.world.locked(path)
            rows.append({"path": path, "name": FILES[path]["name"],
                         "state": "locked" if locked else "read" if path in self.world.read else "new",
                         "star": self.level == "easy" and path in KEY_FILES and path not in self.world.read})
        return rows

    def _scripts(self):
        out = []
        for name in scripts.SCRIPT_IDS:
            if scripts.script_file(name) not in self.world.read:
                continue
            spec = scripts.SCRIPTS[name]
            choices = [{"id": c, "label": v[0]} for c, v in (spec["choices"] or {}).items()] or [{"id": "", "label": "Run it"}]
            out.append({"id": name, "label": spec["label"], "choices": choices, "ran": name in self.world.runs,
                        "choice": self.world.runs.get(name, ""), "ready": self.world.can_run(name),
                        "needs": [shell.need_words(t) for t in self.world.missing(spec["needs"])]})
        return out

    def _index(self):
        read = set(self.read)
        out = []
        for folder, name in DIRS:
            files = [{"path": p if (self.world.exists(p) or p in read) else "", "read": p in read} for p, r in FILES.items() if r["dir"] == folder]
            out.append({"dir": folder, "name": name, "files": files, "done": sum(1 for f in files if f["read"]), "total": len(files)})
        return out

    def view(self, message="", ok=True):
        world, facts = self.world, self.facts()
        index = self._index()
        hint = self._hint()
        rung = self.hints.get(hint["key"], 0)
        ending = None
        if world.ending:
            spec = endings.ENDINGS[world.ending]
            ending = {"id": world.ending, "title": spec["title"], "text": list(spec["text"]), "echoes": endings.echoes(world.runs)}
        return {
            "ok": ok, "message": message, "level": self.level, "intro": not self.intro_seen and not self.history, "cwd": self.cwd,
            "screen": self.screen, "history": list(self.history),
            "dirs": [{"id": d, "name": n, "total": len(world.files_in(d)), "new": sum(1 for p in world.files_in(d) if world.readable(p) and p not in world.read)}
                     for d, n in DIRS],
            "files": self._files(self.cwd),
            "doors": [{"id": d, "name": DOORS[d][0], "open": d in world.doors, "have": world.can_unlock(d),
                       "where": "" if self.level == "hard" else DOORS[d][1] if self.level == "easy" else "/" + FILES[DOORS[d][1]]["dir"]} for d in DOORS],
            "scripts": self._scripts(),
            "sends": [{"id": e, "title": endings.ENDINGS[e]["title"], "ready": world.can_send(e),
                       "needs": [shell.need_words(t) for t in world.missing(endings.ENDINGS[e]["needs"])]} for e in world.known_endings()],
            "words": world.words(), "moves": world.moves(), "ending": ending,
            "book": [{"id": e, "title": endings.ENDINGS[e]["title"], "text": list(endings.ENDINGS[e]["text"]), "seen": e in self.endings}
                     for e in endings.ENDING_IDS],
            "index": index,
            "totals": {"read": len(self.read), "files": len(FILES), "ran": len(self.ran), "scripts": len(scripts.SCRIPTS),
                       "forks": facts["forks"], "forks_total": len(scripts.FORK_IDS), "endings": len(self.endings), "endings_total": len(endings.ENDINGS),
                       "percent": int(100 * len(self.read) / len(FILES))},
            "map": render.ship_svg({d["dir"]: (d["done"], d["total"]) for d in index}),
            "hint": {"rung": rung, "nudge": hint["nudge"] if rung >= 1 else "", "hint": hint["hint"] if rung >= 2 else "",
                     "answer": hint["answer"] if rung >= 3 else "", "command": hint["command"] if rung >= 3 else "",
                     "rewind": hint["rewind"] if rung >= 3 else None},
            "goals": achievements.next_goals(facts), "achievements": achievements.view(facts),
            "achievements_summary": "%d of %d achievements earned" % (len(achievements.earned(facts)), len(achievements.IDS)),
            "info": info.view(),
        }


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.level
        g.__init__()
        g.level = level
        return g.view("Starting over.")
    if action == "command":
        return g.command(request.get("text"))
    if action == "rewind":
        return g.rewind(request.get("n"))
    if action == "hint":
        return g.hint()
    if action == "dismiss_intro":
        g.intro_seen = True
        return g.view("")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    if request.get("level") in LEVELS:
        game.level = request["level"]
    return json.dumps(_dispatch(game, action, request))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "terminalLogsRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
