"""The builder's workshop puzzles (planning/workshop-plan.md): everything the six games share, with no DOM.

A game supplies one rules module and calls `Workshop(rules)`. The page only ever sends JSON to `handle` and draws the JSON that comes back;
`get_state()` / `load()` are the shared save widget's contract. Nothing here reads a clock or a random source.

What a rules module provides:
  CHAPTERS      [{"title", "blurb", "levels": [level, ...]}]; a level is a dict with at least "id", "name", "reward"
  THING, THINGS the word for one level and several ("frame", "frames")
  REWARD_TITLE  the name of the collection panel ("Building types")
  ABOUT         {"framing": str, "how": [str], "pledge": [str]}
  LABELS        {achievement id: label}
  start(level)                    a fresh board as a JSON-safe dict
  move(level, work, request)      (new work, message), or (None, why not); never changes `work` in place
  solved(level, work)             True when the board meets every rule
  clean(level, data)              a saved board checked field by field, or None
  board(level, work, marks)       what the page draws; `marks` is from hint() once the second step is open
  status(level, work)             one line about the board as it is
  hint(level, work)               {"nudge", "hint", "answer": str, "marks": {...}}
  answer(level, work)             a solved board
  Optional, for games with a best possible result: score(level, work) (lower is better), par(level), BEST_WORDS ("with the fewest logs"),
  score_words(level, work) (how this board does against the best).
  Optional: EXTRA = [(id, description, need, fn(workshop) -> have)] for a game's own achievements (label in LABELS).

Actions (every reply is the whole view): open, level {id}, move {...}, undo, clear, hint, show, next, difficulty {level}, reset.
"""

import copy
import json

SCHEMA = 1
HISTORY_CAP = 200
MAX_COUNT = 10 ** 9
RUNGS = 3
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _ids(data, known):
    out = []
    for item in data if isinstance(data, list) else []:
        if isinstance(item, str) and item in known and item not in out:
            out.append(item)
    return out


class Workshop:
    def __init__(self, rules):
        self.rules = rules
        self.chapters = rules.CHAPTERS
        self.levels = [level for c in self.chapters for level in c["levels"]]
        self.by_id = {level["id"]: level for level in self.levels}
        self.chapter_of = {level["id"]: i for i, c in enumerate(self.chapters) for level in c["levels"]}
        self.difficulty = "normal"      # the page's per-browser choice; never saved
        self.has_best = hasattr(rules, "par")
        self.reset()

    def reset(self):
        self.current = self.levels[0]["id"]
        self.work = {}                  # level id -> the board as it was left
        self.history = {}               # level id -> earlier boards, for Undo (this visit only)
        self.solved_ids = []
        self.best_ids = []              # solved with the best possible result
        self.unaided = []               # solved before any suggestion was opened
        self.rungs = {}                 # level id -> suggestion steps opened
        self.full_hint = False
        self.moves = 0

    # ---- the board ------------------------------------------------------------------------------------------------------
    @property
    def level(self):
        return self.by_id[self.current]

    def work_of(self, level_id):
        kept = self.work.get(level_id)
        return copy.deepcopy(kept) if kept is not None else self.rules.start(self.by_id[level_id])

    def is_solved_now(self):
        return bool(self.rules.solved(self.level, self.work_of(self.current)))

    def _keep(self, work):
        """Store a new board, remembering the one before it, and record a solve."""
        before = self.work_of(self.current)
        stack = self.history.setdefault(self.current, [])
        stack.append(before)
        del stack[:-HISTORY_CAP]
        self.work[self.current] = work
        self.moves += 1
        return self._record(work)

    def _record(self, work):
        level, lid = self.level, self.current
        if not self.rules.solved(level, work):
            return ""
        words = []
        if lid not in self.solved_ids:
            self.solved_ids.append(lid)
            if not self.rungs.get(lid):
                self.unaided.append(lid)
            words.append("Solved. %s: %s." % (self.rules.REWARD_TITLE_ONE, level["reward"]))
        else:
            words.append("Solved.")
        if self.has_best and self.rules.score(level, work) <= self.rules.par(level):
            if lid not in self.best_ids:
                self.best_ids.append(lid)
                words.append("And %s." % self.rules.BEST_WORDS)
        return " ".join(words)

    # ---- actions --------------------------------------------------------------------------------------------------------
    def move(self, request):
        new, message = self.rules.move(self.level, self.work_of(self.current), request)
        if new is None:
            return self.view(message, ok=False)
        done = self._keep(new)
        return self.view((message + " " + done).strip(), solved_now=bool(done))

    def undo(self):
        stack = self.history.get(self.current)
        if not stack:
            return self.view("There is nothing to undo here.", ok=False)
        self.work[self.current] = stack.pop()
        return self.view("Undone.")

    def clear(self):
        if self.work_of(self.current) == self.rules.start(self.level):
            return self.view("The board is already clear.", ok=False)
        self._keep(self.rules.start(self.level))
        return self.view("Cleared. Undo brings it back.")

    def hint(self):
        lid = self.current
        rung = self.rungs.get(lid, 0)
        top = TOP_RUNG[self.difficulty]
        if rung >= top:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if self.difficulty == "hard"
                             else "Every suggestion for this one is already open.", ok=False)
        rung = 2 if self.difficulty == "easy" and rung == 0 else rung + 1
        self.rungs[lid] = rung
        if rung >= RUNGS:
            self.full_hint = True
        return self.view(["Nudge opened.", "Hint opened.", "Answer opened."][rung - 1])

    def show(self):
        if min(self.rungs.get(self.current, 0), TOP_RUNG[self.difficulty]) < RUNGS:
            return self.view("Open the answer step first.", ok=False)
        done = self._keep(self.rules.answer(self.level, self.work_of(self.current)))
        return self.view(("The answer is on the board. " + done).strip(), solved_now=bool(done))

    def open_level(self, level_id):
        if not isinstance(level_id, str) or level_id not in self.by_id:
            return self.view("There is no such %s." % self.rules.THING, ok=False)
        self.current = level_id
        return self.view("%s." % self.level["name"])

    def next(self):
        ids = [level["id"] for level in self.levels]
        at = ids.index(self.current)
        after = ids[at + 1:] + ids[:at]
        waiting = [i for i in after if i not in self.solved_ids]
        return self.open_level(waiting[0] if waiting else (after[0] if after else self.current))

    def set_difficulty(self, level):
        if level not in TOP_RUNG:
            return self.view("That is not a difficulty.", ok=False)
        self.difficulty = level
        return self.view("")

    def dispatch(self, request):
        action = request.get("action")
        if action == "open":
            return self.view()
        if action == "level":
            return self.open_level(request.get("id"))
        if action == "move":
            return self.move(request)
        if action == "undo":
            return self.undo()
        if action == "clear":
            return self.clear()
        if action == "hint":
            return self.hint()
        if action == "show":
            return self.show()
        if action == "next":
            return self.next()
        if action == "difficulty":
            return self.set_difficulty(request.get("level"))
        if action == "reset":
            self.reset()
            return self.view("A fresh workshop. Every %s is waiting again." % self.rules.THING)
        return {"error": "unknown action " + repr(action)}

    def handle(self, request_json):
        try:
            request = json.loads(request_json)
            request.get("action")
        except (ValueError, TypeError, AttributeError):
            return json.dumps({"error": "bad request"})
        return json.dumps(self.dispatch(request))

    # ---- achievements ---------------------------------------------------------------------------------------------------
    def achievement_table(self):
        """(id, label, description, need, have) for every achievement, in manifest order."""
        r = self.rules
        total = len(self.levels)
        solved = set(self.solved_ids)
        size = len(self.chapters[0]["levels"])
        chapter = max(min(size, sum(1 for level in c["levels"] if level["id"] in solved)) for c in self.chapters)
        rows = [
            ("first_solve", "Solve your first %s." % r.THING, 1, len(solved)),
            ("five_solves", "Solve 5 %s." % r.THINGS, 5, len(solved)),
            ("one_chapter", "Solve every %s in one chapter." % r.THING, size, chapter),
            ("half_way", "Solve %d %s." % ((total + 1) // 2, r.THINGS), (total + 1) // 2, len(solved)),
            ("all_solved", "Solve all %d %s." % (total, r.THINGS), total, len(solved)),
            ("own_hands", "Solve 5 %s without opening a suggestion." % r.THINGS, 5, len(self.unaided)),
            ("second_opinion", "Open all three suggestion steps on one %s." % r.THING, 1, 1 if self.full_hint else 0),
        ]
        if self.has_best:
            rows += [
                ("best_one", "Solve one %s %s." % (r.THING, r.BEST_WORDS), 1, len(self.best_ids)),
                ("best_ten", "Solve 10 %s %s." % (r.THINGS, r.BEST_WORDS), 10, len(self.best_ids)),
                ("best_all", "Solve every %s %s." % (r.THING, r.BEST_WORDS), total, len(self.best_ids)),
            ]
        rows += [(i, description, need, fn(self)) for i, description, need, fn in getattr(r, "EXTRA", ())]
        return [(i, r.LABELS[i], description, need, min(have, need)) for i, description, need, have in rows]

    def achievements(self):
        return [{"id": i, "label": label, "description": d, "need": need, "have": have, "earned": have >= need}
                for i, label, d, need, have in self.achievement_table()]

    def manifest(self, slug):
        return {"game": slug, "achievements": [{"id": a["id"], "label": a["label"], "description": a["description"]} for a in self.achievements()]}

    def upgrades(self):
        """Everything earned here, in level order: what the dream game's workshop will read."""
        solved = set(self.solved_ids)
        return [level["reward"] for level in self.levels if level["id"] in solved]

    # ---- the view -------------------------------------------------------------------------------------------------------
    def hint_box(self, work):
        level, lid = self.level, self.current
        top = TOP_RUNG[self.difficulty]
        rung = min(self.rungs.get(lid, 0), top)
        solved = self.rules.solved(level, work)
        out = {"rung": rung, "max": top, "can_ask": rung < top and not solved, "shown": rung > 0 and not solved,
               "nudge": "", "hint": "", "answer": "", "marks": {}}
        if rung and not solved:
            words = self.rules.hint(level, work)
            out["nudge"] = words["nudge"]
            if rung >= 2:
                out["hint"] = words["hint"]
                out["marks"] = words.get("marks", {})
            if rung >= RUNGS:
                out["answer"] = words["answer"]
        return out

    def view(self, message="", ok=True, solved_now=False):
        r, level, lid = self.rules, self.level, self.current
        work = self.work_of(lid)
        box = self.hint_box(work)
        solved, best = set(self.solved_ids), set(self.best_ids)
        chapters = [{"title": c["title"], "blurb": c["blurb"],
                     "levels": [{"id": lv["id"], "name": lv["name"], "number": self._number(lv["id"]), "solved": lv["id"] in solved,
                                 "best": lv["id"] in best, "current": lv["id"] == lid} for lv in c["levels"]]}
                    for c in self.chapters]
        achievements = self.achievements()
        earned = [a for a in achievements if a["earned"]]
        done = r.solved(level, work)
        return {
            "ok": ok, "message": message, "solved_now": solved_now, "difficulty": self.difficulty,
            "level": {"id": lid, "name": level["name"], "number": self._number(lid), "total": len(self.levels),
                      "chapter": self.chapter_of[lid], "note": level.get("note", ""), "reward": level["reward"],
                      "solved": lid in solved, "done_now": done},
            "board": r.board(level, work, box["marks"]),
            "status": r.status(level, work),
            "best": self._best_line(level, work) if self.has_best else "",
            "hint": box,
            "can_undo": bool(self.history.get(lid)),
            "chapters": chapters,
            "totals": {"solved": len(solved), "total": len(self.levels), "best": len(best), "has_best": self.has_best, "moves": self.moves},
            "rewards": {"title": r.REWARD_TITLE, "items": [{"id": lv["id"], "name": lv["reward"], "got": lv["id"] in solved} for lv in self.levels]},
            "achievements": achievements,
            "achievements_summary": "%d of %d achievements earned" % (len(earned), len(achievements)),
            "goals": [a for a in achievements if not a["earned"]][:3],
            "about": r.ABOUT,
        }

    def _number(self, level_id):
        return next(i for i, level in enumerate(self.levels, 1) if level["id"] == level_id)

    def _best_line(self, level, work):
        line = self.rules.score_words(level, work)
        if level["id"] in self.best_ids:
            line += " Best result already recorded."
        return line

    # ---- saving ---------------------------------------------------------------------------------------------------------
    def get_state(self):
        out = {}
        if self.current != self.levels[0]["id"]:
            out["current"] = self.current
        work = {lid: w for lid, w in self.work.items() if w != self.rules.start(self.by_id[lid])}
        if work:
            out["work"] = copy.deepcopy(work)
        for key, value in (("solved", self.solved_ids), ("best", self.best_ids), ("unaided", self.unaided)):
            if value:
                out[key] = list(value)
        if self.rungs:
            out["rungs"] = dict(self.rungs)
        if self.full_hint:
            out["full_hint"] = True
        if self.moves:
            out["moves"] = self.moves
        earned = [a["id"] for a in self.achievements() if a["earned"]]
        if earned:
            out["achievements_earned"] = earned       # written for the hub, never read back
        if out:
            out["schema"] = SCHEMA
        return out

    def load(self, data):
        """Replace the whole state with a saved one; anything that does not fit is left at its default."""
        if not isinstance(data, dict):
            return False
        self.reset()
        current = data.get("current")
        if isinstance(current, str) and current in self.by_id:
            self.current = current
        saved = data.get("work")
        for lid, raw in (saved.items() if isinstance(saved, dict) else ()):
            if lid in self.by_id:
                work = self.rules.clean(self.by_id[lid], raw)
                if work is not None:
                    self.work[lid] = work
        self.solved_ids = _ids(data.get("solved"), self.by_id)
        self.best_ids = [i for i in _ids(data.get("best"), self.by_id) if i in self.solved_ids] if self.has_best else []
        self.unaided = [i for i in _ids(data.get("unaided"), self.by_id) if i in self.solved_ids]
        rungs = data.get("rungs")
        for lid, raw in (rungs.items() if isinstance(rungs, dict) else ()):
            if lid in self.by_id and whole(raw, 1, RUNGS) is not None:
                self.rungs[lid] = raw
        self.full_hint = data.get("full_hint") is True
        self.moves = whole(data.get("moves"), default=0)
        return True


def refresh_page():
    """Ask the page to redraw after the save widget calls load_state directly. Under plain CPython there is no page."""
    try:
        import js
        refresh = getattr(js.window, "workshopRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
