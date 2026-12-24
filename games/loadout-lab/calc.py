"""Loadout Lab -- the one stat calculator. The page, the proofs and the dev tool all use `evaluate`, so they cannot disagree.

Order, every time: part numbers, then the bench condition, then added pair bonuses, then Tool conversions, then multiplying pair bonuses (each rounded
down), then the Heat limit (Heat above 20 halves Speed), and last nothing goes below zero. Whole numbers only: no clock and no chance."""

import parts
import rigs
from parts import STAT_NAMES, STATS

OPS = ("min", "max", "eq")
OP_WORDS = {"min": "at least", "max": "at most", "eq": "exactly"}

_CACHE = {}


def _signed(n):
    return ("+%d" % n) if n >= 0 else str(n)


def _gains(changes):
    return ", ".join("%s %s" % (STAT_NAMES[s], _signed(changes[s])) for s in STATS if changes.get(s))


def pairs_in(code):
    """The pair bonuses this build switches on, as (pair, parts carrying the tag)."""
    out = []
    chosen = parts.parts_of(code)
    for pair in parts.PAIRS:
        names = [p["name"] for p in chosen if pair["tag"] in p["tags"]]
        if len(names) >= 2:
            out.append((pair, names))
    return out


def evaluate(code, rig="plain", why=None):
    """The five stats of a build on a bench. `why`, if given, is a list that receives one sentence per step."""
    chosen = parts.parts_of(code)
    bench = rigs.RIGS[rig]
    total = {s: 0 for s in STATS}
    for part in chosen:
        for s in STATS:
            total[s] += part["stats"][s]
        if why is not None:
            why.append("%s: %s." % (part["name"], _gains(part["stats"]) or "no plain numbers"))

    def add(changes, label):
        for s, n in changes.items():
            total[s] += n
        if why is not None:
            why.append("%s: %s." % (label, _gains(changes)))

    if "every" in bench:
        add(bench["every"], bench["name"])
    if "tags" in bench:
        for tags, changes in bench["tags"]:
            for part in chosen:
                if any(t in part["tags"] for t in tags):
                    add(changes, "%s, %s" % (bench["name"], part["name"]))
    if bench.get("ramp"):
        add({"speed": -(total["mass"] // 2)}, "%s (half of Mass %d)" % (bench["name"], total["mass"]))

    fired = pairs_in(code)
    for pair, names in fired:
        if "plus" in pair:
            add(pair["plus"], "%s (%s)" % (pair["name"], " and ".join(names)))
    for part in chosen:
        if part["convert"]:
            src, dst, top, bottom = part["convert"]
            have = max(total[src], 0)
            gain = have * top // bottom
            total[dst] += gain
            if why is not None:
                why.append("%s: %s %d gives %s +%d." % (part["name"], STAT_NAMES[src], have, STAT_NAMES[dst], gain))
    for pair, names in fired:
        times = pair["trio"] if len(names) >= 3 and "trio" in pair else pair.get("times", {})
        for s, (top, bottom) in times.items():
            before = total[s]
            total[s] = before * top // bottom if before > 0 else before
            if why is not None:
                words = (pair["name"], " and ".join(names), STAT_NAMES[s], _ratio(top, bottom), before, total[s])
                why.append("%s (%s): %s x%s, %d becomes %d." % words)

    if total["heat"] > parts.HEAT_LIMIT:
        before = total["speed"]
        total["speed"] = before // 2 if before > 0 else before
        if why is not None:
            why.append("Too hot: Heat %d is above %d, so Speed %d is halved to %d." % (total["heat"], parts.HEAT_LIMIT, before, total["speed"]))
    for s in STATS:
        if total[s] < 0:
            if why is not None:
                why.append("%s cannot go below zero." % STAT_NAMES[s])
            total[s] = 0
    return total


def _ratio(top, bottom):
    return str(top // bottom) if top % bottom == 0 else ("%g" % (top / bottom))


def table(rig):
    """Every build on one bench: {code: stats}. Remembered (1,296 builds a bench)."""
    if rig not in _CACHE:
        _CACHE[rig] = {code: evaluate(code, rig) for code in parts.all_codes()}
    return _CACHE[rig]


def meets(stats, req):
    """`req` is a tuple of (stat, op, number)."""
    for stat, op, n in req:
        have = stats[stat]
        if (op == "min" and have < n) or (op == "max" and have > n) or (op == "eq" and have != n):
            return False
    return True


def passing(rig, req):
    return [code for code, stats in table(rig).items() if meets(stats, req)]


def best(rig, stat):
    """(the highest value of `stat` on this bench, every build that reaches it)."""
    rows = table(rig)
    top = max(s[stat] for s in rows.values())
    return top, [code for code, s in rows.items() if s[stat] == top]


def req_words(stat, op, n):
    return "%s %s %d" % (STAT_NAMES[stat], OP_WORDS[op], n)
