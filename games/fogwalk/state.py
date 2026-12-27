"""Fogwalk -- what the player has done and how it is saved.

Only facts are kept (the lanterns standing, what has been charted, what has been catalogued and the marks); light, pictures and achievements are
worked out from them. A fresh game saves as {}, and load() checks every field on its own. Sets of squares are saved as hex text: a 9 by 9 valley
has 81 squares, too many bits for a JavaScript number."""

import achievements
import landmarks
import planner
import terrain
import world

SCHEMA = 1
MAX_COUNT = 10 ** 9
RECENT_WALKS = 12


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def new_run():
    return {"lamps": [], "pins": set(), "moves": 0, "found": set(), "hinted": False, "seen": 0}


class State:
    def __init__(self):
        self.current = None              # the valley on screen
        self.runs = {}                   # campaign valley id -> the visit (lanterns, moves, found)
        self.mapped = {}                 # campaign valley id -> squares ever lit
        self.catalogue = set()           # landmark ids
        self.stars = {}                  # campaign valley id -> {"light", "unaided"}; present once the valley has been catalogued
        self.walk = None                 # (number, visit) of the Night walk in hand
        self.walk_count = 0
        self.walk_recent = []
        self.rung = 0                    # suggestion ladder (never saved)
        self.target = None
        self.said = ""

    # ---- the visit ------------------------------------------------------------------------------------------------------
    @property
    def run(self):
        if self.current in world.CAMPAIGN:
            return self.runs.get(self.current)
        if self.walk and self.current == "n-%d" % self.walk[0]:
            return self.walk[1]
        return None

    @property
    def valley(self):
        return world.valley(self.current) if self.run is not None else None

    def seen(self):
        """What the current valley's map holds."""
        return self.mapped.get(self.current, 0) if self.current in world.CAMPAIGN else self.run["seen"]

    def start(self, vid):
        self.current = vid
        self.rung, self.target, self.said = 0, None, ""
        code = world.walk_code(vid)
        if code is None:
            self.runs.setdefault(vid, new_run())
        elif not self.walk or self.walk[0] != code:
            self.walk = (code, new_run())
        return self.look()

    def again(self):
        """Walk the valley again: the lanterns come back, the map, catalogue and marks stay."""
        old = self.run
        fresh = new_run()
        fresh["seen"] = old["seen"]
        if self.current in world.CAMPAIGN:
            self.runs[self.current] = fresh
        else:
            self.walk = (self.walk[0], fresh)
        self.rung, self.target, self.said = 0, None, ""
        return self.look()

    def spare(self):
        return self.valley["lanterns"] - len(self.run["lamps"])

    def place(self, cell):
        """Set a lantern down. Returns "" or why it cannot be done."""
        run, valley = self.run, self.valley
        if not terrain.standable(valley) >> cell & 1:
            return "A lantern cannot stand there."
        if cell in run["lamps"]:
            return "A lantern already stands there."
        lamps = run["lamps"]
        if self.spare() > 0:
            if not terrain.lit(valley, lamps) >> cell & 1:
                return "That square is still in the fog."
        else:
            old = next((c for c in lamps if c not in run["pins"] and terrain.lit(valley, [d for d in lamps if d != c]) >> cell & 1), None)
            if old is None:
                return ("That square is still in the fog." if not terrain.lit(valley, lamps) >> cell & 1
                        else "No lantern can come: each one is kept, or is the only light there.")
            lamps.remove(old)
        lamps.append(cell)
        run["moves"] = min(run["moves"] + 1, MAX_COUNT)
        return ""

    def lift(self, cell):
        if cell not in self.run["lamps"]:
            return "No lantern stands there."
        self.run["lamps"].remove(cell)
        self.run["pins"].discard(cell)
        return ""

    def pin(self, cell):
        if cell not in self.run["lamps"]:
            return "No lantern stands there."
        self.run["pins"] ^= {cell}
        return ""

    def look(self):
        """Chart the light and catalogue what shows. Returns {"new": [ids], "done": bool, "charted": bool}."""
        run, valley = self.run, self.valley
        light = terrain.lit(valley, run["lamps"])
        campaign = self.current in world.CAMPAIGN
        could = world.can_map(self.current)
        before = self.seen() & could == could
        if campaign:
            self.mapped[self.current] = self.mapped.get(self.current, 0) | light
        else:
            run["seen"] |= light
        new = [m["id"] for m in valley["marks"] if m["id"] not in run["found"] and terrain.seen_by_rule(valley, run["lamps"], m, light)]
        run["found"].update(new)
        fresh = []
        done = bool(new) and len(run["found"]) == len(valley["marks"])
        if campaign:
            fresh = [i for i in new if i not in self.catalogue]
            self.catalogue.update(new)
            if done:
                had = self.stars.get(self.current, {})
                self.stars[self.current] = {"light": had.get("light", False) or run["moves"] <= valley["par"],
                                            "unaided": had.get("unaided", False) or not run["hinted"]}
        elif done:
            code = self.walk[0]
            if code not in self.walk_recent:
                self.walk_count = min(self.walk_count + 1, MAX_COUNT)
                self.walk_recent = (self.walk_recent + [code])[-RECENT_WALKS:]
        return {"new": new, "first": fresh, "done": done, "charted": not before and self.seen() & could == could}

    # ---- suggestions -----------------------------------------------------------------------------------------------------
    def aim(self):
        """The landmark the suggestions are about: the one chosen before, else the nearest unfound."""
        valley, found = self.valley, self.run["found"]
        ids = [m["id"] for m in valley["marks"]]
        if self.target not in ids or self.target in found:
            mark = planner.nearest(valley, found)
            new = mark["id"] if mark else None
            if new != self.target:                        # a new aim starts the ladder again
                self.target, self.rung = new, 0
        return next((m for m in valley["marks"] if m["id"] == self.target), None)

    # ---- what follows from the facts -------------------------------------------------------------------------------------
    def charted(self):
        return {v for v in world.IDS if v in self.mapped and self.mapped[v] & world.can_map(v) == world.can_map(v)}

    def facts(self):
        return achievements.facts(self.catalogue, self.stars, self.charted(), self.walk_count)

    def next_valley(self):
        for vid in world.IDS:
            if vid not in self.stars:
                return vid
        left = [v for v in world.IDS if v not in self.charted()]
        return left[0] if left else world.IDS[0]

    def next_walk(self):
        high = max(self.walk_recent + ([self.walk[0]] if self.walk else []), default=0)
        if self.walk and self.walk[0] not in self.walk_recent:
            return self.walk[0]
        return high + 1 if high < world.MAX_WALK else 1

    # ---- save -------------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        runs = {v: _pack(r) for v, r in sorted(self.runs.items())}
        runs = {v: r for v, r in runs.items() if r}
        if runs:
            data["runs"] = runs
        if self.mapped:
            data["mapped"] = {v: "%x" % m for v, m in sorted(self.mapped.items()) if m}
        if self.catalogue:
            data["catalogue"] = [i for i in landmarks.IDS if i in self.catalogue]
        if self.stars:
            data["stars"] = {v: {k: True for k, on in s.items() if on} for v, s in sorted(self.stars.items())}
        if self.walk:
            data["walk"] = dict(_pack(self.walk[1]), code=self.walk[0], seen="%x" % self.walk[1]["seen"])
        if self.walk_count:
            data["walks"] = {"count": self.walk_count, "recent": list(self.walk_recent)}
        if self.current and (self.current in data.get("runs", {}) or (self.walk and self.current == "n-%d" % self.walk[0])):
            data["current"] = self.current
        earned = achievements.earned(self.facts())
        if earned:
            data["achievements_earned"] = earned          # written for the hub's dashboard, never read back
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.__init__()

        def table(key):
            return data[key] if isinstance(data.get(key), dict) else {}

        def listed(holder, key):
            return holder[key] if isinstance(holder.get(key), list) else []

        for vid, text in table("mapped").items():
            if vid in world.CAMPAIGN:
                mask = _mask(text) & world.can_map(vid)
                if mask:
                    self.mapped[vid] = mask
        self.catalogue = {i for i in listed(data, "catalogue") if isinstance(i, str) and i in landmarks.BY_ID}
        for vid, stars in table("stars").items():
            ids = {m["id"] for m in world.CAMPAIGN[vid]["marks"]} if vid in world.CAMPAIGN else set()
            if ids and ids <= self.catalogue and isinstance(stars, dict):
                self.stars[vid] = {"light": stars.get("light") is True, "unaided": stars.get("unaided") is True}
        for vid, raw in table("runs").items():
            if vid in world.CAMPAIGN and isinstance(raw, dict):
                run = _unpack(world.CAMPAIGN[vid], raw)
                run["found"] &= self.catalogue
                if _pack(run):
                    self.runs[vid] = run
        walk = table("walk")
        code = whole(walk.get("code"), 1, world.MAX_WALK)
        if code is not None:
            vid = "n-%d" % code
            run = _unpack(world.valley(vid), walk)
            run["seen"] = _mask(walk.get("seen")) & world.can_map(vid)
            self.walk = (code, run)
        walks = table("walks")
        for number in listed(walks, "recent"):
            if whole(number, 1, world.MAX_WALK) is not None and number not in self.walk_recent:
                self.walk_recent.append(number)
        self.walk_recent = self.walk_recent[-RECENT_WALKS:]
        self.walk_count = max(whole(walks.get("count"), default=0), len(self.walk_recent))
        current = data.get("current")
        if isinstance(current, str) and (current in self.runs or (self.walk and current == "n-%d" % self.walk[0])):
            self.current = current
            self.look()                    # the light the lanterns give is charted again


def _mask(text):
    if not isinstance(text, str) or not 0 < len(text) <= 32 or any(c not in "0123456789abcdef" for c in text):
        return 0
    return int(text, 16)


def _pack(run):
    out = {}
    if run["lamps"]:
        out["lamps"] = list(run["lamps"])
    if run["pins"]:
        out["pins"] = sorted(run["pins"])
    if run["moves"]:
        out["moves"] = run["moves"]
    if run["found"]:
        out["found"] = sorted(run["found"], key=landmarks.IDS.index)
    if run["hinted"]:
        out["hinted"] = True
    return out


def _unpack(valley, data):
    """A visit saved part way. Anything that does not add up is left out."""
    run = new_run()
    free = terrain.standable(valley)

    def listed(key):
        return data[key] if isinstance(data.get(key), list) else []

    for cell in listed("lamps"):
        if len(run["lamps"]) < valley["lanterns"] and whole(cell, 0, len(valley["ground"]) - 1) is not None and free >> cell & 1 and cell not in run["lamps"]:
            run["lamps"].append(cell)
    run["pins"] = {c for c in listed("pins") if whole(c) is not None and c in run["lamps"]}
    run["moves"] = max(whole(data.get("moves"), default=0), 0)
    ids = {m["id"] for m in valley["marks"]}
    run["found"] = {i for i in listed("found") if isinstance(i, str) and i in ids}
    run["hinted"] = data.get("hinted") is True
    return run
