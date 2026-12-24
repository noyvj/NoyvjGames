"""The shortest way to make something true: walk back through what it requires. Every requirement has exactly one way to be met, so the walk is
also the shortest path (tests check that dropping any step breaks it). Used for par, the hint ladder and the proofs in validate.py."""

import endings
import scripts
from fs import DOORS
from shell import FILES, World


class Conflict(Exception):
    """A fork was already chosen the other way: the way there goes through a rewind."""

    def __init__(self, script, wanted):
        Exception.__init__(self, script, wanted)
        self.script, self.wanted = script, wanted


def _copy(world):
    out = World()
    out.read, out.doors, out.runs, out.ending = set(world.read), set(world.doors), dict(world.runs), world.ending
    return out


def plan(world, terms):
    """The commands, in order, that make every term true from `world`. Raises Conflict, or ValueError on a circular requirement."""
    sim = _copy(world)
    sim.ending = ""
    steps, stack = [], set()

    def do(command):
        ok, changed, _ = sim.execute(command)
        if not ok or not changed:
            raise ValueError("the plan has a step that does not work: " + command)
        steps.append(command)

    def add(term):
        if sim.holds(term):
            return
        if term in stack:
            raise ValueError("circular requirement at %r" % (term,))
        stack.add(term)
        kind = term[0]
        if kind == "read":
            record = FILES[term[1]]
            if record["made"]:
                name, _, choice = record["made"].partition(":")
                add(("fork", name, choice) if choice else ("ran", name))
            if record["door"]:
                add(("door", record["door"]))
            do("read " + term[1])
        elif kind == "door":
            add(("read", DOORS[term[1]][1]))
            do("unlock " + term[1])
        else:
            name = term[1]
            if kind == "fork" and name in sim.runs:
                raise Conflict(name, term[2])
            for need in scripts.needs(name):
                add(need)
            if not sim.holds(term):                      # a need may have run it already
                choices = scripts.SCRIPTS[name]["choices"]
                choice = term[2] if kind == "fork" else next(iter(choices)) if choices else ""
                do(("run %s %s" % (name, choice)).strip())
        stack.discard(term)

    for term in terms:
        add(term)
    return steps


def ending_terms(end):
    """Forks first, so a later step never chooses one the wrong way."""
    spec = endings.ENDINGS[end]
    forks = [t for t in spec["needs"] if t[0] == "fork"]
    rest = [t for t in spec["needs"] if t[0] != "fork"]
    return forks + rest + [("read", spec["know"])]


def ending_plan(world, end):
    return plan(world, ending_terms(end)) + ["send " + end]


def par(end):
    return len(ending_plan(World(), end))
