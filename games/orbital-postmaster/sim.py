"""Orbital Postmaster -- the rules of one round. Pure functions: no DOM, no clock, no randomness.

A round is a dict (see rounds.py): stations, lanes [a, b, cost, oneway], home, tank, cap, parcels [{id, from, to, name, tag}].
A plan is a list of stops [(station id, (parcel ids to load there, in order)), ...]; the first stop is home. The hold is a chute: a tuple whose
LAST entry is on top. The optional `rack` rule (hand over from anywhere) exists only so tests can prove the chute matters."""

from network import BY_ID

SPOIL_AFTER = 3
MAX_HOPS = 24


def kind_of(sid, plain=False):
    return "plain" if plain else BY_ID[sid]["kind"]


def lane_cost(rnd, a, b):
    """The cost of flying a -> b, or None when there is no lane that way."""
    for x, y, cost, oneway in rnd["lanes"]:
        if (x == a and y == b) or (not oneway and x == b and y == a):
            return cost
    return None


def neighbours(rnd, a):
    out = []
    for x, y, cost, oneway in rnd["lanes"]:
        if x == a:
            out.append((y, cost))
        elif y == a and not oneway:
            out.append((x, cost))
    return out


def parcel(rnd, pid):
    for p in rnd["parcels"]:
        if p["id"] == pid:
            return p
    return None


class Tug:
    """The state of one run: where it is, fuel, the chute, what has been delivered."""

    __slots__ = ("here", "fuel", "hold", "done", "fed", "warm", "hop", "spent")

    def __init__(self, rnd):
        self.here = rnd["home"]
        self.fuel = rnd["tank"]
        self.hold = ()
        self.done = frozenset()
        self.fed = frozenset()
        self.warm = {}           # cold parcel id -> hops since it was last chilled
        self.hop = 0
        self.spent = 0

    def copy(self):
        other = Tug.__new__(Tug)
        for name in Tug.__slots__:
            setattr(other, name, getattr(self, name))
        other.warm = dict(self.warm)
        return other

    def waiting_at(self, rnd, sid):
        return [p["id"] for p in rnd["parcels"] if p["from"] == sid and p["id"] not in self.done and p["id"] not in self.hold]

    def all_done(self, rnd):
        return len(self.done) == len(rnd["parcels"])


def fly(rnd, tug, to, plain=False):
    """Fly one hop. Returns (events, failure). `failure` is None, or a (code, text) that stops the run; the tug then stays as it was on the way."""
    events = []
    cost = lane_cost(rnd, tug.here, to)
    name = BY_ID[to]["name"]
    if cost is None:
        return events, ("lane", "There is no lane from %s to %s." % (BY_ID[tug.here]["name"], name))
    if cost > tug.fuel:
        return events, ("fuel", "Out of fuel: the hop to %s needs %d and the tank holds %d." % (name, cost, tug.fuel))
    tug.fuel -= cost
    tug.spent += cost
    tug.hop += 1
    tug.here = to
    kind = kind_of(to, plain)
    for pid in tug.hold:
        if parcel(rnd, pid)["tag"] == "cold" and not plain:
            tug.warm[pid] = tug.warm.get(pid, 0) + 1
            if tug.warm[pid] > SPOIL_AFTER:
                return events, ("spoiled", "The %s spoiled on the way to %s: more than %d hops out of the cold."
                                % (parcel(rnd, pid)["name"], name, SPOIL_AFTER))
    if kind == "toll" and tug.hold:
        extra = len(tug.hold)
        if extra > tug.fuel:
            return events, ("fuel", "Out of fuel at %s: the toll is %d and the tank holds %d." % (name, extra, tug.fuel))
        tug.fuel -= extra
        tug.spent += extra
        events.append("Toll paid: %d extra fuel." % extra)
    if kind == "depot":
        if tug.fuel < rnd["tank"]:
            events.append("The tank is filled.")
        tug.fuel = rnd["tank"]
    if kind == "ice" and any(p in tug.warm for p in tug.hold):
        for pid in tug.hold:
            tug.warm.pop(pid, None)
        events.append("Cold parcels re-chilled.")
    return events, None


def closed_reason(rnd, tug, plain=False):
    """Why the station the tug is at will not open for it, or "" when it will."""
    kind = kind_of(tug.here, plain)
    name = BY_ID[tug.here]["name"]
    if kind == "shutter" and tug.hop % 2:
        return "%s's shutter is down on hop %d." % (name, tug.hop)
    if kind == "quiet" and any(parcel(rnd, p)["tag"] == "loud" for p in tug.hold):
        return "%s stays shut: there is something loud aboard." % name
    return ""


def dock(rnd, tug, loads, plain=False, rack=False):
    """What happens at the station after arriving (or at home, at the start): turn, hand over, then load. Returns (events, delivered ids)."""
    events, delivered = [], []
    kind = kind_of(tug.here, plain)
    if kind == "drum" and len(tug.hold) > 1:
        tug.hold = tug.hold[::-1]
        events.append("The drum turns the chute over.")
    shut = closed_reason(rnd, tug, plain)
    if shut:
        events.append(shut)
        return events, delivered
    if rack:
        keep = []
        for pid in tug.hold:
            (delivered if parcel(rnd, pid)["to"] == tug.here else keep).append(pid)
        tug.hold = tuple(keep)
    else:
        while tug.hold and parcel(rnd, tug.hold[-1])["to"] == tug.here:
            delivered.append(tug.hold[-1])
            tug.hold = tug.hold[:-1]
    if delivered:
        tug.done = tug.done | frozenset(delivered)
        tug.fed = tug.fed | {tug.here}
        for pid in delivered:
            tug.warm.pop(pid, None)
            events.append("Delivered the %s." % parcel(rnd, pid)["name"])
    waiting = tug.waiting_at(rnd, tug.here)
    wanted = [p for p in loads if p in waiting]
    if wanted and kind == "hoard" and tug.here not in tug.fed:
        events.append("%s will not release its mail: nothing has arrived for it yet." % BY_ID[tug.here]["name"])
        return events, delivered
    for pid in wanted:
        if len(tug.hold) >= rnd["cap"]:
            events.append("No room: the %s stays behind." % parcel(rnd, pid)["name"])
            continue
        tug.hold = (pid,) + tug.hold if kind == "crane" else tug.hold + (pid,)
        events.append("Loaded the %s%s." % (parcel(rnd, pid)["name"], " (to the bottom)" if kind == "crane" else ""))
    return events, delivered


def step(rnd, tug, index, station, loads, plain=False, rack=False):
    """One stop of a plan: fly (unless it is the start) and dock. Returns a frame dict; frame["fail"] is None or (code, text)."""
    start = tug.here
    events, fail = ([], None) if index == 0 else fly(rnd, tug, station, plain)
    delivered = []
    if fail is None:
        more, delivered = dock(rnd, tug, loads, plain, rack)
        events += more
    return {"index": index, "from": start, "at": tug.here, "fuel": tug.fuel, "spent": tug.spent, "hop": tug.hop, "hold": list(tug.hold),
            "delivered": delivered, "done": sorted(tug.done), "events": events, "fail": fail, "shut": "" if fail else closed_reason(rnd, tug, plain)}


def run(rnd, stops, plain=False, rack=False):
    """Fly a whole plan. Returns (frames, tug). The run ends early on a failure, or as soon as everything is delivered."""
    tug = Tug(rnd)
    frames = []
    for index, (station, loads) in enumerate(stops[:MAX_HOPS + 1]):
        frame = step(rnd, tug, index, station, loads, plain, rack)
        frames.append(frame)
        if frame["fail"] or tug.all_done(rnd):
            break
    return frames, tug


def why_left(rnd, stops, frames, pid):
    """One sentence: why parcel `pid` was not delivered by this run."""
    p = parcel(rnd, pid)
    what, origin, goal = p["name"], BY_ID[p["from"]]["name"], BY_ID[p["to"]]["name"]
    loaded = next((f for f in frames if pid in f["hold"]), None)
    if loaded is None:
        visits = [f for f in frames if f["at"] == p["from"] and not f["fail"]]
        if not visits:
            return "The %s never left %s: the tug did not call there." % (what, origin)
        if not any(pid in stops[f["index"]][1] for f in visits):
            return "The %s never left %s: it was not ticked to be loaded." % (what, origin)
        if any(f["shut"] for f in visits):
            return "The %s never left %s: the station was shut when you came." % (what, origin)
        if BY_ID[p["from"]]["kind"] == "hoard":
            return "The %s never left %s: nothing had arrived there first." % (what, origin)
        return "The %s never left %s: the chute was full." % (what, origin)
    last = frames[-1]
    calls = [f for f in frames if f["index"] > loaded["index"] and f["at"] == p["to"] and not f["fail"]]
    if pid in last["hold"] and calls:
        visit = calls[-1]
        if visit["shut"]:
            return "The %s is still aboard: %s was shut when you came." % (what, goal)
        if pid in visit["hold"]:
            above = visit["hold"][visit["hold"].index(pid) + 1:]
            if above:
                return "The %s was at %s but buried under the %s." % (what, goal, parcel(rnd, above[-1])["name"])
    if not calls:
        return "The %s is still aboard: the tug never reached %s after loading it." % (what, goal)
    return "The %s is still aboard at the end of the run." % what
