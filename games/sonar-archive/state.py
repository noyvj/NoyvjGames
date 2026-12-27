"""Sonar Archive -- what the player has filed, the chart on the table, and how both are saved.

Only facts are kept (filed charts and their stars, the Drift count and what Drift charts added to the catalogue, and the marks on the chart in
hand); pictures, readings and achievements are worked out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import logic
import species
import waters

SCHEMA = 1
MAX_COUNT = 10 ** 9
RECENT_DRIFT = 12


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


def new_run(cid):
    return {"id": cid, "echo": 0, "water": 0, "sent": set(), "own": set(), "hinted": False, "checked": False,
            "rung": 0, "flag": 0, "last": None}


class State:
    def __init__(self):
        self.filed = {}                  # chart id -> {"silent": bool, "unaided": bool}
        self.drift_count = 0             # Drift charts filed (each number counts once while it is remembered)
        self.drift_recent = []           # the last numbers filed, newest last
        self.drift_species = set()       # catalogue entries met on Drift charts
        self.run = None                  # the chart on the table
        self.done = None                 # the chart just filed (shown until put away; never saved)

    # ---- the chart ------------------------------------------------------------------------------------------------------
    def start(self, cid):
        self.done = None
        self.run = new_run(cid)

    @property
    def chart(self):
        return waters.chart(self.run["id"]) if self.run else None

    def touched(self):
        run = self.run
        return bool(run and (run["echo"] or run["water"] or run["sent"] or run["own"]))

    def mark(self, cell, to):
        """Set a square to "echo", "water" or "clear". False when it is an instrument's square."""
        chart, run = self.chart, self.run
        bit = 1 << cell
        if chart["buoys"] & bit or cell in run["own"]:
            return False
        run["echo"] &= ~bit
        run["water"] &= ~bit
        if to != "clear":
            run[to] |= bit
        run["flag"] &= ~bit
        run["rung"] = 0
        return True

    def send(self, index):
        run = self.run
        run["sent"].add(index)
        run["last"] = ("given", index)
        run["rung"] = 0

    def ping(self, cell):
        """Sound a square of the player's own. What it hears settles that square."""
        chart, run = self.chart, self.run
        bit = 1 << cell
        run["own"].add(cell)
        run["last"] = ("own", cell)
        run["echo"] &= ~bit
        run["water"] &= ~bit
        run["echo" if chart["solution"] & bit else "water"] |= bit
        run["flag"] &= ~bit
        run["rung"] = 0
        return logic.reading(("s", cell), chart["solution"], chart["n"])

    def check_done(self):
        if not self.run or self.run["echo"] != self.chart["solution"]:
            return False
        self.finish()
        return True

    def finish(self):
        run, chart = self.run, self.chart
        cid = run["id"]
        silent, unaided = not run["own"], not (run["hinted"] or run["checked"])
        before = self.entries()
        first = False
        if cid in waters.CAMPAIGN:
            first = cid not in self.filed
            had = self.filed.get(cid, {})
            self.filed[cid] = {"silent": had.get("silent", False) or silent, "unaided": had.get("unaided", False) or unaided}
        else:
            code = waters.drift_code(cid)
            if code not in self.drift_recent:
                first = True
                self.drift_count = min(self.drift_count + 1, MAX_COUNT)
                self.drift_recent = (self.drift_recent + [code])[-RECENT_DRIFT:]
            self.drift_species.update(sp["id"] for sp, _m in chart["contacts"])
        self.done = {"id": cid, "first": first, "silent": silent, "unaided": unaided, "new": sorted(self.entries() - before, key=species.IDS.index)}
        self.run = None

    # ---- what follows from the facts ----------------------------------------------------------------------------------
    def entries(self):
        seen = set(self.drift_species)
        for cid in self.filed:
            seen.update(sp["id"] for sp, _m in waters.chart(cid)["contacts"])
        return seen

    def facts(self):
        return achievements.facts(self.filed, self.drift_count, self.entries())

    def next_chart(self):
        """The chart to offer next: the first not filed, then the first missing a star, then the first of all."""
        for cid in waters.IDS:
            if cid not in self.filed:
                return cid
        for cid in waters.IDS:
            if not (self.filed[cid]["silent"] and self.filed[cid]["unaided"]):
                return cid
        return waters.IDS[0]

    def next_drift(self):
        code = (max(self.drift_recent) if self.drift_recent else 0) + 1
        return code if code <= waters.MAX_DRIFT else 1

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.filed:
            data["filed"] = {cid: {k: True for k, v in s.items() if v} for cid, s in sorted(self.filed.items())}
        if self.drift_count:
            data["drift"] = {"count": self.drift_count, "recent": list(self.drift_recent), "species": sorted(self.drift_species)}
        if self.run:
            run = self.run
            out = {"id": run["id"]}
            for key in ("echo", "water"):
                if run[key]:
                    out[key] = list(logic.bits(run[key]))
            for key in ("sent", "own"):
                if run[key]:
                    out[key] = sorted(run[key])
            for key in ("hinted", "checked"):
                if run[key]:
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
        raw = data.get("filed") if isinstance(data.get("filed"), dict) else {}
        for cid, stars in raw.items():
            if cid in waters.CAMPAIGN and isinstance(stars, dict):
                self.filed[cid] = {"silent": stars.get("silent") is True, "unaided": stars.get("unaided") is True}
        drift = data.get("drift") if isinstance(data.get("drift"), dict) else {}
        for code in drift.get("recent") if isinstance(drift.get("recent"), list) else []:
            if whole(code, 1, waters.MAX_DRIFT) is not None and code not in self.drift_recent:
                self.drift_recent.append(code)
        self.drift_recent = self.drift_recent[-RECENT_DRIFT:]
        self.drift_count = max(whole(drift.get("count"), default=0), len(self.drift_recent))
        seen = drift.get("species") if isinstance(drift.get("species"), list) else []
        self.drift_species = {s for s in seen if isinstance(s, str) and s in species.BY_ID} if self.drift_count else set()
        self.run = _unpack_bench(data.get("bench"))


def _unpack_bench(data):
    """A chart saved part way. Anything that does not add up is left out (the catalogue is kept)."""
    if not isinstance(data, dict) or not waters.known(data.get("id")):
        return None
    chart = waters.chart(data["id"])
    n = chart["n"]
    run = new_run(data["id"])

    def numbers(key, high):
        values = data.get(key) if isinstance(data.get(key), list) else []
        return [v for v in values if whole(v, 0, high) is not None]

    run["own"] = {c for c in numbers("own", n * n - 1) if not chart["buoys"] >> c & 1}
    run["sent"] = set(numbers("sent", len(chart["instruments"]) - 1))
    for key in ("echo", "water"):
        for cell in numbers(key, n * n - 1):
            if not (chart["buoys"] | run["echo"] | run["water"]) >> cell & 1:
                run[key] |= 1 << cell
    for cell in run["own"]:                       # an own ping is something heard: it always says the truth
        key = "echo" if chart["solution"] >> cell & 1 else "water"
        run["echo"] &= ~(1 << cell)
        run["water"] &= ~(1 << cell)
        run[key] |= 1 << cell
    run["hinted"] = data.get("hinted") is True
    run["checked"] = data.get("checked") is True
    if run["echo"] == chart["solution"]:
        low = run["echo"] & -run["echo"]          # a filed chart is never saved on the table: leave one square to mark
        run["echo"] &= ~low
        run["own"].discard(low.bit_length() - 1)
    return run
