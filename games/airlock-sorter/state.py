"""Airlock Sorter -- what the player has done, the shift in progress, and how both are saved.

Only facts are kept (patches, counts and where the belt is); patches' art, achievements and goals are worked out from them. A fresh game saves
as {}, and load() checks every field on its own. No clock is read here: the page runs the countdown and tells the engine when it ran out."""

import achievements
import belt
import parcels
import shifts

SCHEMA = 1
MAX_COUNT = 10 ** 9
TALLY_KEYS = ("sorted", "practice", "missed", "recovered")


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class State:
    def __init__(self):
        self.patches = {}                # shift id -> {"star": bool, "timed": bool}
        self.tally = {key: 0 for key in TALLY_KEYS}
        self.streak = 0
        self.best_streak = 0
        self.missed_last = False
        self.attempts = {}               # shift id -> times started
        self.run = None                  # the shift on the belt
        self.summary = None              # the last finished shift (shown until the next one starts; never saved)

    # ---- a shift ---------------------------------------------------------------------------------------------------
    def start(self, shift_id, speed):
        attempt = min(self.attempts.get(shift_id, 0) + 1, MAX_COUNT)
        self.attempts[shift_id] = attempt
        self.summary = None
        self.run = {"shift": shift_id, "attempt": attempt, "index": 0, "right": 0, "misses": [], "relaxed": False, "hint": 0,
                    "waiting": "" if speed == "practice" else "ready"}

    @property
    def shift(self):
        return shifts.BY_ID[self.run["shift"]] if self.run else None

    @property
    def parcel(self):
        return belt.queue(self.run["shift"], self.run["attempt"])[self.run["index"]] if self.run else None

    def send(self, chosen, speed):
        """Send the parcel on the belt. `chosen` is a bin id, or None when the clock ran out. Returns (right, line index, parcel)."""
        run = self.run
        shift, parcel = self.shift, self.parcel
        line = parcels.line_for(shift["rules"], parcel)
        right = chosen == shift["rules"][line][1]
        if speed == "practice":
            run["relaxed"] = True
        if right:
            run["right"] += 1
            self.tally["sorted"] += 1
            if speed == "practice":
                self.tally["practice"] += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            if self.missed_last:
                self.tally["recovered"] += 1
            self.missed_last = False
        else:
            run["misses"].append([run["index"], chosen or ""])
            self.tally["missed"] += 1
            self.streak = 0
            self.missed_last = True
        run["index"] += 1
        run["hint"] = 0
        run["waiting"] = "" if right else "miss"
        if run["index"] >= belt.PER_SHIFT:
            self.finish()
        return right, line, parcel

    def finish(self):
        run = self.run
        had = self.patches.get(run["shift"], {})
        star = not run["misses"]
        timed = not run["relaxed"]
        self.patches[run["shift"]] = {"star": had.get("star", False) or star, "timed": had.get("timed", False) or timed}
        queue = belt.queue(run["shift"], run["attempt"])
        self.summary = {"shift": run["shift"], "right": run["right"], "total": belt.PER_SHIFT, "first": not had, "star": star, "timed": timed,
                        "misses": [(queue[i], chosen) for i, chosen in run["misses"]]}
        self.run = None

    # ---- what follows from the facts --------------------------------------------------------------------------------
    def facts(self):
        return achievements.facts(self.patches, self.tally, self.best_streak)

    def next_shift(self):
        """The shift to offer next: the first without a patch, then the first without a star, then the first of all."""
        for shift in shifts.SHIFTS:
            if shift["id"] not in self.patches:
                return shift["id"]
        for shift in shifts.SHIFTS:
            if not self.patches[shift["id"]]["star"]:
                return shift["id"]
        return shifts.SHIFTS[0]["id"]

    # ---- save ------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.patches:
            data["patches"] = {sid: {k: True for k, v in p.items() if v} for sid, p in sorted(self.patches.items())}
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        for key in ("streak", "best_streak"):
            if getattr(self, key):
                data[key] = getattr(self, key)
        if self.missed_last:
            data["missed_last"] = True
        if self.attempts:
            data["attempts"] = dict(sorted(self.attempts.items()))
        if self.run:
            run = self.run
            out = {"shift": run["shift"], "attempt": run["attempt"]}
            for key in ("index", "right", "relaxed"):
                if run[key]:
                    out[key] = run[key]
            if run["misses"]:
                out["misses"] = [list(m) for m in run["misses"]]
            data["run"] = out
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data, speed="normal"):
        data = data if isinstance(data, dict) else {}
        self.__init__()
        raw = data.get("patches") if isinstance(data.get("patches"), dict) else {}
        for sid, patch in raw.items():
            if sid in shifts.BY_ID and isinstance(patch, dict):
                self.patches[sid] = {"star": patch.get("star") is True, "timed": patch.get("timed") is True}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {key: whole(tally.get(key), default=0) for key in TALLY_KEYS}
        self.streak = whole(data.get("streak"), default=0)
        self.best_streak = max(whole(data.get("best_streak"), default=0), self.streak)
        self.missed_last = data.get("missed_last") is True
        raw = data.get("attempts") if isinstance(data.get("attempts"), dict) else {}
        self.attempts = {sid: whole(n, 1) for sid, n in raw.items() if sid in shifts.BY_ID and whole(n, 1) is not None}
        self.run = _unpack_run(data.get("run"), speed)


def _unpack_run(data, speed):
    """A shift saved half way. Anything that does not add up drops the run (patches and counts are kept)."""
    if not isinstance(data, dict) or data.get("shift") not in tuple(shifts.BY_ID):
        return None
    attempt = whole(data.get("attempt"), 1)
    index = whole(data.get("index", 0), 0, belt.PER_SHIFT - 1)
    if attempt is None or index is None:
        return None
    misses = []
    for item in data.get("misses") if isinstance(data.get("misses"), list) else []:
        if (isinstance(item, list) and len(item) == 2 and whole(item[0], 0, index - 1) is not None
                and item[1] in ("",) + parcels.BINS and item[0] not in [m[0] for m in misses]):
            misses.append([item[0], item[1]])
    right = whole(data.get("right", 0), 0, index)
    if right is None or right + len(misses) != index:
        right = index - len(misses)
    return {"shift": data["shift"], "attempt": attempt, "index": index, "right": right, "misses": misses, "relaxed": data.get("relaxed") is True,
            "hint": 0, "waiting": "" if speed == "practice" else "ready"}
