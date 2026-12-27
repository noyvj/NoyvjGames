"""Salvage Yard -- what the player has done, the job on the bench, and how both are saved.

Only facts are kept (the shelf, the Odd Lot count, parts met on Odd Lots and the bench); art, logs, the catalogue and achievements are worked
out from them. A fresh game saves as {}, and load() checks every field on its own."""

import achievements
import build
import jobs
import parts
import solver

SCHEMA = 1
MAX_COUNT = 10 ** 9
RECENT_ODD = 12
TO = ("keep", "scrap")


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class State:
    def __init__(self):
        self.shelf = {}                  # job id -> {"tidy": bool, "unaided": bool}
        self.odd_count = 0               # Odd Lots restored (each code counts once while it is remembered)
        self.odd_recent = []             # the last codes restored, newest last
        self.odd_parts = set()           # "kind:part" keys met on Odd Lots
        self.run = None                  # the job on the bench
        self.done = None                 # the machine just restored (shown until put away; never saved)

    # ---- the bench ---------------------------------------------------------------------------------------------------
    def start(self, jid):
        self.done = None
        self.run = {"job": jid, "sorted": {}, "fitted": [], "slips": 0, "hinted": False, "rung": 0}

    @property
    def job(self):
        return build.build(self.run["job"]) if self.run else None

    @property
    def phase(self):
        if not self.run:
            return ""
        return "sort" if len(self.run["sorted"]) < len(self.job["pile"]) else "fit"

    def sort(self, index, to):
        """Send pile part `index` to the tray or the scrap crate. False when that is the wrong place (counted as a slip)."""
        item = self.job["pile"][index]
        if (to == "keep") != bool(item["part"]):
            self.run["slips"] = min(self.run["slips"] + 1, MAX_COUNT)
            return False
        self.run["sorted"][index] = to
        self.run["rung"] = 0
        return True

    def fit(self, part):
        """Fit a part from the tray. Returns None, or (reason, other part) when a line on the sheet refuses it."""
        job = self.job
        refused = solver.check(part, self.run["fitted"], job["needs"], job["follow"])
        if refused:
            if refused[0] != "already":
                self.run["slips"] = min(self.run["slips"] + 1, MAX_COUNT)
            return refused
        self.run["fitted"].append(part)
        self.run["rung"] = 0
        if len(self.run["fitted"]) == len(job["parts"]):
            self.finish()
        return None

    def unfit(self):
        if not self.run or not self.run["fitted"]:
            return None
        self.run["rung"] = 0
        return self.run["fitted"].pop()

    def finish(self):
        run, job = self.run, self.job
        jid = run["job"]
        tidy, unaided = not run["slips"], not run["hinted"]
        first = False
        if jid in jobs.BY_ID:
            first = jid not in self.shelf
            had = self.shelf.get(jid, {})
            self.shelf[jid] = {"tidy": had.get("tidy", False) or tidy, "unaided": had.get("unaided", False) or unaided}
        else:
            code = int(jid[len(build.ODD_PREFIX):])
            if code not in self.odd_recent:
                first = True
                self.odd_count = min(self.odd_count + 1, MAX_COUNT)
                self.odd_recent = (self.odd_recent + [code])[-RECENT_ODD:]
            self.odd_parts.update("%s:%s" % (job["kind"], p["id"]) for p in job["parts"])
        self.done = {"job": jid, "first": first, "tidy": tidy, "unaided": unaided}
        self.run = None

    # ---- what follows from the facts ----------------------------------------------------------------------------------
    def seen_parts(self):
        seen = set(self.odd_parts)
        for jid in self.shelf:
            job = jobs.BY_ID[jid]
            seen.update("%s:%s" % (job["kind"], pid) for pid in job["parts"])
        return seen

    def facts(self):
        return achievements.facts(self.shelf, self.odd_count, self.seen_parts())

    def next_job(self):
        """The job to offer next: the first not on the shelf, then the first missing a star, then the first of all."""
        for job in jobs.JOBS:
            if job["id"] not in self.shelf:
                return job["id"]
        for job in jobs.JOBS:
            if not (self.shelf[job["id"]]["tidy"] and self.shelf[job["id"]]["unaided"]):
                return job["id"]
        return jobs.JOBS[0]["id"]

    def next_odd(self):
        code = (max(self.odd_recent) if self.odd_recent else 0) + 1
        return code if code <= build.MAX_ODD else 1

    # ---- save ----------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.shelf:
            data["shelf"] = {jid: {k: True for k, v in s.items() if v} for jid, s in sorted(self.shelf.items())}
        if self.odd_count:
            data["odd"] = {"count": self.odd_count, "recent": list(self.odd_recent), "parts": sorted(self.odd_parts)}
        if self.run:
            run = self.run
            out = {"job": run["job"]}
            if run["sorted"]:
                out["sorted"] = sorted(run["sorted"])
            for key in ("fitted", "slips", "hinted"):
                if run[key]:
                    out[key] = list(run[key]) if key == "fitted" else run[key]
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
        raw = data.get("shelf") if isinstance(data.get("shelf"), dict) else {}
        for jid, stars in raw.items():
            if jid in jobs.BY_ID and isinstance(stars, dict):
                self.shelf[jid] = {"tidy": stars.get("tidy") is True, "unaided": stars.get("unaided") is True}
        odd = data.get("odd") if isinstance(data.get("odd"), dict) else {}
        recent = odd.get("recent") if isinstance(odd.get("recent"), list) else []
        for code in recent:
            if whole(code, 1, build.MAX_ODD) is not None and code not in self.odd_recent:
                self.odd_recent.append(code)
        self.odd_recent = self.odd_recent[-RECENT_ODD:]
        self.odd_count = max(whole(odd.get("count"), default=0), len(self.odd_recent))
        known = odd.get("parts") if isinstance(odd.get("parts"), list) else []
        self.odd_parts = {k for k in known if isinstance(k, str) and k in parts.ALL_KEYS} if self.odd_count else set()
        self.run = _unpack_bench(data.get("bench"))


def _unpack_bench(data):
    """A machine saved half built. Anything that does not add up is left out (the shelf is kept)."""
    if not isinstance(data, dict) or not build.known(data.get("job")):
        return None
    job = build.build(data["job"])
    run = {"job": data["job"], "sorted": {}, "fitted": [], "slips": whole(data.get("slips", 0), default=0), "hinted": data.get("hinted") is True,
           "rung": 0}
    for index in data.get("sorted") if isinstance(data.get("sorted"), list) else []:
        if whole(index, 0, len(job["pile"]) - 1) is not None:
            run["sorted"][index] = "keep" if job["pile"][index]["part"] else "scrap"
    if len(run["sorted"]) == len(job["pile"]):
        for part in data.get("fitted") if isinstance(data.get("fitted"), list) else []:
            if not isinstance(part, str) or part not in job["needs"] or solver.check(part, run["fitted"], job["needs"], job["follow"]):
                break
            run["fitted"].append(part)
        if len(run["fitted"]) == len(job["parts"]):
            run["fitted"].pop()          # a finished machine is never saved half built: leave the last part to fit
    return run
