"""Circuit Playground -- what is kept: the board (as compact text), what has been found and done, and nothing else. Loading is
defensive: a save from elsewhere can never make the game raise."""

import board as boards
import parts

MAX_SIGNATURES = 1500


def _strings(value, allowed, limit=200):
    if not isinstance(value, (list, tuple)):
        return set()
    return {v for v in value[:limit] if isinstance(v, str) and v in allowed}


class Bench:
    FLAGS = ("lamp_lit", "too_much_seen", "too_much_pending", "too_much_fixed", "charged")

    def __init__(self):
        self.board = boards.Board()
        self.met, self.jobs, self.found, self.helped, self.flags = set(), set(), set(), set(), set()
        self.hints = {}                      # job id -> highest rung asked
        self.built = []                      # fingerprints of boards that carried a current, oldest first
        self.job = None                      # the job being worked on

    def to_dict(self):
        return {"v": 1, "board": self.board.to_text(), "met": sorted(self.met), "jobs": sorted(self.jobs), "found": sorted(self.found),
                "helped": sorted(self.helped), "flags": sorted(self.flags), "hints": dict(sorted(self.hints.items())),
                "built": list(self.built), "job": self.job}

    def load(self, data, job_ids=(), discovery_ids=()):
        self.__init__()
        if not isinstance(data, dict):
            return
        self.board = boards.from_text(data.get("board"))
        for p in self.board.of("button"):
            p.closed = False                 # a push button is never held after loading
        self.met = _strings(data.get("met"), set(parts.ORDER))
        self.jobs = _strings(data.get("jobs"), set(job_ids))
        self.found = _strings(data.get("found"), set(discovery_ids))
        self.helped = _strings(data.get("helped"), set(job_ids))
        self.flags = _strings(data.get("flags"), set(self.FLAGS))
        hints = data.get("hints")
        if isinstance(hints, dict):
            self.hints = {k: v for k, v in hints.items() if k in job_ids and type(v) is int and 1 <= v <= 3}
        built = data.get("built")
        if isinstance(built, list):
            self.built = [b for b in built[:MAX_SIGNATURES] if type(b) is int]
        self.job = data.get("job") if data.get("job") in job_ids else None
