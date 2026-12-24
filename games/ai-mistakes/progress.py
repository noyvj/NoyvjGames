"""What the player has done, what is being tried right now, and the rules of a check. No DOM, no clock, no dice.

A check is: say Fine or Mistake; for a Mistake, pick the kind. A wrong pick only means "look again". The mark for a solved case is Clean (3:
both right first time), Steady (2: verdict right first time; the kind took another go, or the answer rung was used) or Rough (1: the verdict
took another go). Every mark clears the case and the best one is kept. The Fix step (one change to the pile) is free and never affects a mark.
"""

import achievements
import cases
import fix
import models
from casekit import UNSURE

SCHEMA = 1
TOP_RUNG = {"easy": 3, "normal": 3, "hard": 2}   # AN-17: the highest rung the ladder opens at each difficulty (Hard has no answer step)
TALLY_KEYS = ("fixes", "hints", "verdicts")
MAX_COUNT = 10 ** 9
MARKS = {3: "Clean", 2: "Steady", 1: "Rough"}
MARK_WHY = {3: "Right verdict and right kind, first time.", 2: "Right verdict first time.", 1: "Found on a second look."}


def _int(value, low=0, high=MAX_COUNT, default=0):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def fresh_attempt():
    return {"verdict_tries": 0, "verdict_ok": False, "verdict_wrong": False, "kinds_tried": [], "solved": False, "mark": 0,
            "rung": 0, "change": None}


class Progress:
    def __init__(self):
        self.best = {}                   # case id -> best mark (1..3)
        self.sharp = set()               # cases where the verdict was right on the first go of some attempt
        self.reason = set()              # Mistake cases where the kind was right on the first go of some attempt
        self.fixed = set()               # cases where the player's own change turned Pip right
        self.rungs = {}                  # case id -> the highest hint rung ever opened (1..3)
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.current = cases.ORDER[0]
        self.attempt = fresh_attempt()

    @property
    def case(self):
        return cases.BY_ID[self.current]

    def enter(self, cid):
        self.current = cid
        self.attempt = fresh_attempt()

    # ---- checking ----------------------------------------------------------------------------------------------------
    def verdict(self, says_mistake):
        """Returns (ok, message)."""
        c, a = self.case, self.attempt
        if a["solved"]:
            return False, "This one is already checked. Try again, or go to the next case."
        if a["verdict_ok"]:
            return False, "You have found the mistake. Now pick what kind it is."
        a["verdict_tries"] += 1
        self.tally["verdicts"] += 1
        if says_mistake != bool(c["kind"]):
            a["verdict_wrong"] = True
            return True, "Not quite. Look again: Pip's working and the Fix step may help. Nothing is lost."
        if a["verdict_tries"] == 1:
            self.sharp.add(c["id"])
        if not c["kind"]:
            return True, self._solve()
        a["verdict_ok"] = True
        return True, "Yes, something is off. Now say what kind of mistake it is."

    def pick_kind(self, kind):
        c, a = self.case, self.attempt
        if a["solved"] or not a["verdict_ok"]:
            return False, "Say Fine or Mistake first."
        if kind not in c["choices"]:
            return False, "That is not one of the choices here."
        if kind in a["kinds_tried"]:
            return False, "You have tried that one already."
        a["kinds_tried"].append(kind)
        if kind != c["kind"]:
            return True, "Not that one. The pile is still on the table."
        if len(a["kinds_tried"]) == 1:
            self.reason.add(c["id"])
        return True, self._solve()

    def _solve(self):
        c, a = self.case, self.attempt
        a["solved"] = True
        if a["verdict_wrong"]:
            mark = 1
        elif len(a["kinds_tried"]) > 1 or a["rung"] >= 3:
            mark = 2
        else:
            mark = 3
        a["mark"] = mark
        self.best[c["id"]] = max(mark, self.best.get(c["id"], 0))
        return "Case checked: %s. %s" % (MARKS[mark], MARK_WHY[mark])

    def retry(self):
        self.attempt = fresh_attempt()

    # ---- the Fix step ----------------------------------------------------------------------------------------------
    def change(self, op, eid):
        """Make (or undo) the one change. Returns (ok, message)."""
        c, a = self.case, self.attempt
        now = a["change"]
        if op == "reset" or (now and now["id"] == eid and now["op"] == op and op in ("remove", "add")):
            a["change"] = None
            return True, "The pile is back as it was."
        if op == "relabel":
            example = next((e for e in c["train"] if e["id"] == eid), None)
            if example is None:
                return False, "That is not one of the examples."
            current = now["label"] if now and now["op"] == "relabel" and now["id"] == eid else example["label"]
            label = fix.next_label(c, example, current)
            if label == example["label"]:
                a["change"] = None
                return True, "The label is back as it was."
            wanted = {"op": "relabel", "id": eid, "label": label}
        else:
            wanted = {"op": op, "id": eid}
        wanted = fix.clean(c, wanted)
        if wanted is None:
            return False, "That change is not possible."
        a["change"] = wanted
        self.tally["fixes"] += 1
        before, after = models.run(c), fix.run(c, wanted)
        if c["kind"] and c["truth"] != UNSURE and before["label"] != c["truth"] and after["label"] == c["truth"]:
            self.fixed.add(c["id"])
        if after["label"] != before["label"]:
            text = "Pip changes its answer: %s (%d%%) becomes %s (%d%%)." % (before["label"], before["conf"], after["label"], after["conf"])
        else:
            text = "Pip still says %s, now %d%% sure." % (after["label"], after["conf"])
        return True, text

    # ---- suggestions -------------------------------------------------------------------------------------------------
    def hint(self, rung, difficulty="normal"):
        number = {"nudge": 1, "hint": 2, "answer": 3}.get(rung)
        if number is None or number > min(self.attempt["rung"] + 1, TOP_RUNG[difficulty]):
            return False
        if difficulty == "easy" and number == 1:
            number = 2                       # AN-17: on Easy the nudge and the hint open together
        self.attempt["rung"] = max(self.attempt["rung"], number)
        if number > self.rungs.get(self.current, 0):
            self.rungs[self.current] = number
            self.tally["hints"] += 1
        return True

    def show_me(self, difficulty="normal"):
        fx = fix.stored(self.case)
        if min(self.attempt["rung"], TOP_RUNG[difficulty]) < 3 or fx is None:
            return False, "Open the answer first."
        self.attempt["change"] = fx
        return True, "Shown: " + fix.describe(self.case, fx) + "."

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written (plus the layout version)."""
        data = {"schema": SCHEMA}
        if self.current != cases.ORDER[0]:
            data["cur"] = self.current
        if self.best:
            data["best"] = {cid: self.best[cid] for cid in cases.ORDER if cid in self.best}
        for key in ("sharp", "reason", "fixed"):
            found = getattr(self, key)
            if found:
                data[key] = [cid for cid in cases.ORDER if cid in found]
        if self.rungs:
            data["rungs"] = {cid: self.rungs[cid] for cid in cases.ORDER if cid in self.rungs}
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        earned = achievements.earned(achievements.facts_of(self))
        if earned:
            data["achievements_earned"] = earned             # written for the hub's dashboard, never read back
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own; a bad field falls back to its default."""
        data = data if isinstance(data, dict) else {}
        schema = data.get("schema", SCHEMA)
        if isinstance(schema, bool) or not isinstance(schema, int) or not 1 <= schema <= SCHEMA:
            data = {}                                            # an unknown layout is never half-read
        best = data.get("best") if isinstance(data.get("best"), dict) else {}
        self.best = {cid: best[cid] for cid in cases.ORDER if _int(best.get(cid), 1, 3)}
        for key in ("sharp", "reason", "fixed"):
            raw = data.get(key) if isinstance(data.get(key), list) else []
            setattr(self, key, {cid for cid in cases.ORDER if cid in raw})
        rungs = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {cid: rungs[cid] for cid in cases.ORDER if _int(rungs.get(cid), 1, 3)}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: _int(tally.get(key)) for key in TALLY_KEYS}
        cur = data.get("cur")
        self.enter(cur if isinstance(cur, str) and cur in cases.BY_ID else cases.ORDER[0])
