"""Loadout Lab -- the engine's single entry point.

The view (app*.js) never works out a number of its own: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                      the current view
  challenge {id}            open a challenge (its chapter must be open)
  step {by}                 the challenge before or after (-1 or 1), among the open ones
  next                      the next open challenge not yet passed
  fit {slot, part}          put part 0 to 5 in slot 0 to 3 (core, drive, frame, tool); part -1 empties the slot
  clear                     empty the bench
  run                       run the build: file a new pass, stamp a Broken build, or say what was missed
  hint                      open the next rung of this challenge's hint ladder (nudge, one part, a whole build); free
  clue                      the clue about this bench's Broken build; free
  build                     fit the answer build (after the answer rung is open)
  load {code}               fit a passing build already filed for this challenge
  difficulty {level}        easy, normal or hard: how much is shown before a run; never the rules
  reset                     start over (everything)
"""

import json

import achievements
import calc
import challenges
import hints
import parts
import quill
import view as views
from parts import EMPTY, SLOTS

SCHEMA = 1
LEVELS = ("easy", "normal", "hard")
MAX_NUMBER = 10 ** 9
BLANK = EMPTY * len(SLOTS)


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def listed(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


class Game:
    def __init__(self):
        self.current = challenges.ORDER[0]
        self.bench = {}                  # challenge id -> the four slots, for example "01-3"
        self.found = {}                  # challenge id -> passing build codes, in the order filed
        self.broken = set()              # challenge ids with a Broken stamp
        self.used = set()                # part ids that have been run
        self.rungs = {}                  # challenge id -> hint rungs open
        self.clues = set()               # challenge ids whose Broken clue is open
        self.tally = {"runs": 0, "swaps": 0, "pairs": 0}
        self.difficulty = "normal"       # the page tells the engine; never saved
        self.ran = None                  # (challenge id, code) of the last run, so Hard can show its numbers; never saved

    # ---- the challenge -----------------------------------------------------------------------------------------------
    @property
    def data(self):
        return challenges.BY_ID[self.current]

    def code(self):
        return self.bench.get(self.current, BLANK)

    def set_code(self, code):
        if code == BLANK:
            self.bench.pop(self.current, None)
        else:
            self.bench[self.current] = code

    def passed_in(self, chapter):
        return sum(1 for c in challenges.CHAPTERS[chapter]["challenges"] if self.found.get(c["id"]))

    def open_chapter(self, chapter):
        return chapter == 0 or self.passed_in(chapter - 1) >= challenges.OPEN_AT

    def open_ids(self):
        return [i for i in challenges.ORDER if self.open_chapter(challenges.CHAPTER_OF[i]) or self.found.get(i)]

    def need(self, chapter):
        return "Opens when %d challenges of %s are passed (%d so far)." % (
            challenges.OPEN_AT, challenges.CHAPTERS[chapter - 1]["name"], self.passed_in(chapter - 1))

    def view(self, message="", ok=True, remark=""):
        return views.build(self, message, ok, remark)

    def enter(self, cid):
        self.current = cid
        n = len(self.found.get(cid, ()))
        return self.view("%s. %s" % (self.data["name"], "%d of %d passing builds filed." % (n, self.data["passes"]) if n else "Not passed yet."))

    # ---- the bench ---------------------------------------------------------------------------------------------------
    def fit(self, slot, part):
        if slot is None or part is None:
            return self.view("There is no such part.", ok=False)
        code = self.code()
        ch = EMPTY if part < 0 else str(part)
        if code[slot] == ch:
            return self.view("That is already how the bench stands.", ok=False)
        self.set_code(code[:slot] + ch + code[slot + 1:])
        self.tally["swaps"] += 1
        name = parts.SLOT_NAMES[SLOTS[slot]]
        if part < 0:
            return self.view("%s slot emptied." % name)
        return self.view("%s fitted as %s." % (parts.PARTS[SLOTS[slot]][part]["name"], name))

    def put(self, code, message):
        changed = sum(1 for a, b in zip(self.code(), code) if a != b)
        self.tally["swaps"] += changed
        self.set_code(code)
        return self.view(message)

    def load_build(self, code):
        if code not in self.found.get(self.current, ()):
            return self.view("That build is not in this challenge's pages of the Build Book.", ok=False)
        return self.put(code, "%s are back on the bench." % parts.build_name(code))

    def run(self):
        code, data = self.code(), self.data
        if not parts.valid_code(code):
            return self.view("Fill all four slots first.", ok=False)
        self.ran = (self.current, code)
        self.tally["runs"] += 1
        self.used.update(p["id"] for p in parts.parts_of(code))
        self.tally["pairs"] = min(self.tally["pairs"] + len(calc.pairs_in(code)), MAX_NUMBER)
        stats = calc.table(data["rig"])[code]
        out, kind = [], "fail"
        if calc.meets(stats, data["req"]):
            was_open = [self.open_chapter(i) for i in range(len(challenges.CHAPTERS))]
            filed = self.found.setdefault(self.current, [])
            if code in filed:
                out.append("Pass. This build is already in the Build Book.")
                kind = "again"
            else:
                filed.append(code)
                kind = "pass"
                out.append("Pass! New build filed: %d of %d." % (len(filed), data["passes"]))
                if len(filed) == data["passes"]:
                    out.append("That is every passing build of this challenge.")
            for i, chapter in enumerate(challenges.CHAPTERS):
                if self.open_chapter(i) and not was_open[i]:
                    out.append("A new shelf is open: %s." % chapter["name"])
        else:
            missed = [r for r in data["req"] if not calc.meets(stats, (r,))]
            out.append("Not yet: %s." % listed(["%s is %d (needs %s %d)" % (parts.STAT_NAMES[s], stats[s], calc.OP_WORDS[op], n)
                                                for s, op, n in missed]))
        if code == data["broken"]:
            kind = "broken"
            if self.current in self.broken:
                out.append("The Broken build again. It is already stamped.")
            else:
                self.broken.add(self.current)
                out.append("BROKEN! %s %d, the most this bench allows. Broken stamp filed." % (parts.STAT_NAMES[data["head"]], stats[data["head"]]))
        return self.view(" ".join(out), remark=quill.say(kind, code))

    # ---- hints -------------------------------------------------------------------------------------------------------
    def hint(self):
        rung = self.rungs.get(self.current, 0)
        if rung >= 3:
            return self.view("That is every suggestion there is for this challenge.", ok=False)
        self.rungs[self.current] = rung + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer opened."}[rung + 1])

    def clue(self):
        self.clues.add(self.current)
        return self.view("Clue opened.")

    def build_answer(self):
        if self.rungs.get(self.current, 0) < 3:
            return self.view("Open the answer first.", ok=False)
        return self.put(hints.answer(self.data), "The answer build is on the bench. Press Run to file it.")

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != challenges.ORDER[0]:
            data["current"] = self.current
        if self.bench:
            data["bench"] = dict(self.bench)
        if self.found:
            data["found"] = {k: list(v) for k, v in self.found.items()}
        if self.broken:
            data["broken"] = sorted(self.broken)
        if self.used:
            data["used"] = sorted(self.used)
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        if self.clues:
            data["clues"] = sorted(self.clues)
        if any(self.tally.values()):
            data["tally"] = dict(self.tally)
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. A filed build is run again, not trusted."""
        data = data if isinstance(data, dict) else {}
        level = self.difficulty
        self.__init__()
        self.difficulty = level

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def names(key, known):
            value = data.get(key)
            return {v for v in value if isinstance(v, str) and v in known} if isinstance(value, list) else set()

        for cid, codes in table("found").items():
            if cid not in challenges.BY_ID or not isinstance(codes, list):
                continue
            item = challenges.BY_ID[cid]
            good = []
            for code in codes:
                if parts.valid_code(code) and code not in good and calc.meets(calc.table(item["rig"])[code], item["req"]):
                    good.append(code)
            if good:
                self.found[cid] = good
        for cid, code in table("bench").items():
            if cid in challenges.BY_ID and parts.valid_code(code, partial=True) and code != BLANK:
                self.bench[cid] = code
        self.broken = names("broken", challenges.BY_ID)
        self.used = names("used", parts.BY_PART_ID)
        self.clues = names("clues", challenges.BY_ID)
        for cid, n in table("rungs").items():
            if cid in challenges.BY_ID and _int(n, 1, 3):
                self.rungs[cid] = n
        for key in self.tally:
            self.tally[key] = _int(table("tally").get(key), 0, default=0)
        current = data.get("current")
        if isinstance(current, str) and current in self.open_ids():
            self.current = current

    def facts(self):
        return achievements.facts(self.found, self.broken, self.used, self.tally["pairs"])


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.difficulty
        g.__init__()
        g.difficulty = level
        return g.view("Starting over.")
    if action == "challenge":
        cid = request.get("id")
        if not isinstance(cid, str) or cid not in challenges.BY_ID:
            return g.view("There is no such challenge.", ok=False)
        if cid not in g.open_ids():
            return g.view(g.need(challenges.CHAPTER_OF[cid]), ok=False)
        return g.enter(cid)
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        ids = g.open_ids()
        if not by or g.current not in ids:
            return g.view("There is no such challenge.", ok=False)
        return g.enter(ids[(ids.index(g.current) + by) % len(ids)])
    if action == "next":
        at = challenges.ORDER.index(g.current) + 1
        ids = set(g.open_ids())
        waiting = [i for i in challenges.ORDER[at:] + challenges.ORDER[:at] if i in ids and not g.found.get(i)]
        if not waiting:
            return g.view("Every challenge is passed. The Build Book and the Broken stamps are still open.", ok=False)
        return g.enter(waiting[0])
    if action == "fit":
        return g.fit(_int(request.get("slot"), 0, len(SLOTS) - 1), _int(request.get("part"), -1, parts.PER_SLOT - 1))
    if action == "clear":
        if g.code() == BLANK:
            return g.view("The bench is empty already.", ok=False)
        g.set_code(BLANK)
        return g.view("Bench cleared.")
    if action == "run":
        return g.run()
    if action == "hint":
        return g.hint()
    if action == "clue":
        return g.clue()
    if action == "build":
        return g.build_answer()
    if action == "load":
        return g.load_build(request.get("code"))
    if action == "difficulty":
        level = request.get("level")
        if level in LEVELS:
            g.difficulty = level
        return g.view()
    return {"error": "unknown action"}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action") if isinstance(request, dict) else None
        return json.dumps(_dispatch(game, action, request))
    except (ValueError, TypeError) as error:
        return json.dumps({"error": str(error)})


def get_state():
    return game.to_dict()


def load_state(data):
    """The save widget hands over a plain dict (or a Pyodide proxy of one)."""
    if hasattr(data, "to_py"):
        data = data.to_py()
    game.load(data)
    try:
        from js import window                      # in the browser only: redraw after a loaded save
        if hasattr(window, "loadoutLabRefresh"):
            window.loadoutLabRefresh()
    except ImportError:
        pass
