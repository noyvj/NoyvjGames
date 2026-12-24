"""Binary Bakery -- what the player has done, and how it is saved. Only facts are kept (which slips are served, the switches on the counter, counts);
everything else (bakes, goals, achievements) is worked out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import bakebook
import bits
import hints
import orders
import solver

SCHEMA = 1
MAX_COUNT = 10 ** 9
FIRST = orders.ALL[0]["id"]
TALLY_KEYS = ("flips", "rings")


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


def fresh_work(order):
    return {"switches": orders.start(order), "flips": 0, "rings": 0, "done": False}


def pack_work(work):
    out = {"s": [bits.string(s) for s in work["switches"]]}
    for short, key in (("f", "flips"), ("r", "rings")):
        if work[key]:
            out[short] = work[key]
    if work["done"]:
        out["d"] = True
    return out


def unpack_work(order, data):
    """A saved counter for one slip; anything that does not fit this slip's trays falls back to a blank counter."""
    if not isinstance(data, dict) or not isinstance(data.get("s"), list) or len(data["s"]) != len(order["rows"]):
        return None
    switches = []
    for row, text in zip(order["rows"], data["s"]):
        if not isinstance(text, str) or len(text) != len(row["trays"]) or set(text) - {"0", "1"}:
            return None
        setting = tuple(int(c) for c in text)
        if row["fixed"] is not None and setting != tuple(row["fixed"]):
            return None
        if any(setting[i] != value for i, value in row["stuck"].items()):
            return None
        switches.append(setting)
    out = fresh_work(order)
    out["switches"] = switches
    out["flips"] = whole(data.get("f"), default=0)
    out["rings"] = whole(data.get("r"), default=0)
    out["done"] = data.get("d") is True and orders.filled(order, switches)
    return out


class State:
    def __init__(self):
        self.current = FIRST             # the slip on the counter
        self.chapter = 0                 # the part of the spike being looked at
        self.work = {}                   # slip id -> the counter as it was left
        self.served = []                 # slip ids, in the order first served
        self.first_ring = []             # ids ever served on the first ring of the bell
        self.best = {}                   # id -> fewest flips it has been served with
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.rungs = {}                  # id -> hint steps opened (1 to 3)

    # ---- the counter -----------------------------------------------------------------------------------------------
    @property
    def order(self):
        return orders.BY_ID[self.current]

    def work_of(self, order):
        return self.work.get(order["id"]) or fresh_work(order)

    def touch(self, order):
        if order["id"] not in self.work:
            self.work[order["id"]] = fresh_work(order)
        return self.work[order["id"]]

    def serve(self, order, work):
        """Record a slip that is right. Returns True the first time."""
        oid = order["id"]
        work["done"] = True
        first = oid not in self.served
        if first:
            self.served.append(oid)
        if work["rings"] == 1 and oid not in self.first_ring:
            self.first_ring.append(oid)
        if oid not in self.best or work["flips"] < self.best[oid]:
            self.best[oid] = work["flips"]
        return first

    def quick(self):
        """Ids served with the fewest flips the slip allows."""
        return [oid for oid in self.served if oid in self.best and self.best[oid] <= solver.fewest(orders.BY_ID[oid])]

    # ---- what follows from the facts --------------------------------------------------------------------------------
    def bakes(self):
        return bakebook.found({orders.BY_ID[oid]["number"] for oid in self.served})

    def practice_count(self):
        return 0

    def facts(self):
        return achievements.facts(self.served, self.first_ring, self.quick(), len(self.bakes()), self.practice_count(),
                                  any(n >= hints.RUNGS for n in self.rungs.values()))

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.current != FIRST:
            data["current"] = self.current
        if self.chapter != self.order["chapter"]:
            data["chapter"] = self.chapter
        work = {oid: pack_work(w) for oid, w in sorted(self.work.items()) if w != fresh_work(orders.BY_ID[oid])}
        if work:
            data["work"] = work
        for key in ("served", "first_ring"):
            if getattr(self, key):
                data[key] = list(getattr(self, key))
        if self.best:
            data["best"] = dict(sorted(self.best.items()))
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        if self.rungs:
            data["rungs"] = dict(sorted(self.rungs.items()))
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.__init__()
        current = data.get("current")
        if isinstance(current, str) and current in orders.BY_ID:
            self.current = current
        self.chapter = whole(data.get("chapter"), 0, len(orders.CHAPTERS) - 1, self.order["chapter"])
        raw = data.get("work") if isinstance(data.get("work"), dict) else {}
        for oid, packed in raw.items():
            if oid in orders.BY_ID:
                work = unpack_work(orders.BY_ID[oid], packed)
                if work is not None:
                    self.work[oid] = work
        self.served = _ids(data.get("served"), orders.BY_ID)
        self.first_ring = [oid for oid in _ids(data.get("first_ring"), orders.BY_ID) if oid in self.served]
        raw = data.get("best") if isinstance(data.get("best"), dict) else {}
        self.best = {oid: whole(n) for oid, n in raw.items() if oid in self.served and whole(n) is not None}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: whole(tally.get(key), default=0) for key in TALLY_KEYS}
        raw = data.get("rungs") if isinstance(data.get("rungs"), dict) else {}
        self.rungs = {oid: whole(n, 1, hints.RUNGS) for oid, n in raw.items() if oid in orders.BY_ID and whole(n, 1, hints.RUNGS)}
