"""Teach the Machine -- the engine's single entry point (the Constellations / Reaction Bench pattern).

The view (app.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back.
`get_state()` / `load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock or a
random source: Pip's tree is a pure function of the switched-on features and the lesson's fixed training table (learner.py).

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  pick {lesson}           go to a lesson (its shelf must be open)
  next                    go to the next open lesson not yet cleared
  toggle {feature}        switch one feature on or off (this throws away the tree and the last test)
  reset_switches          put the switches back as the lesson starts
  train                   grow Pip's tree from the training table with the switched-on features
  test                    Pip sorts the unseen cases; enough right clears the lesson
  why {case}              open the Why panel for one wrong answer of the last test
  close_why               close it
  aside {case}            set a training example aside (or put it back): Pip will not study it. Only in the lessons that say their
                          log may hold a wrong answer (at most MAX_ASIDE at a time); throws away the tree like a switch does
  hint {confirm}          press the hint ladder once (only ever on a press): 1 nudge, 2 hint, 3 answer (see hints.py; rung 3 needs confirm true)
  difficulty {level}      easy | normal | hard (never saved; only changes the hint ladder)
  hint_apply              after the answer rung: set the best switches and set aside the wrong examples
  options {fair}          the Fair Treatment shelf on or off (told by the page from a setting, never saved)
  reset                   start over (everything)

The unseen cases, their answers, the features a lesson needs, its best set and what Pip learned stay out of the view until the test has
been taken or the lesson is cleared (a test checks).
"""

import json

import achievements
import goals
import hints
import info
import learner
import lessonkit
import lessons
import why

SCHEMA = 1
TALLY_KEYS = ("trains", "tests", "whys", "hints")
MAX_ASIDE = 4
MAX_COUNT = 10 ** 9


def _int(value, low=0, high=MAX_COUNT, default=0):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _plural(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def _range_words(f):
    if f["kind"] == "yes_no":
        return "yes or no"
    if f["kind"] == "number":
        return "a number, %d to %d%s" % (f["lo"], f["hi"], (" " + f["unit"]) if f.get("unit") else "")
    return "one of: " + ", ".join(f["values"])


difficulty = "normal"            # told by the page; a per-browser choice that is never saved, so reset and load leave it alone


class Game:
    def __init__(self):
        self.cleared = {}                # lesson id -> the switched-on feature ids (in feature order) of the clear
        self.sel = {}                    # lesson id -> set of switched-on feature ids (only where it differs from the start)
        self.notebook = {}               # category id -> [lesson ids where an example was found]
        self.aside = {}                  # lesson id -> training case ids the player set aside (only lessons that can)
        self.hint = None                 # the ladder in progress: {"lid", "rung", "nudge", "hint", "mark", "answer", "apply"} (not saved)
        self.fair_on = True              # the Fair Treatment shelf is shown (told by the page, not saved)
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.current = lessons.ORDER[0]
        self.tree = None                 # Pip's tree for the current switches (not saved: Train again after a load)
        self.trained_on = None
        self.result = None               # the last test: {"right", "total", "cases": [...]}
        self.explained = set()           # case ids whose Why was opened since the last test
        self.open_why = None
        self.just = None
        self.message = ""
        self.say = ""

    # ---- the current lesson -----------------------------------------------------------------------------------------
    @property
    def lesson(self):
        return lessons.BY_ID[self.current]

    def on(self, lid=None):
        lesson = lessons.BY_ID[lid or self.current]
        return set(self.sel[lesson["id"]]) if lesson["id"] in self.sel else set(lesson["start"])

    def on_list(self, lid=None):
        return lessons.order_set(lessons.BY_ID[lid or self.current], self.on(lid))

    def drop(self, lid=None):
        """Training positions the player has set aside in a lesson."""
        lesson = lessons.BY_ID[lid or self.current]
        return lessonkit.aside_indexes(lesson, self.aside.get(lesson["id"], ()))

    def _shown(self, lid):
        """A lesson the player can go to: its shelf is open and (for the Fair Treatment shelf) the setting is on."""
        return lessons.lesson_open(self.cleared, lid) and (self.fair_on or lessons.BY_ID[lid]["shelf"] != lessons.FAIR_SHELF)

    def _enter(self, lid):
        self.current = lid
        self._drop_work()
        self.just = None

    def _drop_work(self):
        """The tree, the test and the Why panel belong to one set of switches; any change throws them away."""
        self.tree = None
        self.trained_on = None
        self.result = None
        self.explained = set()
        self.open_why = None
        self.hint = None

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written (plus the layout version), so old and new saves stay compatible."""
        data = {"schema": SCHEMA}
        if self.current != lessons.ORDER[0]:
            data["cur"] = self.current
        if self.cleared:
            data["cleared"] = {lid: list(self.cleared[lid]) for lid in lessons.ORDER if lid in self.cleared}
        sel = {}
        for lid in lessons.ORDER:
            if lid in self.sel and set(self.sel[lid]) != set(lessons.BY_ID[lid]["start"]):
                sel[lid] = lessons.order_set(lessons.BY_ID[lid], self.sel[lid])
        if sel:
            data["sel"] = sel
        aside = {lid: [i for i in (c["id"] for c in lessons.BY_ID[lid]["train_cases"]) if i in self.aside[lid]] for lid in lessons.ORDER if self.aside.get(lid)}
        if aside:
            data["aside"] = aside
        book = {cat: [lid for lid in lessons.ORDER if lid in self.notebook[cat]] for cat in why.CATEGORY_IDS if self.notebook.get(cat)}
        if book:
            data["notebook"] = book
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned           # written for the hub's dashboard, never read back
        return data

    def facts(self):
        """What the achievements are computed from: the lessons cleared, the tally and the notebook."""
        return achievements.facts_of(self.cleared, self.tally, self.notebook)

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default. A cleared lesson only counts if its
        shelf was open by the lessons cleared before it (shelves are judged in order), and a saved set of features must really clear it."""
        data = data if isinstance(data, dict) else {}
        schema = data.get("schema", SCHEMA)
        if isinstance(schema, bool) or not isinstance(schema, int) or not 1 <= schema <= SCHEMA:
            data = {}                                            # an unknown layout is never half-read
        self.cleared, self.sel, self.notebook, self.aside = {}, {}, {}, {}
        raw_cleared = data.get("cleared") if isinstance(data.get("cleared"), dict) else {}
        for lesson in lessons.ALL:                               # shelf order, so each shelf is judged on those before it
            lid = lesson["id"]
            if lid not in raw_cleared or not lessons.shelf_open(self.cleared, lesson["shelf"]):
                continue
            ids = self._clean_ids(lesson, raw_cleared[lid])
            if not ids or lessons.score(lesson, set(ids), drop=lesson["mislabelled"])[0] < lesson["need"]:
                ids = list(lesson["best"])                       # a set that does not really clear it is replaced by the proved best set
            self.cleared[lid] = ids
        raw_sel = data.get("sel") if isinstance(data.get("sel"), dict) else {}
        for lesson in lessons.ALL:
            lid = lesson["id"]
            if lid in raw_sel and lessons.lesson_open(self.cleared, lid):
                ids = self._clean_ids(lesson, raw_sel[lid])
                if ids is not None and set(ids) != set(lesson["start"]):
                    self.sel[lid] = set(ids)
        raw_aside = data.get("aside") if isinstance(data.get("aside"), dict) else {}
        for lesson in lessons.ALL:
            lid = lesson["id"]
            if lid in raw_aside and lesson["can_aside"] and lessons.lesson_open(self.cleared, lid) and isinstance(raw_aside[lid], list):
                keep = [c["id"] for c in lesson["train_cases"] if c["id"] in raw_aside[lid]][:MAX_ASIDE]
                if keep:
                    self.aside[lid] = set(keep)
        raw_book = data.get("notebook") if isinstance(data.get("notebook"), dict) else {}
        for cat in why.CATEGORY_IDS:
            found = raw_book.get(cat)
            if isinstance(found, list):
                keep = [lid for lid in lessons.ORDER if lid in found and lessons.lesson_open(self.cleared, lid)]
                if keep:
                    self.notebook[cat] = keep
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: _int(tally.get(key)) for key in TALLY_KEYS}
        cur = data.get("cur")
        self._enter(cur if isinstance(cur, str) and self._shown(cur) else lessons.ORDER[0])
        self.message = self.say = ""

    @staticmethod
    def _clean_ids(lesson, raw):
        """A saved list of feature ids -> the ids that exist, in feature order, no repeats (None if it is not a list)."""
        if not isinstance(raw, list):
            return None
        return lessons.order_set(lesson, [x for x in raw if isinstance(x, str)])

    # ---- the view --------------------------------------------------------------------------------------------------
    def _shelves(self):
        out = []
        for s, shelf in enumerate(lessons.SHELVES):
            done = lessons.shelf_done(self.cleared, s)
            entries = []
            for lsn in shelf["lessons"]:
                entry = {"id": lsn["id"], "number": lsn["number"], "title": lsn["title"], "cleared": lsn["id"] in self.cleared, "current": lsn["id"] == self.current}
                entry["best"] = lsn["id"] in self.cleared and list(self.cleared[lsn["id"]]) == list(lsn["best"])
                entries.append(entry)
            out.append({"id": shelf["id"], "name": shelf["name"], "blurb": shelf["blurb"], "open": lessons.shelf_open(self.cleared, s), "done": done,
                        "total": len(shelf["lessons"]), "need_total": lessons.shelf_need(s), "off": s == lessons.FAIR_SHELF and not self.fair_on,
                        "need": max(0, lessons.shelf_need(s) - (lessons.shelf_done(self.cleared, s - 1) if s else 0)),
                        "after": lessons.SHELVES[s - 1]["name"] if s else "", "lessons": entries})
        return out

    def _notebook(self):
        entries = []
        for c in why.CATEGORIES:
            found = self.notebook.get(c["id"], [])
            entry = {"id": c["id"], "name": c["name"], "found": bool(found), "count": len(found), "look": why.LOOK[c["id"]]}
            if found:
                entry.update({"about": c["about"], "example": c["example"], "lessons": [lessons.BY_ID[lid]["title"] for lid in found]})
            entries.append(entry)
        return entries

    def _gallery(self):
        cards = []
        for lsn in lessons.ALL:
            if lsn["id"] not in self.cleared:
                continue
            on = self.cleared[lsn["id"]]
            tree = lessons.fit(lsn, set(on), drop_flagged=True)
            cards.append({"id": lsn["id"], "title": lsn["title"], "shelf": lessons.SHELVES[lsn["shelf"]]["name"], "number": lsn["number"],
                          "learned": lsn["learned"], "looked_at": [lsn["by_id"][f]["label"] for f in on], "best": list(on) == list(lsn["best"]),
                          "tree": learner.tree_lines(tree, lsn["by_id"], lsn["bins"])})
        return cards

    def _chips(self, lesson, case, on):
        return why.chips(lesson, on, case)

    @staticmethod
    def _group(lesson, case):
        return lesson["groups"][case["group"]] if lesson["groups"] else ""

    def _lamp(self):
        if self.tree is None:
            return {"state": "idle", "words": "Pip's lamp is dim. It is waiting for you to press Train."}
        if self.result is None:
            return {"state": "trained", "words": "Pip's lamp is steady. It has studied the training cases and is ready to be tested."}
        if self.result["right"] >= self.lesson["need"]:
            return {"state": "pleased", "words": "Pip's lamp is bright. It learned this lesson."}
        return {"state": "puzzled", "words": "Pip's lamp flickers. Some answers were wrong. Open a Why to see what fooled it."}

    def _lesson_view(self):
        lsn = self.lesson
        on = self.on()
        cleared = lsn["id"] in self.cleared
        features = [{"id": f["id"], "label": f["label"], "kind": f["kind"], "about": f["about"], "range": _range_words(f), "on": f["id"] in on, "key": i + 1}
                    for i, f in enumerate(lsn["features"])]
        drop = self.drop()
        aside_ids = sorted(self.aside.get(lsn["id"], ()), key=lambda i: int(i[1:]))
        train = [{"id": c["id"], "name": c["name"], "chips": self._chips(lsn, c, on), "answer": lsn["bins"][c["label"]], "group": self._group(lsn, c),
                  "aside": i in drop} for i, c in enumerate(lsn["train_cases"])]
        view = {"id": lsn["id"], "number": lsn["number"], "of": len(lessons.SHELVES[lsn["shelf"]]["lessons"]), "shelf": lessons.SHELVES[lsn["shelf"]]["name"],
                "shelf_index": lsn["shelf"], "title": lsn["title"], "task": lsn["task"], "noun": lsn["noun"], "bins": list(lsn["bins"]), "target": lsn["target"],
                "need": lsn["need"], "unseen": len(lsn["test"]), "features": features, "train": train, "on_count": len(on),
                "at_start": on == set(lsn["start"]) and not aside_ids, "groups": list(lsn["groups"]), "can_aside": lsn["can_aside"], "aside": aside_ids,
                "aside_max": MAX_ASIDE,
                "train_groups": [{"name": g, "n": sum(1 for c in lsn["train_cases"] if c["group"] == i)} for i, g in enumerate(lsn["groups"])], "cleared": cleared, "lamp": self._lamp(), "trained": self.tree is not None,
                "tree": None, "train_score": None, "result": None, "why": None}
        if self.tree is not None:
            right, total = lessons.train_score(lsn, self.tree, drop)
            view["tree"] = learner.tree_lines(self.tree, lsn["by_id"], lsn["bins"])
            view["train_score"] = {"right": right, "total": total}
            view["looking_at"] = [f["label"] for f in lsn["features"] if f["id"] in on]
        if self.result is not None:
            view["result"] = {"right": self.result["right"], "total": self.result["total"], "need": lsn["need"], "passed": self.result["right"] >= lsn["need"],
                              "cases": [dict(c, explained=c["id"] in self.explained) for c in self.result["cases"]]}
            if lsn["groups"]:
                view["result"]["groups"] = [{"name": n, "right": r, "total": t} for n, (r, t) in zip(lsn["groups"], lessonkit.group_scores(lsn, self.tree))]
            if self.open_why:
                case = next(c for c in lsn["test_cases"] if c["id"] == self.open_why)
                view["why"] = why.explain(lsn, on, self.tree, case, drop)
        if cleared:
            on_cleared = self.cleared[lsn["id"]]
            view["learned"] = lsn["learned"]
            view["cleared_with"] = [lsn["by_id"][f]["label"] for f in on_cleared]
            view["best_mark"] = list(on_cleared) == list(lsn["best"])
        return view

    def view(self, message=None, ok=True, say=None):
        if message is not None:
            self.message = message
        self.say = say if say is not None else (self.message if message else "")
        t = self.tally
        return {
            "ok": ok, "message": self.message, "say": self.say, "lesson": self._lesson_view(), "just": self.just,
            "shelves": self._shelves(), "notebook": self._notebook(), "gallery": self._gallery(), "tally": dict(t),
            "hint": self._hint_view(), "hint_ui": self._hint_ui(), "difficulty": difficulty, "achievements": achievements.view(self.facts()), "options": {"fair": self.fair_on},
            "goals": goals.queue(self.cleared, t["whys"], sum(1 for c in why.CATEGORY_IDS if self.notebook.get(c)), t["trains"], self.fair_on),
            "totals": {"lessons": self._visible_total(), "cleared": self._visible_cleared(), "hints": t["hints"], "shelves": len(lessons.SHELVES),
                       "shelves_open": sum(1 for s in range(len(lessons.SHELVES)) if lessons.shelf_open(self.cleared, s)),
                       "shelves_done": lessons.shelves_finished(self.cleared), "whys": t["whys"], "trains": t["trains"], "tests": t["tests"],
                       "notebook": sum(1 for c in why.CATEGORY_IDS if self.notebook.get(c)), "notebook_total": len(why.CATEGORY_IDS),
                       "best_marks": sum(1 for lid in self.cleared if list(self.cleared[lid]) == list(lessons.BY_ID[lid]["best"]))},
            "info": info.view(),
        }

    def _visible_total(self):
        return lessons.TOTAL if self.fair_on else sum(1 for lsn in lessons.ALL if lsn["shelf"] != lessons.FAIR_SHELF)

    def _visible_cleared(self):
        return len(self.cleared) if self.fair_on else sum(1 for lid in self.cleared if lessons.BY_ID[lid]["shelf"] != lessons.FAIR_SHELF)

    # ---- play ------------------------------------------------------------------------------------------------------
    def toggle(self, fid):
        lsn = self.lesson
        if not isinstance(fid, str) or fid not in lsn["by_id"]:
            return self.view("That is not one of this lesson's features.", ok=False)
        on = self.on()
        label = lsn["by_id"][fid]["label"]
        if fid in on:
            on.discard(fid)
            text = "%s is off. Pip may not look at it." % label
        else:
            on.add(fid)
            text = "%s is on. Pip may look at it." % label
        self.sel[lsn["id"]] = on
        self._drop_work()
        self.just = None
        return self.view("", say=text + " Press Train to grow a new tree.")

    def reset_switches(self):
        lsn = self.lesson
        self.sel.pop(self.current, None)
        self.aside.pop(self.current, None)
        self._drop_work()
        self.just = None
        return self.view("", say="The switches are back as the lesson starts." + (" Every example is back in the training table." if lsn["can_aside"] else ""))

    def train(self):
        lsn = self.lesson
        on = self.on()
        if not on:
            return self.view("Switch on at least one feature first. Pip needs something to look at.", ok=False)
        self.tree = lessons.fit(lsn, on, drop=self.drop())
        self.trained_on = tuple(lessons.order_set(lsn, on))
        self.result = None
        self.explained = set()
        self.open_why = None
        self.just = None
        self.tally["trains"] += 1
        right, total = lessons.train_score(lsn, self.tree, self.drop())
        return self.view("Pip has studied the %d training %ss and got %d of them right. Press Test." % (total, lsn["noun"].lower(), right))

    def test(self):
        lsn = self.lesson
        if self.tree is None:
            return self.view("Press Train first. Pip has not studied anything yet.", ok=False)
        cases = []
        for c in lsn["test_cases"]:
            pip = learner.predict(self.tree, c)
            cases.append({"id": c["id"], "name": c["name"], "chips": self._chips(lsn, c, self.on()), "pip": lsn["bins"][pip],
                          "truth": lsn["bins"][c["label"]], "right": pip == c["label"], "group": self._group(lsn, c)})
        right = sum(1 for c in cases if c["right"])
        self.result = {"right": right, "total": len(cases), "cases": cases}
        self.explained = set()
        self.open_why = None
        self.tally["tests"] += 1
        self.just = None
        text = "Pip got %d of %d right (%d needed)." % (right, len(cases), lsn["need"])
        if right >= lsn["need"]:
            on = self.on_list()
            first = lsn["id"] not in self.cleared
            was_open = [lessons.shelf_open(self.cleared, s) for s in range(len(lessons.SHELVES))]
            best = on == list(lsn["best"])
            if first:
                self.cleared[lsn["id"]] = on
            elif best and list(self.cleared[lsn["id"]]) != list(lsn["best"]):
                self.cleared[lsn["id"]] = on                         # the best set always upgrades an older clear; nothing ever goes down
            opened = [lessons.SHELVES[s]["name"] for s in range(len(lessons.SHELVES)) if lessons.shelf_open(self.cleared, s) and not was_open[s]]
            self.just = {"id": lsn["id"], "title": lsn["title"], "first": first, "best": best, "opened": opened}
            text += " Lesson cleared." if first else " Cleared again."
            if first and opened:
                text += " A new shelf opens: %s." % ", ".join(opened)
        elif right < len(cases):
            text += " Open a Why on a wrong answer."
        return self.view(text)

    def open_why_for(self, case_id):
        lsn = self.lesson
        if self.result is None or self.tree is None:
            return self.view("Test Pip first. There is nothing to explain yet.", ok=False)
        wrong = {c["id"] for c in self.result["cases"] if not c["right"]}
        if not isinstance(case_id, str) or case_id not in wrong:
            return self.view("That answer was not wrong, so there is nothing to explain.", ok=False)
        self.open_why = case_id
        text = ""
        if case_id not in self.explained:
            self.explained.add(case_id)
            self.tally["whys"] += 1
            category = why.categorise(lsn, self.on(), next(c for c in lsn["test_cases"] if c["id"] == case_id), self.drop())
            found = self.notebook.setdefault(category, [])
            if lsn["id"] not in found:
                found.append(lsn["id"])
                found.sort(key=lessons.ORDER.index)
                text = "New in your Failure Notebook: %s." % why.BY_ID[category]["name"]
        return self.view(text, say=text or "Why panel open.")

    def close_why(self):
        self.open_why = None
        return self.view("")

    # ---- setting training examples aside -----------------------------------------------------------------------------
    def set_aside(self, case_id):
        lsn = self.lesson
        if not lsn["can_aside"]:
            return self.view("Nothing in this lesson's log can be set aside.", ok=False)
        ids = {c["id"] for c in lsn["train_cases"]}
        if not isinstance(case_id, str) or case_id not in ids:
            return self.view("That is not one of Pip's training cases.", ok=False)
        mine = set(self.aside.get(lsn["id"], ()))
        name = next(c["name"] for c in lsn["train_cases"] if c["id"] == case_id)
        if case_id in mine:
            mine.discard(case_id)
            text = "%s is back in the training table." % name
        elif len(mine) >= MAX_ASIDE:
            return self.view("At most %d examples can be set aside at once. Put one back first." % MAX_ASIDE, ok=False)
        else:
            mine.add(case_id)
            text = "%s is set aside. Pip will not study it." % name
        if mine:
            self.aside[lsn["id"]] = mine
        else:
            self.aside.pop(lsn["id"], None)
        self._drop_work()
        self.just = None
        return self.view("", say=text + " Press Train to grow a new tree.")

    # ---- the hint ladder ---------------------------------------------------------------------------------------------
    def _hint_view(self):
        h = self.hint
        if h is None or h["lid"] != self.current:
            return None
        rung = min(h["rung"], hints.TOP_RUNG[difficulty])
        return {"rung": rung, "nudge": h["nudge"], "hint": h["hint"] if rung >= 2 else "", "mark": h["mark"] if rung >= 2 else None,
                "answer": h["answer"] if rung >= 3 else "", "can_apply": rung >= 3 and h["apply"]}

    def _hint_ui(self):
        rung = self.hint["rung"] if self.hint and self.hint["lid"] == self.current else 0
        top = hints.TOP_RUNG[difficulty]
        rung = min(rung, top)
        return {"next": rung + 1 if rung < top else 0, "label": hints.button_label(rung) if rung < top else "", "confirm": rung == 2 and top > 2, "rung": rung}

    def ask_hint(self, confirm=False):
        lsn = self.lesson
        h = self.hint if self.hint and self.hint["lid"] == lsn["id"] else None
        if h is None:
            on, aside = self.on(), self.aside.get(lsn["id"], ())
            words, mark = hints.hint_pick(lsn, on, aside)
            answer, apply_ok = hints.answer_text(lsn, on, aside)
            h = {"lid": lsn["id"], "rung": 0, "nudge": hints.nudge_text(lsn, on, aside), "hint": words, "mark": mark, "answer": answer, "apply": apply_ok}
            self.hint = h
        if h["rung"] >= hints.TOP_RUNG[difficulty]:
            return self.view("Hard has no answer step: the nudge and the hint are all there is." if difficulty == "hard" else "That was the last suggestion.", ok=False)
        if h["rung"] == 2 and confirm is not True:
            return self.view("The answer asks first: press again and confirm.", ok=False)
        both = difficulty == "easy" and h["rung"] == 0          # AN-17: on Easy the first press opens two rungs
        h["rung"] = 2 if both else h["rung"] + 1
        self.tally["hints"] += 1
        text = h["nudge"] + " " + h["hint"] if both else {1: h["nudge"], 2: h["hint"], 3: h["answer"]}[h["rung"]]
        return self.view(text)

    def apply_hint(self):
        lsn = self.lesson
        if not self.hint or self.hint["lid"] != lsn["id"] or min(self.hint["rung"], hints.TOP_RUNG[difficulty]) < 3 or not self.hint["apply"]:
            return self.view("Ask for the answer first.", ok=False)
        if set(lsn["best"]) == set(lsn["start"]):
            self.sel.pop(lsn["id"], None)
        else:
            self.sel[lsn["id"]] = set(lsn["best"])
        flagged = {lsn["train_cases"][i]["id"] for i in lsn["mislabelled"]}
        if flagged:
            self.aside[lsn["id"]] = flagged
        self._drop_work()
        self.just = None
        return self.view("", say="The best switches are set" + (" and the wrong examples are set aside" if flagged else "") + ". Press Train.")

    def set_options(self, fair):
        if isinstance(fair, bool) and fair != self.fair_on:
            self.fair_on = fair
            if not self._shown(self.current):
                first = next((lid for lid in lessons.ORDER if lid not in self.cleared and self._shown(lid)), lessons.ORDER[0])
                self._enter(first)
        return self.view("")

    # ---- navigation ------------------------------------------------------------------------------------------------
    def pick(self, lid):
        if not isinstance(lid, str) or lid not in lessons.BY_ID:
            return self.view("There is no such lesson.", ok=False)
        if lessons.BY_ID[lid]["shelf"] == lessons.FAIR_SHELF and not self.fair_on and lessons.lesson_open(self.cleared, lid):
            return self.view("The Fair Treatment shelf is switched off in Settings.", ok=False)
        if not lessons.lesson_open(self.cleared, lid):
            s = lessons.BY_ID[lid]["shelf"]
            return self.view("That shelf opens when %d lessons on %s are cleared." % (lessons.shelf_need(s), lessons.SHELVES[s - 1]["name"]), ok=False)
        if lid != self.current:
            self._enter(lid)
        return self.view("")

    def next(self):
        order = lessons.ORDER
        start = order.index(self.current)
        for step in range(1, len(order) + 1):
            lid = order[(start + step) % len(order)]
            if lid not in self.cleared and self._shown(lid):
                self._enter(lid)
                return self.view("")
        return self.view("Every open lesson is cleared." if self._visible_cleared() < self._visible_total() else "Every lesson is cleared.", ok=False)


game = Game()


def set_difficulty(g, level):
    global difficulty
    if level not in hints.TOP_RUNG:
        return g.view("That is not a difficulty.", ok=False)
    difficulty = level
    return g.view("")


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    g = game
    if action == "difficulty":
        return json.dumps(set_difficulty(g, request.get("level")))
    if action == "open":
        return json.dumps(g.view())
    if action == "reset":
        fair = g.fair_on
        g.__init__()
        g.fair_on = fair
        return json.dumps(g.view("Starting over."))
    if action == "aside":
        return json.dumps(g.set_aside(request.get("case")))
    if action == "hint":
        return json.dumps(g.ask_hint(request.get("confirm") is True))
    if action == "hint_apply":
        return json.dumps(g.apply_hint())
    if action == "options":
        return json.dumps(g.set_options(request.get("fair")))
    if action == "pick":
        return json.dumps(g.pick(request.get("lesson")))
    if action == "next":
        return json.dumps(g.next())
    if action == "toggle":
        return json.dumps(g.toggle(request.get("feature")))
    if action == "reset_switches":
        return json.dumps(g.reset_switches())
    if action == "train":
        return json.dumps(g.train())
    if action == "test":
        return json.dumps(g.test())
    if action == "why":
        return json.dumps(g.open_why_for(request.get("case")))
    if action == "close_why":
        return json.dumps(g.close_why())
    return json.dumps({"error": "unknown action " + repr(action)})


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
        refresh = getattr(js.window, "teachTheMachineRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass
