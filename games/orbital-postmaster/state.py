"""Orbital Postmaster -- what has been delivered, the plan on the desk, and how both are saved.

Only facts are kept (delivered rounds and their seals, the stations met, the Night Post count and the plan in hand); previews, replays and
achievements are worked out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import maker
import network
import rounds
import sim

SCHEMA = 1
MAX_COUNT = 10 ** 9
RECENT_NIGHT = 12
CAMPAIGN = {r["id"]: r for r in rounds.ROUNDS}
IDS = tuple(r["id"] for r in rounds.ROUNDS)
_nights = {}


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def night_number(rid):
    if isinstance(rid, str) and rid.startswith("night-") and rid[6:].isdigit() and len(rid) <= 12 and rid[6] != "0":
        return whole(int(rid[6:]), 1, maker.MAX_NIGHT)
    return None


def known(rid):
    return isinstance(rid, str) and (rid in CAMPAIGN or night_number(rid) is not None)


def round_for(rid):
    if rid in CAMPAIGN:
        return CAMPAIGN[rid]
    number = night_number(rid)
    if number not in _nights:
        if len(_nights) > 8:
            _nights.clear()
        _nights[number] = maker.night(number)
    return _nights[number]


def new_bench(rid):
    return {"id": rid, "stops": [[round_for(rid)["home"], []]], "hinted": False, "failed": False, "rung": 0}


class State:
    def __init__(self):
        self.delivered = {}              # campaign round id -> {"thrifty": bool, "unaided": bool}
        self.met = set()                 # stations the tug has called at on a delivered round
        self.night_count = 0
        self.night_recent = []           # the last Night Post numbers delivered, newest last
        self.second = False              # a round delivered after a launch of it went wrong
        self.bench = None                # the plan on the desk
        self.done = None                 # the round just delivered (shown until put away; never saved)

    def start(self, rid):
        self.done = None
        self.bench = new_bench(rid)

    @property
    def round(self):
        return round_for(self.bench["id"]) if self.bench else None

    # ---- planning -----------------------------------------------------------------------------------------------------
    def go(self, station):
        stops = self.bench["stops"]
        if len(stops) > sim.MAX_HOPS or sim.lane_cost(self.round, stops[-1][0], station) is None:
            return False
        stops.append([station, []])
        self.bench["rung"] = 0
        return True

    def cut(self, keep):
        """Keep stops 0..keep and drop the rest."""
        del self.bench["stops"][keep + 1:]
        self.bench["rung"] = 0

    def toggle(self, index, pid):
        """Tick or untick a parcel to be loaded at stop `index`. False when that parcel does not wait at that station."""
        station, loads = self.bench["stops"][index]
        item = sim.parcel(self.round, pid)
        if item is None or item["from"] != station:
            return False
        if pid in loads:
            loads.remove(pid)
        else:
            loads.append(pid)
        self.bench["rung"] = 0
        return True

    # ---- launching ------------------------------------------------------------------------------------------------------
    def launch(self):
        """Fly the plan. Returns (frames, tug, success)."""
        rnd = self.round
        frames, tug = sim.run(rnd, self.bench["stops"])
        success = tug.all_done(rnd) and not frames[-1]["fail"]
        if success:
            self.finish(frames, tug)
        else:
            self.bench["failed"] = True
        return frames, tug, success

    def finish(self, frames, tug):
        bench, rnd = self.bench, self.round
        rid = bench["id"]
        thrifty, unaided = tug.spent <= rnd["par"], not bench["hinted"]
        before = set(self.met)
        self.met.update(f["at"] for f in frames)
        first = False
        number = night_number(rid)
        if number is None:
            first = rid not in self.delivered
            had = self.delivered.get(rid, {})
            self.delivered[rid] = {"thrifty": had.get("thrifty", False) or thrifty, "unaided": had.get("unaided", False) or unaided}
        elif number not in self.night_recent:
            first = True
            self.night_count = min(self.night_count + 1, MAX_COUNT)
            self.night_recent = (self.night_recent + [number])[-RECENT_NIGHT:]
        self.second = self.second or bench["failed"]
        self.done = {"id": rid, "first": first, "thrifty": thrifty, "unaided": unaided, "spent": tug.spent,
                     "new": [s for s in network.IDS if s in self.met - before]}
        self.bench = None

    # ---- what follows from the facts ----------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(self.delivered, self.met, self.night_count, self.second)

    def next_round(self):
        """The round to offer next: the first not delivered, then the first missing a seal, then the first of all."""
        for rid in IDS:
            if rid not in self.delivered:
                return rid
        for rid in IDS:
            if not (self.delivered[rid]["thrifty"] and self.delivered[rid]["unaided"]):
                return rid
        return IDS[0]

    def next_night(self):
        number = (max(self.night_recent) if self.night_recent else 0) + 1
        return number if number <= maker.MAX_NIGHT else 1

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.delivered:
            data["delivered"] = {rid: {k: True for k, v in s.items() if v} for rid, s in sorted(self.delivered.items())}
        if self.met:
            data["met"] = sorted(self.met)
        if self.night_count:
            data["night"] = {"count": self.night_count, "recent": list(self.night_recent)}
        if self.second:
            data["second"] = True
        if self.bench:
            bench = self.bench
            out = {"id": bench["id"], "stops": [[s, list(l)] for s, l in bench["stops"]]}
            for key in ("hinted", "failed"):
                if bench[key]:
                    out[key] = True
            data["bench"] = out
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.__init__()
        raw = data.get("delivered") if isinstance(data.get("delivered"), dict) else {}
        for rid, seals in raw.items():
            if rid in CAMPAIGN and isinstance(seals, dict):
                self.delivered[rid] = {"thrifty": seals.get("thrifty") is True, "unaided": seals.get("unaided") is True}
        met = data.get("met") if isinstance(data.get("met"), list) else []
        self.met = {s for s in met if isinstance(s, str) and s in network.BY_ID}
        night = data.get("night") if isinstance(data.get("night"), dict) else {}
        for number in night.get("recent") if isinstance(night.get("recent"), list) else []:
            if whole(number, 1, maker.MAX_NIGHT) is not None and number not in self.night_recent:
                self.night_recent.append(number)
        self.night_recent = self.night_recent[-RECENT_NIGHT:]
        self.night_count = max(whole(night.get("count"), default=0), len(self.night_recent))
        self.second = data.get("second") is True
        self.bench = _unpack_bench(data.get("bench"))


def _unpack_bench(data):
    """A plan saved part way. The first stop that does not add up, and everything after it, is left out."""
    if not isinstance(data, dict) or not known(data.get("id")):
        return None
    bench = new_bench(data["id"])
    rnd = round_for(data["id"])
    stops = []
    for entry in data.get("stops") if isinstance(data.get("stops"), list) else []:
        if len(stops) > sim.MAX_HOPS or not (isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], str)):
            break
        station, loads = entry
        if (not stops and station != rnd["home"]) or (stops and sim.lane_cost(rnd, stops[-1][0], station) is None):
            break
        clean = []
        for pid in loads if isinstance(loads, list) else []:
            item = sim.parcel(rnd, pid) if whole(pid, 0, 20) is not None else None
            if item and item["from"] == station and pid not in clean:
                clean.append(pid)
        stops.append([station, clean])
    if stops:
        bench["stops"] = stops
    bench["hinted"] = data.get("hinted") is True
    bench["failed"] = data.get("failed") is True
    return bench
