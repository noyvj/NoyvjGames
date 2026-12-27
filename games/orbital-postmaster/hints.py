"""Orbital Postmaster -- suggestions, only when asked, in three steps: a nudge, the next stop, then the next stop put in for you.

The suggestion follows the round's stored fewest-fuel plan. It is one good plan, not the only one, and the words say so."""

import network
import sim


def _names(rnd, pids):
    return " then ".join("%s %s" % (chr(65 + p), sim.parcel(rnd, p)["name"]) for p in pids)


def matching(rnd, stops):
    """How many leading stops of the plan are exactly those of the stored plan."""
    count = 0
    for mine, theirs in zip(stops, rnd["ref"]):
        if mine[0] != theirs[0] or mine[1] != list(theirs[1]):
            break
        count += 1
    return count


def nudge(rnd):
    frames, _tug = sim.run(rnd, rnd["ref"])
    first = next((pid for f in frames for pid in f["delivered"]), None)
    quirks = []
    for station, _loads in rnd["ref"]:
        kind = network.BY_ID[station]["kind"]
        if kind != "plain" and station not in quirks:
            quirks.append(station)
    words = []
    if first is not None:
        item = sim.parcel(rnd, first)
        words.append("In one good plan the first parcel handed over is %s, the %s." % (chr(65 + first), item["name"]))
    if quirks:
        st = network.BY_ID[quirks[0]]
        words.append("Think about %s: %s" % (st["name"], network.KINDS[st["kind"]][1]))
    else:
        words.append("Work backwards: what must be on top of the chute at each station?")
    return " ".join(words)


def move(rnd, stops):
    """The next change towards the stored plan: {"keep": k, "stop": [station, loads]}, or None when the plan already is it."""
    ref = rnd["ref"]
    k = matching(rnd, stops)
    if k >= len(ref):
        return None
    return {"keep": k - 1, "stop": [ref[k][0], list(ref[k][1])]}


def say(rnd, stops):
    step = move(rnd, stops)
    if step is None:
        return "Your plan already follows a good one. Press Launch."
    station, loads = step["stop"]
    index = step["keep"] + 1
    name = network.BY_ID[station]["name"]
    if index == 0:
        return "At the start, %s." % ("load " + _names(rnd, loads) if loads else "load nothing")
    keep = "Keep the start" if index == 1 else "Keep your plan up to stop %d" % (index - 1)
    return "%s. Then go to %s%s." % (keep, name, " and load " + _names(rnd, loads) if loads else ", loading nothing")
