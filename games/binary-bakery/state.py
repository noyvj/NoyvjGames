"""Binary Bakery -- what the player has done, and how it is saved. Only facts are kept (which slips are served, the switches on the counter, counts);
everything else (bakes, goals, achievements) is worked out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import bakebook
import bits
import hints
import orders
import practice
import solver

SCHEMA = 1
MAX_COUNT = 10 ** 9
FIRST = orders.ALL[0]["id"]
TALLY_KEYS = ("flips", "rings", "practice")
SEEDS_KEPT = 5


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
        self.practice = None             # the Practice Counter: {"seed", "trays", "index", "on", "work", "rung"}
        self.seeds = []                  # practice codes used, newest first
        self.practice_full_hint = False  # all three hint steps opened on a practice slip

    # ---- the counter -----------------------------------------------------------------------------------------------
    @property
    def practising(self):
        return bool(self.practice and self.practice["on"])

    @property
    def order(self):
        if self.practising:
            return practice.order(self.practice["seed"], self.practice["trays"], self.practice["index"])
        return orders.BY_ID[self.current]

    def work_of(self, order):
        if order.get("practice"):
            return self.practice["work"] or fresh_work(order)
        return self.work.get(order["id"]) or fresh_work(order)

    def touch(self, order):
        if order.get("practice"):
            if self.practice["work"] is None:
                self.practice["work"] = fresh_work(order)
            return self.practice["work"]
        if order["id"] not in self.work:
            self.work[order["id"]] = fresh_work(order)
        return self.work[order["id"]]

    def clear(self):
        if self.practising:
            self.practice.update(work=None)
        else:
            self.work.pop(self.current, None)

    def rung_of(self, order):
        return self.practice["rung"] if order.get("practice") else self.rungs.get(order["id"], 0)

    def open_rung(self, order, rung):
        if order.get("practice"):
            self.practice["rung"] = rung
            self.practice_full_hint = self.practice_full_hint or rung >= hints.RUNGS
        else:
            self.rungs[order["id"]] = rung

    def start_practice(self, code, trays):
        """Start (or restart) the queue for a seed code at its first slip; the same code and size resume where they were."""
        same = self.practice and self.practice["seed"] == code and self.practice["trays"] == trays
        if same:
            self.practice["on"] = True
        else:
            self.practice = {"seed": code, "trays": trays, "index": 0, "on": True, "work": None, "rung": 0}
        self.seeds = ([code] + [s for s in self.seeds if s != code])[:SEEDS_KEPT]

    def next_practice(self):
        self.practice.update(index=min(self.practice["index"] + 1, practice.MAX_INDEX), work=None, rung=0)

    def serve(self, order, work):
        """Record a slip that is right. Returns True the first time."""
        work["done"] = True
        if order.get("practice"):
            self.tally["practice"] += 1
            return True
        oid = order["id"]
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
        return self.tally["practice"]

    def facts(self):
        return achievements.facts(self.served, self.first_ring, self.quick(), len(self.bakes()), self.practice_count(),
                                  self.practice_full_hint or any(n >= hints.RUNGS for n in self.rungs.values()))

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.current != FIRST:
            data["current"] = self.current
        if self.chapter != orders.BY_ID[self.current]["chapter"]:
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
        if self.practice:
            data["practice"] = self._pack_practice()
        if self.seeds:
            data["seeds"] = list(self.seeds)
        if self.practice_full_hint:
            data["practice_full_hint"] = True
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
        self.chapter = whole(data.get("chapter"), 0, len(orders.CHAPTERS) - 1, orders.BY_ID[self.current]["chapter"])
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
        self.practice = _unpack_practice(data.get("practice"))
        seeds = data.get("seeds") if isinstance(data.get("seeds"), list) else []
        for code in seeds:
            checked = practice.check_seed(code)
            if checked["ok"] and checked["seed"] not in self.seeds and len(self.seeds) < SEEDS_KEPT:
                self.seeds.append(checked["seed"])
        self.practice_full_hint = data.get("practice_full_hint") is True

    def _pack_practice(self):
        p = self.practice
        out = {"seed": p["seed"], "trays": p["trays"]}
        if p["index"]:
            out["index"] = p["index"]
        if p["on"]:
            out["on"] = True
        if p["rung"]:
            out["rung"] = p["rung"]
        if p["work"] and p["work"] != fresh_work(practice.order(p["seed"], p["trays"], p["index"])):
            out["work"] = pack_work(p["work"])
        return out


def _unpack_practice(data):
    if not isinstance(data, dict):
        return None
    checked = practice.check_seed(data.get("seed"))
    trays = data.get("trays")
    if not checked["ok"] or whole(trays) not in practice.TRAY_CHOICES:
        return None
    index = whole(data.get("index"), 0, practice.MAX_INDEX, 0)
    order = practice.order(checked["seed"], trays, index)
    return {"seed": checked["seed"], "trays": trays, "index": index, "on": data.get("on") is True, "rung": whole(data.get("rung"), 0, hints.RUNGS, 0),
            "work": unpack_work(order, data.get("work"))}
