"""Food Bank -- what is kept: the boxes planned in each week, the plans that proved each stamp and each household served, and how they are saved.

Nothing earned is stored as a number: the plan that earned it is stored and judged again on load, so a loaded save and a played one cannot disagree.
Stamps only ever go up."""

import foods
import households
import model
import weeks

SCHEMA = 1
MAX_TALLY = 10 ** 6
KINDS = ("best", "thrift", "clean")


def _int(value, low, high, default):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def copy_plan(plan):
    return {h: {"day": b["day"], "items": list(b["items"])} for h, b in plan.items()}


def budget(week):
    return sum(week["income"])


def portions(plan):
    return sum(foods.BY_ID[x]["portions"] for b in plan.values() for x in b["items"])


def holds(week, kind, plan, result):
    """Does this plan prove that kind of record?"""
    if kind == "thrift":
        return result["stamp"] >= model.FULL and result["cost"] * 10 <= budget(week) * 9
    return result["stamp"] >= model.COVERED


class State:
    def __init__(self):
        self.current = weeks.ORDER[0]
        self.drafts = {}          # week id -> the plan on its board
        self.records = {}         # week id -> {kind: plan that proved it}
        self.served = {}          # week id -> {household id: the box that fed them}
        self.stamps = {}          # week id -> best stamp (worked out from records)
        self.tried = set()        # weeks where an unsafe food was tried since the last restart
        self.tally = 0            # boxes packed and deliveries booked, ever
        self.rungs = {}           # week id -> suggestion rungs open

    def plan(self, wid=None):
        return self.drafts.get(wid or self.current) or {}

    def put(self, plan, wid=None):
        wid = wid or self.current
        if plan:
            self.drafts[wid] = plan
        else:
            self.drafts.pop(wid, None)

    def done(self):
        return [w for w, s in self.stamps.items() if s >= model.COVERED]

    def with_kind(self, kind):
        return [w for w, r in self.records.items() if kind in r]

    def served_weeks(self, hid):
        return sum(1 for boxes in self.served.values() if hid in boxes)

    def shift_weeks(self, volunteer):
        return sum(1 for w in self.done() if weeks.BY_ID[w]["volunteer"] == volunteer)

    def met(self):
        """Ids in the Neighbours Book."""
        out = [h["id"] for h in households.HOUSEHOLDS if self.served_weeks(h["id"])]
        return out + [v["id"] for v in households.VOLUNTEERS if self.shift_weeks(v["id"])]

    def record(self, wid):
        """Keep whatever the plan on this board proves. Returns (stamp earned now or 0, household ids newly met)."""
        week = weeks.BY_ID[wid]
        plan = self.plan(wid)
        result = model.judge(week, plan)
        known = set(self.met())
        if not model.problem(week, plan):
            for hid, level in result["status"].items():
                if level >= model.MOSTLY:
                    self.served.setdefault(wid, {})[hid] = {"day": plan[hid]["day"], "items": list(plan[hid]["items"])}
        kept = self.records.get(wid, {})
        earned = 0
        if holds(week, "best", plan, result):
            old = kept.get("best")
            if result["stamp"] > self.stamps.get(wid, 0):
                self.stamps[wid] = earned = result["stamp"]
                kept["best"] = copy_plan(plan)
            elif old and result["stamp"] == self.stamps.get(wid) and portions(plan) > portions(old):
                kept["best"] = copy_plan(plan)
            if "clean" not in kept and wid not in self.tried:
                kept["clean"] = copy_plan(plan)
        if "thrift" not in kept and holds(week, "thrift", plan, result):
            kept["thrift"] = copy_plan(plan)
        if kept:
            self.records[wid] = kept
        return earned, [p for p in self.met() if p not in known]

    def to_dict(self):
        """Only what differs from a fresh game is written. A fresh game saves as {}."""
        data = {}
        if self.current != weeks.ORDER[0]:
            data["current"] = self.current
        if self.drafts:
            data["drafts"] = {w: copy_plan(p) for w, p in self.drafts.items()}
        if self.records:
            data["records"] = {w: {k: copy_plan(p) for k, p in r.items()} for w, r in self.records.items()}
        if self.served:
            data["served"] = {w: copy_plan(p) for w, p in self.served.items()}
        if self.tried:
            data["tried"] = sorted(self.tried)
        if self.tally:
            data["tally"] = self.tally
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

        records, served, drafts = table("records"), table("served"), table("drafts")
        tried = data.get("tried")
        self.tried = {w for w in (tried if isinstance(tried, list) else []) if isinstance(w, str) and w in weeks.BY_ID}
        for wid in weeks.ORDER:
            week = weeks.BY_ID[wid]
            saved = records.get(wid)
            kept = {}
            if isinstance(saved, dict):
                for kind in KINDS:
                    if kind not in saved:
                        continue
                    plan = model.clean(week, saved[kind])
                    result = model.judge(week, plan)
                    if holds(week, kind, plan, result):
                        kept[kind] = plan
                        self.stamps[wid] = max(self.stamps.get(wid, 0), result["stamp"])
            if kept:
                self.records[wid] = kept
            boxes = served.get(wid)
            if isinstance(boxes, dict):
                for hid, box in boxes.items():
                    plan = model.clean(week, {hid: box})
                    if hid in plan and model.judge(week, plan)["status"][hid] >= model.MOSTLY:
                        self.served.setdefault(wid, {})[hid] = plan[hid]
            if wid in drafts:
                self.put(model.clean(week, drafts[wid]), wid)
        current = data.get("current")
        if isinstance(current, str) and current in weeks.BY_ID and weeks.is_open(weeks.BY_ID[current]["season"], self.done()):
            self.current = current
        self.tally = _int(data.get("tally"), 0, MAX_TALLY, 0)
        for wid, rung in table("rungs").items():
            if wid in weeks.BY_ID and _int(rung, 1, 3, 0):
                self.rungs[wid] = rung
