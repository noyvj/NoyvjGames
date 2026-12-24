"""Tern Locker -- the engine's single entry point.

The view (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. A reply carries only the half of the
puzzle the player's seat holds, never the other half and never the answer. `get_state()` / `load_state()` are the shared save widget's contract
(planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a random source.

Actions (every request is {"action": ..., "level": "easy"|"normal"|"hard"?, ...}; every reply is the whole view):
  open                              the current view
  job {id} / step {by} / next       put a job on the bench (all 36 are open) / the one before or after / the next not yet opened
  module {i}                        which module of the job you are looking at
  seat {mode, seat}                 mode "solo" (Pim holds the other half) or "pair"; seat "panel" or "manual"
  join {code, role}                 from an invite link or a typed code: that job, two-player, that seat
  practice / code {code}            a new Endless job / the job for a typed five-character code
  ask {q}                           solo only: ask Pim one question from the list
  answer {value}                    enter an answer (see each module's entry widget)
  hint                              open the next hint step for this module (nudge, hint, answer); free
  dismiss_intro                     put the first-time note away
  reset                             start over (everything)

The difficulty never changes a puzzle, so two players on different levels still see two halves of the same one. It changes only the help: Easy says how many
parts of a wrong answer are right; Hard keeps only Pim's latest reply on screen.
"""

import json
import re

import achievements
import info
import invite
import jobs
import words

SCHEMA = 1
MAX_ENDLESS = 120
MAX_NUMBER = 10 ** 6
LEVELS = ("easy", "normal", "hard")
MODES = ("solo", "pair")
BIT = {"solo": 1, "pair": 2}
_ANSWER_OK = {"lines": r"[1-6]", "dials": r"[0-7],[0-7],[0-7]", "lamps": r"[1-8]{3}", "cross": r"[UDLR]{1,16}",
              "keys": r"(%s)(,(%s)){3}" % ("|".join(words.KEY_IDS), "|".join(words.KEY_IDS))}


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Game:
    def __init__(self):
        self.level = "normal"          # set by each request from the shared difficulty choice; never saved
        self.current = jobs.ORDER[0]
        self.index = 0                 # which module of the current job
        self.mode = "solo"
        self.seat = "panel"
        self.solved = {}               # job id -> {"module index": bits (1 solo, 2 two-player)}
        self.asked = {}                # job id -> {"module index": [question ids asked of Pim]}
        self.rungs = {}                # job id -> {"module index": hint steps opened}
        self.tries = {}                # job id -> {"module index": answers entered}
        self.pim_questions = 0
        self.next_code = 1
        self.intro_seen = False

    # ---- the bench --------------------------------------------------------------------------------------------------------
    def module(self):
        return jobs.modules(self.current)[self.index]

    def kit(self):
        return jobs.KINDS[self.module()["kind"]]

    def bits(self, job_id=None, index=None):
        return self.solved.get(job_id or self.current, {}).get(str(self.index if index is None else index), 0)

    def put(self, job_id):
        self.current = job_id
        n = len(jobs.kinds_of(job_id))
        self.index = next((i for i in range(n) if not self.bits(job_id, i)), 0)
        return self.view("%s is on the bench." % jobs.title(job_id))

    def choose_seat(self, mode, seat):
        if mode not in MODES or seat not in invite.SEATS:
            return self.view("Choose a seat.", ok=False)
        self.mode, self.seat = mode, seat
        return self.view("You hold the %s. %s" % (seat, "Pim holds the other half." if mode == "solo" else "Your friend holds the other half."))

    def join(self, code, role):
        found = invite.parse(code, role)
        if not found:
            return self.view("That invite is not one this game can read. Check the job code and the seat.", ok=False)
        job_id, self.seat = found
        self.mode = "pair"
        self.put(job_id)
        return self.view("Joined %s. You hold the %s. Talk to your partner." % (jobs.title(job_id), self.seat))

    def ask(self, qid):
        if self.mode != "solo":
            return self.view("Pim only helps when you play solo.", ok=False)
        if qid not in [q[0] for q in self.kit().questions(self.module(), self.seat)]:
            return self.view("Pim does not understand that one.", ok=False)
        log = self.asked.setdefault(self.current, {}).setdefault(str(self.index), [])
        key = "%s:%s" % (self.seat, qid)
        if key in log:
            log.remove(key)                      # asking again brings the answer to the bottom; it is not a new question
        else:
            self.pim_questions = min(MAX_NUMBER, self.pim_questions + 1)
        log.append(key)
        return self.view("")

    def answer(self, value):
        module = self.module()
        if not isinstance(value, str) or not re.fullmatch(_ANSWER_OK[module["kind"]], value):
            return self.view("Fill in the whole answer first.", ok=False)
        if module["kind"] == "keys" and len(set(value.split(","))) != 4:
            return self.view("Each key is pressed once.", ok=False)
        here = str(self.index)
        tries = self.tries.setdefault(self.current, {})
        tries[here] = min(999, tries.get(here, 0) + 1)
        if value != module["answer"]:
            text = "Not quite. Check it again, together."
            if self.level == "easy" and module["kind"] != "lines":
                right, total = self.kit().parts_right(module["answer"], value)
                text = "Not quite: %d of %d %s right so far." % (right, total, "steps from the start" if module["kind"] == "cross" else "parts")
            return self.view(text, ok=False)
        first_time = not self.bits()
        before = self.current in achievements.done_jobs(self.solved)
        mods = self.solved.setdefault(self.current, {})
        mods[here] = mods.get(here, 0) | BIT[self.mode]
        if self.current.startswith("e:"):
            self._trim_endless()
        if not before and self.current in achievements.done_jobs(self.solved):
            return self.view("The door swings open. %s is finished." % jobs.title(self.current))
        return self.view("The module opens." if first_time else "Right again. The module was already open.")

    def _trim_endless(self):
        endless = [j for j in self.solved if j.startswith("e:")]
        for job_id in endless[:max(0, len(endless) - MAX_ENDLESS)]:
            for table in (self.solved, self.asked, self.rungs, self.tries):
                table.pop(job_id, None)

    def hint(self):
        mods = self.rungs.setdefault(self.current, {})
        here = str(self.index)
        if mods.get(here, 0) >= 3:
            return self.view("That is every hint there is for this module.", ok=False)
        mods[here] = mods.get(here, 0) + 1
        return self.view({1: "Nudge opened.", 2: "Hint opened.", 3: "Answer step opened."}[mods[here]])

    def next_open(self):
        done = set(achievements.done_jobs(self.solved))
        start = jobs.ORDER.index(self.current) if self.current in jobs.ORDER else -1
        for k in range(1, jobs.TOTAL + 1):
            job_id = jobs.ORDER[(start + k) % jobs.TOTAL]
            if job_id not in done:
                return self.put(job_id)
        return self.view("Every locker on the wall is open. Endless has as many more as you like.", ok=False)

    def new_endless(self):
        code = jobs.code_number(self.next_code)
        while "e:" + code in self.solved and self.next_code < MAX_NUMBER:
            self.next_code += 1
            code = jobs.code_number(self.next_code)
        self.next_code = min(MAX_NUMBER, self.next_code + 1)
        return self.put("e:" + code)

    # ---- save -------------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != jobs.ORDER[0]:
            data["current"] = self.current
        if self.index:
            data["module"] = self.index
        if self.mode != "solo":
            data["mode"] = self.mode
        if self.seat != "panel":
            data["seat"] = self.seat
        for key, table in (("solved", self.solved), ("asked", self.asked), ("rungs", self.rungs), ("tries", self.tries)):
            kept = {j: {i: list(v) if isinstance(v, list) else v for i, v in mods.items()} for j, mods in table.items() if mods}
            if kept:
                data[key] = kept
        if self.pim_questions:
            data["pim_questions"] = self.pim_questions
        if self.next_code != 1:
            data["next_code"] = self.next_code
        if self.intro_seen:
            data["intro_seen"] = True
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned       # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad part is skipped, never a crash."""
        data = data if isinstance(data, dict) else {}
        level = self.level
        self.__init__()
        self.level = level
        if jobs.valid_id(data.get("current")):
            self.current = data["current"]
        self.index = _int(data.get("module"), 0, len(jobs.kinds_of(self.current)) - 1, 0)
        self.mode = data.get("mode") if data.get("mode") in MODES else "solo"
        self.seat = data.get("seat") if data.get("seat") in invite.SEATS else "panel"
        self._load_table(data, "solved", self.solved, lambda v: _int(v, 1, 3))
        self._load_table(data, "rungs", self.rungs, lambda v: _int(v, 1, 3))
        self._load_table(data, "tries", self.tries, lambda v: _int(v, 1, 999))
        self._load_table(data, "asked", self.asked, lambda v: [q for q in v if isinstance(q, str) and len(q) < 40][:40] or None
                         if isinstance(v, list) else None)
        self.pim_questions = _int(data.get("pim_questions"), 0, default=0)
        self.next_code = _int(data.get("next_code"), 1, default=1)
        self.intro_seen = data.get("intro_seen") is True
        self._trim_endless()

    def _load_table(self, data, key, target, clean):
        table = data.get(key)
        if not isinstance(table, dict):
            return
        for job_id, mods in list(table.items())[:400]:
            if not jobs.valid_id(job_id) or not isinstance(mods, dict):
                continue
            allowed = {str(i) for i in range(len(jobs.kinds_of(job_id)))}
            kept = {i: clean(v) for i, v in mods.items() if i in allowed and clean(v) is not None}
            if kept:
                target[job_id] = kept

    # ---- the view ---------------------------------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(self.solved, self.rungs)

    def _module_view(self):
        module, kit = self.module(), self.kit()
        here = str(self.index)
        out = {"i": self.index, "kind": module["kind"], "name": kit.NAME, "solved": self.bits(), "tries": self.tries.get(self.current, {}).get(here, 0),
               "panel": kit.view_panel(module) if self.seat == "panel" else None,
               "manual": kit.view_manual(module) if self.seat == "manual" else None,
               "entry": kit.entry(module), "pim": None}
        if self.mode == "solo":
            asked = self.asked.get(self.current, {}).get(here, [])
            replies = {q[0]: q for q in kit.questions(module, self.seat)}
            log = [{"q": replies[k.split(":", 1)[1]][1], "a": replies[k.split(":", 1)[1]][2]}
                   for k in asked if k.split(":", 1)[0] == self.seat and k.split(":", 1)[1] in replies]
            out["pim"] = {"questions": [{"id": q[0], "text": q[1], "asked": "%s:%s" % (self.seat, q[0]) in asked} for q in kit.questions(module, self.seat)],
                          "log": log[-1:] if self.level == "hard" else log}
        rung = self.rungs.get(self.current, {}).get(here, 0)
        nudge, hint, steps = kit.hints(module, self.seat, self.mode == "pair")
        out["hint"] = {"rung": rung, "nudge": nudge if rung >= 1 else "", "hint": hint if rung >= 2 else "", "answer": steps if rung >= 3 else []}
        if out["solved"]:
            out["opened_with"] = kit.answer_words(module["answer"])
        return out

    def view(self, message="", ok=True):
        done = set(achievements.done_jobs(self.solved))
        pair = set(achievements.done_jobs(self.solved, 2))
        fact_values = self.facts()
        endless = self.current.startswith("e:")
        chapter = None if endless else jobs.chapter_of(self.current)
        return {
            "message": message, "ok": ok, "intro": not self.intro_seen, "mode": self.mode, "seat": self.seat, "level": self.level,
            "job": {"id": self.current, "code": jobs.code_of(self.current), "title": jobs.title(self.current), "endless": endless, "chapter": chapter,
                    "chapter_name": "Endless" if endless else jobs.CHAPTERS[chapter][0],
                    "chapter_intro": "Three modules from a code. Send a friend the code and they get the same ones." if endless
                                     else jobs.CHAPTERS[chapter][1],
                    "done": self.current in done,
                    "modules": [{"i": i, "kind": k, "name": jobs.KINDS[k].NAME, "solved": self.bits(None, i)}
                                for i, k in enumerate(jobs.kinds_of(self.current))]},
            "module": self._module_view(),
            "invite": {"code": jobs.code_of(self.current), "partner_seat": invite.other(self.seat),
                       "query": invite.query(self.current, invite.other(self.seat))},
            "chapters": [c[0] for c in jobs.CHAPTERS],
            "wall": [{"id": j, "title": jobs.title(j), "chapter": jobs.chapter_of(j), "done": j in done, "pair": j in pair} for j in jobs.ORDER],
            "stats": {"jobs": fact_values["opened"], "modules": sum(len(m) for m in self.solved.values()), "friend": fact_values["pair_jobs"],
                      "pim": self.pim_questions},
            "goals": achievements.next_goals(fact_values),
            "achievements": achievements.view(fact_values), "achievements_summary": achievements.summary(fact_values),
            "glyphs": words.GLYPHS, "info": info.view(),
        }


_GAME = Game()


def _dispatch(game, request):
    action = request.get("action")
    if action == "open":
        return game.view()
    if action == "job":
        return game.put(request["id"]) if jobs.valid_id(request.get("id")) else game.view("No such job.", ok=False)
    if action == "step":
        by = 1 if request.get("by") == 1 else -1
        start = jobs.ORDER.index(game.current) if game.current in jobs.ORDER else 0
        return game.put(jobs.ORDER[(start + by) % jobs.TOTAL])
    if action == "next":
        return game.next_open()
    if action == "module":
        i = _int(request.get("i"), 0, len(jobs.kinds_of(game.current)) - 1)
        if i is None:
            return game.view("No such module.", ok=False)
        game.index = i
        return game.view("%s." % game.kit().NAME)
    if action == "seat":
        return game.choose_seat(request.get("mode"), request.get("seat"))
    if action == "join":
        return game.join(request.get("code"), request.get("role"))
    if action == "practice":
        return game.new_endless()
    if action == "code":
        job_id = invite.job_from_code(request.get("code"))
        return game.put(job_id) if job_id else game.view("A job code looks like C3J2, or five letters and digits (no 0, 1, I, L or O).", ok=False)
    if action == "ask":
        return game.ask(request.get("q"))
    if action == "answer":
        return game.answer(request.get("value"))
    if action == "hint":
        return game.hint()
    if action == "dismiss_intro":
        game.intro_seen = True
        return game.view()
    if action == "reset":
        level = game.level
        game.__init__()
        game.level = level
        return game.view("Started over.")
    raise ValueError("unknown action")


def handle(text):
    try:
        request = json.loads(text)
        if request.get("level") in LEVELS:
            _GAME.level = request["level"]
        return json.dumps(_dispatch(_GAME, request))
    except Exception as error:  # the page shows it rather than freezing
        return json.dumps({"error": "%s: %s" % (type(error).__name__, error)})


def get_state():
    return _GAME.to_dict()


def load_state(data):
    if hasattr(data, "to_py"):
        data = data.to_py()
    _GAME.load(data)
    try:  # the page redraws itself after the save widget loads a save
        from js import window  # type: ignore
        if hasattr(window, "keepTalkingRefresh"):
            window.keepTalkingRefresh()
    except Exception:
        pass
