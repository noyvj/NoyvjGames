"""Saboteur Puzzle -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` / `load_state()` are
the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., "level": "easy"|"normal"|"hard"?, ...}; every reply is the whole view):
  open                              the current view
  case {id}                         put a case on the desk (all 40 are open from the start)
  step {by} / next                  the case before or after (-1 or 1) / the next case not yet closed
  mark_statement {i, value}         "T", "F" or "" (unsure)
  mark_crew {p, value}              "H" honest, "L" could lie, "S" saboteur, or ""
  mark_cell {p, s, r, value}        scratch grid: 1 was there, -1 was not, 0 blank
  clear_marks                       empty the notebook for this case
  name {who: [person, ...]}         name the saboteur (one person per failure)
  reopen                            start this case afresh (the best seal is kept)
  hint                              open the next step of this case's hint ladder (nudge, conflict, answer); free
  check {on}                        turn the contradiction check on or off
  dismiss_intro                     put the first-time note away
  practice / code {code}            a new Endless case / the case for a typed code
  reset                             start over (everything)
"""

import json

import achievements
import cases
import crewfiles
import gen
import hints
import info
import notebook
import render
import rules
import solver
import statements
from crew import CREW, FAILURES, ROOMS, SHIFT_NAMES

SCHEMA = 1
MAX_ENDLESS = 120
MAX_NUMBER = 10 ** 6
LEVELS = ("easy", "normal", "hard")
SEALS = {3: "Clean", 2: "Steady", 1: "Rough"}
_CASE_CACHE = {}


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def valid_id(case_id):
    if not isinstance(case_id, str):
        return False
    if case_id.startswith("e:"):
        return gen.normal_code(case_id[2:]) == case_id[2:]
    return case_id in cases.BY_ID


def case_of(case_id):
    """(data, solver.Case) for a valid id; both are remembered."""
    found = _CASE_CACHE.get(case_id)
    if found is None:
        if len(_CASE_CACHE) > 80:
            _CASE_CACHE.clear()
        data = gen.endless(case_id[2:]) if case_id.startswith("e:") else cases.BY_ID[case_id]
        found = _CASE_CACHE[case_id] = (data, solver.Case(data))
    return found


def seal_for(tries, level, rung):
    """The seal (3 Clean, 2 Steady, 1 Rough) for closing a case on try number `tries` with hint step `rung` open."""
    if level == "easy":
        return 3 if tries <= 2 else 2 if tries == 3 else 1
    if level == "hard":
        return 3 if tries == 1 and rung < 2 else 2 if tries <= 2 else 1
    return 3 if tries == 1 else 2 if tries == 2 else 1


def blank_attempt():
    return {"marks": notebook.empty(), "tries": 0, "solved": 0, "rung": 0, "checked": False, "wrong": []}


class Game:
    def __init__(self):
        self.level = "normal"            # set by each request from the shared difficulty choice; never saved
        self.current = cases.ORDER[0]
        self.attempts = {}               # case id -> the notebook and tries for the attempt in progress
        self.best = {}                   # authored id -> seal
        self.order = []                  # authored ids in the order first closed
        self.endless = {}                # seed code -> seal
        self.asked = {}                  # case id -> most hint steps ever opened
        self.nochecks = set()
        self.jokers = set()
        self.extra_beats = set()         # crew file beats from Endless cases
        self.next_code = 1
        self.check_on = True
        self.intro_seen = False

    # ---- the desk -------------------------------------------------------------------------------------------------------
    def attempt(self, create=False):
        found = self.attempts.get(self.current)
        if found is None:
            found = blank_attempt()
            if create:
                self.attempts[self.current] = found
        return found

    def put(self, case_id):
        self.current = case_id
        return self.view("%s is on the desk." % self.title())

    def title(self):
        if self.current.startswith("e:"):
            return "Endless case " + self.current[2:].split("-")[1]
        return cases.title(self.current)

    def mark(self, kind, key, value):
        attempt = self.attempt(True)
        if attempt["solved"]:
            return self.view("This case is closed. Reopen it to mark again.", ok=False)
        store = attempt["marks"][kind]
        if value:
            store[key] = value
        else:
            store.pop(key, None)
        attempt["wrong"] = []
        if self.check_on:
            attempt["checked"] = True
        return self.view("")

    def name(self, who):
        data, case = case_of(self.current)
        attempt = self.attempt(True)
        if attempt["solved"]:
            return self.view("This case is already closed.", ok=False)
        n = len(data["crew"])
        if (not isinstance(who, list) or len(who) != len(data["failures"]) or any(_int(p, 0, n - 1) is None for p in who)):
            return self.view("Choose a name for each failure first.", ok=False)
        if len(set(who)) != len(who):
            return self.view("The two failures had two different people behind them.", ok=False)
        choice = tuple(who)
        attempt["tries"] += 1
        if choice != tuple(data["answer"]):
            sentence, ids = hints.why_not(case, choice)
            attempt["wrong"] = list(ids)
            self._wrong = (self.current, sentence)
            return self.view(sentence + " Try again whenever you like.", ok=False)
        attempt["wrong"] = []
        return self.view(self._close(data, attempt))

    def _close(self, data, attempt):
        seal = seal_for(attempt["tries"], self.level, attempt["rung"])
        attempt["solved"] = seal
        joker = data.get("joker")
        if joker is not None and attempt["marks"]["c"].get(str(joker)) == "L":
            self.jokers.add(self.current)
        if not self.check_on and not attempt["checked"]:
            self.nochecks.add(self.current)
        if self.current.startswith("e:"):
            code = self.current[2:]
            if code not in self.endless and len(self.endless) >= MAX_ENDLESS:
                self.endless.pop(next(iter(self.endless)))
            self.endless[code] = max(seal, self.endless.get(code, 0))
            self.extra_beats |= crewfiles.beats_of(data)
        else:
            if self.current not in self.best:
                self.order.append(self.current)
            self.best[self.current] = max(seal, self.best.get(self.current, 0))
        return "Case closed. %s seal." % SEALS[seal]

    # ---- hints -----------------------------------------------------------------------------------------------------------
    def hint(self):
        attempt = self.attempt(True)
        if attempt["rung"] >= 3:
            return self.view("That is every hint there is for this case.", ok=False)
        attempt["rung"] += 1
        self.asked[self.current] = max(attempt["rung"], self.asked.get(self.current, 0))
        return self.view({1: "Nudge opened.", 2: "Conflict shown.", 3: "The chain of deductions is open."}[attempt["rung"]])

    def new_endless(self):
        code = gen.code_number(self.next_code)
        while code in self.endless and self.next_code < MAX_NUMBER:
            self.next_code += 1
            code = gen.code_number(self.next_code)
        self.next_code = min(MAX_NUMBER, self.next_code + 1)
        return self.put("e:" + code)

    # ---- save -------------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != cases.ORDER[0]:
            data["current"] = self.current
        attempts = {}
        for case_id, attempt in self.attempts.items():
            kept = {}
            marks = {k: dict(v) for k, v in attempt["marks"].items() if v}
            if marks:
                kept["marks"] = marks
            for key in ("tries", "solved", "rung"):
                if attempt[key]:
                    kept[key] = attempt[key]
            if attempt["checked"]:
                kept["checked"] = True
            if kept:
                attempts[case_id] = kept
        if attempts:
            data["attempts"] = attempts
        if self.best:
            data["best"] = dict(self.best)
            data["order"] = list(self.order)
        if self.endless:
            data["endless"] = dict(self.endless)
        if self.asked:
            data["asked"] = dict(self.asked)
        for key, value in (("nochecks", self.nochecks), ("jokers", self.jokers), ("beats", self.extra_beats)):
            if value:
                data[key] = sorted(value)
        if self.next_code != 1:
            data["next_code"] = self.next_code
        if not self.check_on:
            data["check_off"] = True
        if self.intro_seen:
            data["intro_seen"] = True
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back (load() has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad part is skipped, never a crash."""
        data = data if isinstance(data, dict) else {}
        level = self.level
        self.__init__()
        self.level = level

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        def listed(key):
            value = data.get(key)
            return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []

        if valid_id(data.get("current")):
            self.current = data["current"]
        for case_id, saved in list(table("attempts").items())[:200]:
            if valid_id(case_id) and isinstance(saved, dict):
                self.attempts[case_id] = self._load_attempt(case_id, saved)
        for case_id, seal in table("best").items():
            if case_id in cases.BY_ID and _int(seal, 1, 3):
                self.best[case_id] = seal
        order = [i for i in listed("order") if i in self.best]
        self.order = list(dict.fromkeys(order + [i for i in cases.ORDER if i in self.best]))
        for code, seal in list(table("endless").items())[-MAX_ENDLESS:]:
            if gen.normal_code(code) == code and _int(seal, 1, 3):
                self.endless[code] = seal
        for case_id, n in list(table("asked").items())[:400]:
            if valid_id(case_id) and _int(n, 1, 3):
                self.asked[case_id] = n
        self.nochecks = {i for i in listed("nochecks")[:400] if valid_id(i)}
        self.jokers = {i for i in listed("jokers")[:400] if valid_id(i)}
        self.extra_beats = {b for b in listed("beats") if crewfiles.valid(b)}
        self.next_code = _int(data.get("next_code"), 1, default=1)
        self.check_on = data.get("check_off") is not True
        self.intro_seen = data.get("intro_seen") is True

    def _load_attempt(self, case_id, saved):
        attempt = blank_attempt()
        attempt["tries"] = _int(saved.get("tries"), 0, 999, 0)
        attempt["solved"] = _int(saved.get("solved"), 0, 3, 0)
        attempt["rung"] = _int(saved.get("rung"), 0, 3, 0)
        attempt["checked"] = saved.get("checked") is True
        marks = saved.get("marks")
        if not isinstance(marks, dict) or case_id.startswith("e:") and not marks:
            return attempt
        data = case_of(case_id)[0]
        n, rooms, shifts, count = len(data["crew"]), len(data["rooms"]), data["shifts"], len(data["statements"])
        allowed = {"s": ({str(i) for i in range(count)}, ("T", "F")), "c": ({str(p) for p in range(n)}, ("H", "L", "S")),
                   "g": ({"%d.%d.%d" % (p, s, r) for p in range(n) for s in range(shifts) for r in range(rooms)}, (1, -1))}
        for kind, (keys, values) in allowed.items():
            table = marks.get(kind)
            if isinstance(table, dict):
                for key, value in table.items():
                    if key in keys and value in values:
                        attempt["marks"][kind][key] = value
        return attempt

    # ---- the view ----------------------------------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(self.best, self.nochecks, self.jokers, crewfiles.collected(self.best, self.extra_beats), len(self.endless),
                                  self.asked)

    def _check(self, data, case, attempt):
        out = {"on": self.check_on, "bad": [], "message": ""}
        if not self.check_on or attempt["solved"] or not notebook.keys(attempt["marks"]):
            return out
        bad = notebook.conflict(case, attempt["marks"])
        if not bad:
            out["message"] = "Nothing in your marks contradicts the case so far."
            return out
        if self.level == "hard":
            out["message"] = "Something in your marks cannot all be right."
            return out
        out["bad"] = bad
        out["message"] = "The outlined marks cannot all be right."
        if self.level == "easy":
            out["message"] += " They are: %s." % "; ".join(self._mark_words(data, case, attempt, key) for key in bad)
        return out

    def _mark_words(self, data, case, attempt, key):
        kind, rest = key[0], key[1:]
        if kind == "s":
            return "statement %d marked %s" % (int(rest) + 1, "True" if attempt["marks"]["s"][rest] == "T" else "False")
        if kind == "c":
            return "%s marked %s" % (hints.name(case, int(rest)), {"H": "Honest", "S": "Saboteur"}[attempt["marks"]["c"][rest]])
        p, s, r = (int(x) for x in rest.split("."))
        when = "" if data["shifts"] == 1 else " in the %s shift" % SHIFT_NAMES[data["shifts"]][s]
        return "%s %s the %s%s (scratch grid)" % (hints.name(case, p), "in" if attempt["marks"]["g"][rest] == 1 else "not in", ROOMS[data["rooms"][r]], when)

    def _case_view(self):
        data, case = case_of(self.current)
        attempt = self.attempt()
        endless = self.current.startswith("e:")
        check = self._check(data, case, attempt)
        clash = notebook.clashes(case) if self.level == "easy" else {}
        shifts = data["shifts"]
        people = [{"p": p, "id": who, "name": CREW[who]["name"], "job": CREW[who]["job"], "height": CREW[who]["height"],
                   "bust": render.bust_svg(who), "mark": attempt["marks"]["c"].get(str(p), ""), "bad": ("c%d" % p) in check["bad"]}
                  for p, who in enumerate(data["crew"])]
        said = [{"i": i, "p": speaker, "text": words, "mark": attempt["marks"]["s"].get(str(i), ""), "bad": ("s%d" % i) in check["bad"],
                 "wrong": i in attempt["wrong"], "clash": [j + 1 for j in clash.get(i, ())]}
                for i, (speaker, words) in enumerate(hints.statement_lines(case))]
        rung = attempt["rung"]
        ladder = hints.build(case, tuple(data["answer"])) if rung else {"nudge": "", "hint": "", "answer": []}
        out = {"id": self.current, "endless": endless, "code": self.current[2:] if endless else "",
               "chapter": None if endless else cases.chapter_of(self.current) + 1, "number": None if endless else int(self.current[3:]),
               "title": self.title(),
               "chapter_name": "Endless" if endless else cases.CHAPTERS[cases.chapter_of(self.current)][0],
               "chapter_intro": "A case made from its code: the same code always makes the same case." if endless
               else cases.CHAPTERS[cases.chapter_of(self.current)][1],
               "opening": "Another night aboard the Pallas. Someone has been at it again." if endless else cases.opening(self.current),
               "failures": rules.failures(data), "rules": rules.lines(data), "crew": people,
               "rooms": [ROOMS[r] for r in data["rooms"]], "shifts": shifts,
               "shift_names": list(SHIFT_NAMES[shifts]), "log": [statements.log_text(data, f) for f in data["log"]], "statements": said,
               "cells": dict(attempt["marks"]["g"]), "bad_cells": [k[1:] for k in check["bad"] if k[0] == "g"], "check": check,
               "tries": attempt["tries"], "solved": attempt["solved"], "seal": SEALS.get(attempt["solved"], ""),
               "best": SEALS.get(self.endless.get(self.current[2:], 0) if endless else self.best.get(self.current, 0), ""),
               "wrong": attempt["wrong"] and getattr(self, "_wrong", ("", ""))[0] == self.current and self._wrong[1] or "",
               "deck": render.deck_svg(data), "result": None,
               "hint": {"rung": rung, "nudge": ladder["nudge"] if rung >= 1 else "", "hint": ladder["hint"] if rung >= 2 else "",
                        "answer": ladder["answer"] if rung >= 3 else []}}
        if attempt["solved"]:
            names = [CREW[data["crew"][p]]["name"] for p in data["answer"]]
            if endless:
                why = ["%s had a small reason and has owned up to it. It stays between the two of you." % n for n in names]
                line = "Endless case closed."
            else:
                why = cases.reasons(self.current, names)
                line = cases.log_line(self.current)
            out["result"] = {"names": ["%s %s." % (n, FAILURES[data["failures"][k]][2]) for k, n in enumerate(names)], "reasons": why, "line": line}
        return out

    def _chapters(self):
        out = []
        for number, (name, intro, chapter) in enumerate(cases.CHAPTERS):
            rows = [{"id": c["id"], "number": n + 1, "title": cases.title(c["id"]), "closed": c["id"] in self.best,
                     "seal": SEALS.get(self.best.get(c["id"], 0), ""), "current": c["id"] == self.current} for n, c in enumerate(chapter)]
            out.append({"number": number + 1, "name": name, "cases": rows, "done": sum(1 for r in rows if r["closed"]), "total": len(rows)})
        return out

    def view(self, message="", ok=True):
        facts = self.facts()
        have = crewfiles.collected(self.best, self.extra_beats)
        files = crewfiles.view(have)
        clean = sum(1 for s in self.best.values() if s == 3)
        return {"ok": ok, "message": message, "case": self._case_view(), "chapters": self._chapters(), "level": self.level,
                "check_on": self.check_on, "intro": not self.intro_seen and not self.best,
                "totals": {"cleared": len(self.best), "total": cases.TOTAL, "percent": int(100 * len(self.best) / cases.TOTAL), "clean": clean,
                           "files": sum(1 for f in files if f["full"]), "files_total": len(files), "beats": len(have),
                           "beats_total": crewfiles.TOTAL_BEATS, "seeds": len(self.endless)},
                "lamps": render.lamp_svg(cases.CHAPTERS, self.best), "crew_files": files,
                "log": [{"id": i, "title": cases.title(i), "line": cases.log_line(i), "seal": SEALS[self.best[i]]} for i in self.order],
                "goals": achievements.next_goals(facts), "info": info.view(), "achievements": achievements.view(facts),
                "achievements_summary": achievements.summary(facts)}


game = Game()


def _dispatch(g, action, request):
    if action == "open":
        return g.view()
    if action == "reset":
        level = g.level
        g.__init__()
        g.level = level
        return g.view("Starting over.")
    if action == "case":
        if not valid_id(request.get("id")):
            return g.view("There is no such case.", ok=False)
        return g.put(request["id"])
    if action == "step":
        by = _int(request.get("by"), -1, 1)
        if not by:
            return g.view("There is no such case.", ok=False)
        at = cases.ORDER.index(g.current) if g.current in cases.BY_ID else (-1 if by > 0 else 0)
        return g.put(cases.ORDER[(at + by) % cases.TOTAL])
    if action == "next":
        at = cases.ORDER.index(g.current) + 1 if g.current in cases.BY_ID else 0
        waiting = [i for i in cases.ORDER[at:] + cases.ORDER[:at] if i not in g.best]
        if not waiting:
            return g.view("Every case is closed. Endless has as many more as you like.", ok=False)
        return g.put(waiting[0])
    if action in ("mark_statement", "mark_crew", "mark_cell", "name"):
        data = case_of(g.current)[0]
        n = len(data["crew"])
        if action == "name":
            return g.name(request.get("who"))
        value = request.get("value")
        if action == "mark_statement":
            i = _int(request.get("i"), 0, len(data["statements"]) - 1)
            if i is None or value not in ("T", "F", ""):
                return g.view("There is no such statement.", ok=False)
            return g.mark("s", str(i), value)
        if action == "mark_crew":
            p = _int(request.get("p"), 0, n - 1)
            if p is None or value not in ("H", "L", "S", ""):
                return g.view("There is no such person.", ok=False)
            return g.mark("c", str(p), value)
        p, s = _int(request.get("p"), 0, n - 1), _int(request.get("s"), 0, data["shifts"] - 1)
        r = _int(request.get("r"), 0, len(data["rooms"]) - 1)
        if None in (p, s, r) or _int(value, -1, 1) is None:
            return g.view("There is no such square.", ok=False)
        return g.mark("g", "%d.%d.%d" % (p, s, r), value)
    if action == "clear_marks":
        attempt = g.attempt(True)
        if attempt["solved"]:
            return g.view("This case is closed. Reopen it to mark again.", ok=False)
        attempt["marks"] = notebook.empty()
        attempt["wrong"] = []
        return g.view("The notebook is empty.")
    if action == "reopen":
        g.attempts.pop(g.current, None)
        return g.view("The case is open again. Your best seal is kept.")
    if action == "hint":
        return g.hint()
    if action == "check":
        g.check_on = request.get("on") is True
        if g.check_on and notebook.keys(g.attempt()["marks"]):
            g.attempt(True)["checked"] = True
        return g.view("Contradiction check %s." % ("on" if g.check_on else "off"))
    if action == "dismiss_intro":
        g.intro_seen = True
        return g.view("")
    if action == "practice":
        return g.new_endless()
    if action == "code":
        code = gen.normal_code(request.get("code"))
        if not code:
            return g.view("A code is five letters and digits, such as %s." % gen.code_number(1).split("-")[1], ok=False)
        return g.put("e:" + code)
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
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly and knows nothing about this game's view).
    Under plain CPython there is no page, so this is a no-op."""
    try:
        import js
        refresh = getattr(js.window, "saboteurPuzzleRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
