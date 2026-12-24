"""Housing Board -- what is kept: the plan on each round's table, the accepted plans that earned stamps and Case Book notes, counts, and how they are
saved and loaded.

A stamp or a note is never stored as a number: the accepted plans are stored and judged again on load, so a loaded save and a played one cannot
disagree. They only ever go up."""

import people
import rounds
import rules
from voices import VOICE_IDS

SCHEMA = 1
MAX_COUNT = 10 ** 6
MAX_WITNESSES = 12


def _int(value, low, high, default):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def _facts_of(round_, plan):
    """(stamp, households housed, voices pleased) for one plan."""
    result = rules.judge(round_, plan)
    pleased = {v for v in VOICE_IDS if result["voices"][v][0] == rules.PLEASED} if result["stamp"] else set()
    return result["stamp"], set(plan.values()), pleased


class State:
    def __init__(self):
        self.current = rounds.ORDER[0]
        self.drafts = {}      # round id -> {home: household}
        self.records = {}     # round id -> [accepted plans]; the first holds the best stamp
        self.stamps = {}      # round id -> best stamp (worked out from records)
        self.tally = 0        # households placed, ever
        self.resets = 0       # rounds emptied
        self.heard = {}       # round id -> voices heard before anyone was placed
        self.fair = False     # heard all five before placing anyone
        self.rungs = {}       # round id -> suggestion rungs open

    def plan(self, rid=None):
        return dict(self.drafts.get(rid or self.current) or {})

    def put(self, plan, rid=None):
        rid = rid or self.current
        if plan:
            self.drafts[rid] = dict(plan)
        else:
            self.drafts.pop(rid, None)

    # ---- records -----------------------------------------------------------------------------------------------------
    def done(self):
        return [i for i, s in self.stamps.items() if s >= rules.SETTLED]

    def met(self):
        """household id -> number of rounds in which an accepted plan housed them."""
        count = {}
        for rid, plans in self.records.items():
            for who in {w for p in plans for w in p.values()}:
                count[who] = count.get(who, 0) + 1
        return {h: count[h] for h in people.IDS if h in count}

    def board(self):
        """voice id -> number of rounds in which an accepted plan left them Pleased."""
        count = {v: 0 for v in VOICE_IDS}
        for rid, plans in self.records.items():
            pleased = set()
            for plan in plans:
                pleased |= _facts_of(rounds.BY_ID[rid], plan)[2]
            for v in pleased:
                count[v] += 1
        return count

    def record(self, rid):
        """Keep the plan on this round's table if it proves something new. Returns (stamp earned now or 0, households newly met)."""
        round_ = rounds.BY_ID[rid]
        plan = self.plan(rid)
        stamp, housed, pleased = _facts_of(round_, plan)
        if not stamp:
            return 0, []
        before = set(self.met())
        kept = self.records.get(rid, [])
        earned = 0
        if stamp > self.stamps.get(rid, 0):
            self.stamps[rid] = earned = stamp
            kept = [plan] + [p for p in kept if p != plan]
        else:
            old = [_facts_of(round_, p) for p in kept]
            if (housed - set().union(*[o[1] for o in old])) or (pleased - set().union(*[o[2] for o in old])):
                kept = kept + [plan]
        self.records[rid] = kept[:MAX_WITNESSES]
        return earned, [h for h in people.IDS if h in self.met() and h not in before]

    def hear(self, voice):
        """A voice was heard out. Only counts while nobody is placed in the round."""
        if self.drafts.get(self.current):
            return False
        heard = self.heard.setdefault(self.current, [])
        if voice not in heard:
            heard.append(voice)
        if len(heard) == len(VOICE_IDS):
            self.fair = True
        return True

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written. A fresh game saves as {}."""
        data = {}
        if self.current != rounds.ORDER[0]:
            data["current"] = self.current
        if self.drafts:
            data["drafts"] = {i: dict(p) for i, p in self.drafts.items()}
        if self.records:
            data["records"] = {i: [dict(p) for p in plans] for i, plans in self.records.items()}
        for key in ("tally", "resets"):
            if getattr(self, key):
                data[key] = getattr(self, key)
        if self.heard:
            data["heard"] = {i: list(v) for i, v in self.heard.items()}
        if self.fair:
            data["fair"] = True
        if self.rungs:
            data["rungs"] = dict(self.rungs)
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own. Saved plans are judged again, not trusted."""
        data = data if isinstance(data, dict) else {}
        self.__init__()

        def table(key):
            value = data.get(key)
            return value if isinstance(value, dict) else {}

        records = table("records")
        for rid in rounds.ORDER:
            saved = records.get(rid)
            if not isinstance(saved, list):
                continue
            round_ = rounds.BY_ID[rid]
            kept, top = [], 0
            for item in saved[:MAX_WITNESSES]:
                plan = rules.clean(round_, item)
                stamp = rules.judge(round_, plan)["stamp"]
                if not stamp or plan in kept:
                    continue
                if stamp > top:
                    top = stamp
                    kept.insert(0, plan)
                else:
                    kept.append(plan)
            if kept:
                self.records[rid] = kept
                self.stamps[rid] = top
        drafts = table("drafts")
        for rid in rounds.ORDER:
            if rid in drafts:
                self.put(rules.clean(rounds.BY_ID[rid], drafts[rid]), rid)
        current = data.get("current")
        if isinstance(current, str) and current in rounds.BY_ID and rounds.is_open(rounds.BY_ID[current]["chapter"], self.done()):
            self.current = current
        self.tally = _int(data.get("tally"), 0, MAX_COUNT, 0)
        self.resets = _int(data.get("resets"), 0, MAX_COUNT, 0)
        heard = table("heard")
        for rid in rounds.ORDER:
            voices_ = heard.get(rid)
            if isinstance(voices_, list):
                kept = [v for v in VOICE_IDS if v in voices_]
                if kept:
                    self.heard[rid] = kept
        self.fair = data.get("fair") is True or any(len(v) == len(VOICE_IDS) for v in self.heard.values())
        for rid, rung in table("rungs").items():
            if rid in rounds.BY_ID and _int(rung, 1, 3, 0):
                self.rungs[rid] = rung
