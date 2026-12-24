"""Orbit Maths -- the Practice Pad's state: which seed, which sheet each stage is on, and how many practice sheets have been solved (practice always
counts). Only what differs from a fresh state is saved."""

import catalog
import gen
import seed

STAGES = len(catalog.STAGES)
MAX_NUMBER = 10 ** 6


def _int(value, low=0, high=MAX_NUMBER, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Practice:
    def __init__(self):
        self.seed = gen.DEFAULT_SEED
        self.number = [1] * STAGES       # the sheet each stage is on
        self.done = [0] * STAGES         # the sheet number last solved (0 = none)
        self.solved = 0

    def sheet(self, stage):
        return gen.sheet(self.seed, stage, self.number[stage])

    def is_done(self, stage):
        return self.done[stage] == self.number[stage]

    def advance(self, stage):
        self.number[stage] = min(MAX_NUMBER, self.number[stage] + 1)

    def record(self, stage):
        self.done[stage] = self.number[stage]
        self.solved = min(10 ** 9, self.solved + 1)

    def set_seed(self, text):
        """-> (ok, message). Starting a new seed starts its sheets from number 1; the solved count stays."""
        result = seed.validate(text, gen.GAME)
        if not result["ok"]:
            return False, result["message"]
        self.seed = result["seed"]
        self.number, self.done = [1] * STAGES, [0] * STAGES
        return True, "Practice seed %s: the sheets start again from number 1." % self.seed

    def new_seed(self):
        self.seed = seed.new_seed(gen.GAME)
        self.number, self.done = [1] * STAGES, [0] * STAGES
        return "New practice seed %s." % self.seed

    def to_dict(self):
        out = {}
        if self.seed != gen.DEFAULT_SEED:
            out["seed"] = self.seed
        if self.number != [1] * STAGES:
            out["number"] = list(self.number)
        if any(self.done):
            out["done"] = list(self.done)
        if self.solved:
            out["solved"] = self.solved
        return out

    def load(self, data):
        self.__init__()
        data = data if isinstance(data, dict) else {}
        if seed.validate(data.get("seed") or "", gen.GAME)["ok"]:
            self.seed = seed.validate(data["seed"], gen.GAME)["seed"]
        for key, attr, low in (("number", "number", 1), ("done", "done", 0)):
            raw = data.get(key)
            if isinstance(raw, list):
                values = getattr(self, attr)
                for i, v in enumerate(raw[:STAGES]):
                    values[i] = _int(v, low, default=values[i])
        self.solved = _int(data.get("solved"), 0, 10 ** 9, 0)
