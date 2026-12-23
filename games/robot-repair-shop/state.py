"""The shop's memory and its save format. Only what differs from a fresh game is written, so a fresh game saves as {} and every field is checked
on its own when a save is read back (a bad field falls back to its default)."""

import friends
import robots
import rules

SCHEMA = 1
MAX_COUNT = 10 ** 9
MAX_LOG = 120
TALLY_KEYS = ("probes", "rewires", "tests", "restarts", "hints")


def whole(value, low=0, high=MAX_COUNT, default=None):
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        return default
    return value


class Attempt:
    """The bench as it stands for one robot."""

    def __init__(self, robot):
        self.cables, self.parts = robot.arrival()
        self.log = []                                           # probes: {"c": [command,...], "r": [[[port, part],...],...]}
        self.probes = 0
        self.rewires = 0
        self.fails = 0
        self.helped = False                                     # a hint that shows wiring was opened on this attempt
        self.rung = 0                                           # hint rungs opened (0 to 3)
        self.listened = None                                    # the port heard with the Stethoscope
        self.arrival_cables = robot.arrival()[0]

    def pristine(self):
        return not (self.log or self.probes or self.rewires or self.fails or self.helped or self.rung or self.listened is not None
                    or any(self.parts) or self.cables != self.arrival_cables)

    def to_dict(self):
        data = {}
        if self.cables != self.arrival_cables:
            data["c"] = [list(c) for c in self.cables]
        if any(self.parts):
            data["p"] = [{str(port): part for port, part in sorted(bay.items())} for bay in self.parts]
        if self.log:
            data["log"] = self.log
        for key, value in (("n", self.probes), ("w", self.rewires), ("x", self.fails)):
            if value:
                data[key] = value
        if self.helped:
            data["h"] = 1
        if self.rung:
            data["r"] = self.rung
        if self.listened is not None:
            data["l"] = self.listened
        return data


def _clean_cables(raw, robot):
    if not isinstance(raw, list) or len(raw) != len(robot.bays):
        return None
    if not all(rules.is_permutation(c, robot.n) for c in raw):
        return None
    return [list(c) for c in raw]


def _clean_parts(raw, robot):
    out = [{} for _ in robot.bays]
    if not isinstance(raw, list) or len(raw) != len(robot.bays):
        return out
    left = robot.bin()
    for k, bay in enumerate(raw):
        if not isinstance(bay, dict):
            continue
        for key, part in sorted(bay.items()):
            port = int(key) if isinstance(key, str) and key.isdigit() and len(key) == 1 else None
            if port is not None and port < robot.n and isinstance(part, str) and left.get(part, 0) > 0:
                out[k][port] = part
                left[part] -= 1
    return out


def _clean_entry(entry, robot):
    if not isinstance(entry, dict):
        return None
    commands, rows = entry.get("c"), entry.get("r")
    if not isinstance(commands, list) or not isinstance(rows, list) or not 1 <= len(commands) <= 2 or len(rows) != len(commands):
        return None
    if any(whole(c, 0, robot.n - 1) is None for c in commands) or len(set(commands)) != len(commands):
        return None
    for steps in rows:
        if not isinstance(steps, list) or not 1 <= len(steps) <= len(robot.bays):
            return None
        for step in steps:
            if (not isinstance(step, list) or len(step) != 2 or whole(step[0], 0, robot.n - 1) is None
                    or not (step[1] == "" or step[1] in rules.PARTS)):
                return None
    return {"c": list(commands), "r": [[list(s) for s in steps] for steps in rows]}


def clean_attempt(raw, robot):
    attempt = Attempt(robot)
    if not isinstance(raw, dict):
        return attempt
    attempt.cables = _clean_cables(raw.get("c"), robot) or attempt.cables
    attempt.parts = _clean_parts(raw.get("p"), robot)
    log = raw.get("log") if isinstance(raw.get("log"), list) else []
    attempt.log = [e for e in (_clean_entry(e, robot) for e in log[-MAX_LOG:]) if e]
    attempt.probes = whole(raw.get("n"), default=0)
    attempt.rewires = whole(raw.get("w"), default=0)
    attempt.fails = whole(raw.get("x"), default=0)
    attempt.helped = raw.get("h") == 1
    attempt.rung = whole(raw.get("r"), 1, 3, 0)
    attempt.listened = whole(raw.get("l"), 0, robot.n - 1)
    return attempt


def ids_in(raw):
    """The robot ids of a saved list, in shop order, unknown ones dropped."""
    got = set(x for x in raw if isinstance(x, str)) if isinstance(raw, list) else set()
    return [i for i in robots.ORDER if i in got]


class Shop:
    def __init__(self):
        self.current = robots.ORDER[0]
        self.attempts = {}                                      # robot id -> Attempt
        self.fixed = set()
        self.tags = set()                                       # fixed within par, on a first clean Test Rig run, with no wiring hint
        self.clean = set()                                      # fixed on the first Test Rig run
        self.tally = {k: 0 for k in TALLY_KEYS}
        self.queue = []                                         # fixed robots that will visit after the next repair (oldest first)
        self.door = []                                          # visitors waiting at the door
        self.gifts = set()                                      # robots whose gift you have

    # ---- the bench ---------------------------------------------------------------------------------------------------------------------------
    @property
    def robot(self):
        return robots.BY_ID[self.current]

    @property
    def attempt(self):
        if self.current not in self.attempts:
            self.attempts[self.current] = Attempt(self.robot)
        return self.attempts[self.current]

    # ---- save --------------------------------------------------------------------------------------------------------------------------------
    def to_dict(self):
        data = {}
        if self.current != robots.ORDER[0]:
            data["cur"] = self.current
        attempts = {}
        for rid in robots.ORDER:
            if rid in self.attempts and not self.attempts[rid].pristine():
                attempts[rid] = self.attempts[rid].to_dict()
        if attempts:
            data["attempts"] = attempts
        if self.queue:
            data["queue"] = list(self.queue)
        for name in ("fixed", "tags", "clean", "door", "gifts"):
            value = [i for i in robots.ORDER if i in getattr(self, name)]
            if value:
                data[name] = value
        tally = {k: v for k, v in self.tally.items() if v}
        if tally:
            data["tally"] = tally
        if data:
            data["schema"] = SCHEMA
        return data

    def load(self, data):
        data = data if isinstance(data, dict) else {}
        self.fixed = set(ids_in(data.get("fixed")))
        self.tags = set(ids_in(data.get("tags"))) & self.fixed
        self.clean = set(ids_in(data.get("clean"))) & self.fixed
        raw = data.get("attempts") if isinstance(data.get("attempts"), dict) else {}
        self.attempts = {rid: clean_attempt(raw[rid], robots.BY_ID[rid]) for rid in robots.ORDER if rid in raw}
        tally = data.get("tally") if isinstance(data.get("tally"), dict) else {}
        self.tally = {k: whole(tally.get(k), default=0) for k in TALLY_KEYS}
        queue = data.get("queue") if isinstance(data.get("queue"), list) else []
        self.queue = list(dict.fromkeys(i for i in queue if isinstance(i, str) and i in robots.BY_ID))
        self.door = ids_in(data.get("door"))
        self.gifts = set(ids_in(data.get("gifts")))
        friends.tidy(self)
        cur = data.get("cur")
        self.current = cur if isinstance(cur, str) and cur in robots.BY_ID else robots.ORDER[0]
