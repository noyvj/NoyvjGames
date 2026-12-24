"""Anomaly Catalogue -- what a player has done, and how it is saved.

Everything that counts only goes up: filed entries, taps, compares, lens uses and the rooms where a hint was opened. Nothing can be lost."""

import achievements
import rooms

SCHEMA = 1
MAX_COUNT = 10 ** 7
ANSWER_RUNG = 3


def _int(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class State:
    def __init__(self):
        self.current = rooms.ORDER[0]
        self.filed = {}            # room id -> [anomaly ids] in the order they were filed
        self.taps = 0
        self.compares = 0
        self.lens = 0
        self.hinted = set()        # rooms where any hint rung was opened
        self.rungs = {}            # room id -> hint rungs open now

    # ---- reading -------------------------------------------------------------------------------------------------------
    def is_filed(self, rid, aid):
        return aid in self.filed.get(rid, ())

    def found(self, rid):
        return len(self.filed.get(rid, ()))

    def surveyed(self, rid):
        return self.found(rid) >= len(rooms.anomalies(rid))

    def next_unfiled(self, rid):
        return next((a for a in rooms.anomalies(rid) if not self.is_filed(rid, a["id"])), None)

    def floor_done(self, floor):
        return sum(1 for rid in rooms.on_floor(floor) if self.surveyed(rid))

    def floor_open(self, floor):
        """The Lobby is open; each floor above opens when 3 of 4 rooms below are surveyed. Once open it stays open."""
        return all(self.floor_done(f) >= rooms.OPEN_AT for f in range(1, floor)) or any(self.filed.get(rid) for rid in rooms.on_floor(floor))

    def room_open(self, rid):
        return self.floor_open(rooms.BY_ID[rid]["floor"])

    def entries(self):
        return [a for a in rooms.everything() if self.is_filed(a["room"], a["id"])]

    def facts(self):
        entries = self.entries()
        surveyed = [rid for rid in rooms.ORDER if self.surveyed(rid)]
        return achievements.facts(len(entries), {a["kind"] for a in entries}, surveyed, self.hinted, self.lens,
                                  {rooms.BY_ID[a["room"]]["floor"] for a in entries})

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        """Only what differs from a fresh survey is written, so old and new saves stay compatible. A fresh game saves as {}."""
        data = {}
        if self.current != rooms.ORDER[0]:
            data["current"] = self.current
        filed = {r: list(v) for r, v in self.filed.items() if v}
        if filed:
            data["filed"] = filed
        for key in ("taps", "compares", "lens"):
            if getattr(self, key):
                data[key] = getattr(self, key)
        if self.hinted:
            data["hinted"] = sorted(self.hinted)
        rungs = {r: n for r, n in self.rungs.items() if n}
        if rungs:
            data["rungs"] = rungs
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned        # written for the hub's dashboard, never read back (load has no line for it)
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        """Take a saved dict, checking every field on its own, so a damaged or hand-edited save can never crash the survey."""
        self.__init__()
        data = data if isinstance(data, dict) else {}
        filed = data.get("filed")
        for rid, ids in (filed.items() if isinstance(filed, dict) else []):
            if rid not in rooms.BY_ID or not isinstance(ids, list):
                continue
            real = {a["id"] for a in rooms.anomalies(rid)}
            kept = []
            for aid in ids[:100]:
                if isinstance(aid, str) and aid in real and aid not in kept:
                    kept.append(aid)
            if kept:
                self.filed[rid] = kept
        for key in ("taps", "compares", "lens"):
            setattr(self, key, _int(data.get(key), 0, MAX_COUNT, 0))
        hinted = data.get("hinted")
        if isinstance(hinted, list):
            self.hinted = {r for r in hinted if isinstance(r, str) and r in rooms.BY_ID}
        rungs = data.get("rungs")
        for rid, n in (rungs.items() if isinstance(rungs, dict) else []):
            if rid in rooms.BY_ID and _int(n, 1, ANSWER_RUNG):
                self.rungs[rid] = n
        current = data.get("current")
        if current in rooms.ORDER and self.room_open(current):
            self.current = current
