"""Water Works -- what is kept: the plan on each valley's map, the plans that proved each stamp, the tally, and how they are saved and loaded.

A stamp is never stored as a number: the plan that earned it is stored and judged again on load, so a loaded save and a played one cannot disagree. Stamps
only ever go up."""

import model
import people
import valleys

SCHEMA = 1
MAX_TALLY = 10 ** 6
WITNESS = ("stamp", "met", "cheap", "both")
DRY_CHAPTER = 4            # "Both Years" is earned where the dry years are harsh


def _int(value, low, high, default):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def empty_plan():
    return {"buy": [], "dials": {}}


def copy_plan(plan):
    return {"buy": list(plan["buy"]), "dials": dict(plan["dials"])}


def person_of(valley):
    return people.PEOPLE[valleys.ORDER.index(valley["id"])]


def holds(valley, key, plan, result):
    """Is this plan a proof for that kind of record?"""
    if key == "stamp":
        return result["stamp"] >= model.SETTLED
    if key == "met":
        return bool(plan["buy"]) and result["voices"][person_of(valley)[2]]["normal"] >= model.WARY
    if key == "cheap":
        return result["stamp"] == model.FAIR and result["cost"] * 5 <= valley["budget"] * 4
    return result["both"] and valley["chapter"] == DRY_CHAPTER


class State:
    def __init__(self):
        self.current = valleys.ORDER[0]
        self.drafts = {}          # valley id -> the plan on its map
        self.records = {}         # valley id -> {kind: plan that proved it}
        self.stamps = {}          # valley id -> best stamp (worked out from records)
        self.tally = 0            # purchases and dial changes, ever
        self.water = False        # a town has had clean water
        self.rungs = {}           # valley id -> suggestion rungs open

    # ---- plans and records -------------------------------------------------------------------------------------------
    def plan(self, vid=None):
        return self.drafts.get(vid or self.current) or empty_plan()

    def put(self, plan, vid=None):
        vid = vid or self.current
        if plan["buy"]:
            self.drafts[vid] = plan
        else:
            self.drafts.pop(vid, None)

    def done(self):
        return [i for i, s in self.stamps.items() if s >= model.SETTLED]

    def with_kind(self, kind):
        return [i for i, r in self.records.items() if kind in r]

    def record(self, vid):
        """Keep whatever the plan on this map proves. Returns (stamp earned now or 0, person newly met or False)."""
        valley = valleys.BY_ID[vid]
        plan = self.plan(vid)
        result = model.judge(valley, plan)
        if result["voices"]["town"]["have"] > 0:
            self.water = True
        kept = self.records.get(vid, {})
        earned, met = 0, False
        for key in WITNESS:
            if not holds(valley, key, plan, result):
                continue
            if key == "stamp":
                if result["stamp"] > self.stamps.get(vid, 0):
                    self.stamps[vid] = earned = result["stamp"]
                    kept[key] = copy_plan(plan)
            elif key not in kept:
                kept[key] = copy_plan(plan)
                met = met or key == "met"
        if kept:
            self.records[vid] = kept
        return earned, met

    # ---- save --------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh game is written. A fresh game saves as {}."""
        data = {}
        if self.current != valleys.ORDER[0]:
            data["current"] = self.current
        if self.drafts:
            data["drafts"] = {i: copy_plan(p) for i, p in self.drafts.items()}
        if self.records:
            data["records"] = {i: {k: copy_plan(p) for k, p in r.items()} for i, r in self.records.items()}
        if self.tally:
            data["tally"] = self.tally
        if self.water:
            data["water"] = True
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
        for vid in valleys.ORDER:
            valley = valleys.BY_ID[vid]
            saved = records.get(vid)
            if not isinstance(saved, dict):
                continue
            kept = {}
            for key in WITNESS:
                if key not in saved:
                    continue
                plan = model.clean(valley, saved[key])
                result = model.judge(valley, plan)
                if holds(valley, key, plan, result):
                    kept[key] = plan
                    if key == "stamp":
                        self.stamps[vid] = result["stamp"]
            if kept:
                self.records[vid] = kept
        drafts = table("drafts")
        for vid in valleys.ORDER:
            if vid in drafts:
                self.put(model.clean(valleys.BY_ID[vid], drafts[vid]), vid)
        current = data.get("current")
        if isinstance(current, str) and current in valleys.BY_ID and valleys.is_open(valleys.BY_ID[current]["chapter"], self.done()):
            self.current = current
        self.tally = _int(data.get("tally"), 0, MAX_TALLY, 0)
        self.water = data.get("water") is True or bool(self.records)
        for vid, rung in table("rungs").items():
            if vid in valleys.BY_ID and _int(rung, 1, 3, 0):
                self.rungs[vid] = rung
