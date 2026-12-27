"""Orbital Postmaster -- makes a round from a seeded generator: the Night Post at run time, and (through tools/build_rounds.py) the campaign.
Same seed text, same round."""

import math

import network
import seed
import sim
import solver


def layout(count):
    """Station places in a 100 by 100 square: a ring, with one in the middle when there are seven or more."""
    ring = count - 1 if count >= 7 else count
    out = []
    for i in range(ring):
        angle = -math.pi / 2 + 2 * math.pi * i / ring
        out.append([int(round(50 + 39 * math.cos(angle))), int(round(50 + 37 * math.sin(angle)))])
    if count >= 7:
        out.append([50, 50])
    return out


def lanes(rng, ids, count, extra, oneway):
    """A ring (so everything is reachable) plus a few chords; the middle station gets two or three spokes."""
    ring = count - 1 if count >= 7 else count
    out = []
    for i in range(ring):
        out.append([ids[i], ids[(i + 1) % ring], rng.choice((1, 1, 2, 2, 3)), False])
    if count >= 7:
        for i in sorted(rng.sample(list(range(ring)), 2 + rng.below(2))):
            out.append([ids[i], ids[-1], rng.choice((1, 2)), False])
    chords = [(a, b) for a in range(ring) for b in range(a + 2, ring) if not (a == 0 and b == ring - 1)]
    if count < 7:
        for a, b in rng.sample(chords, min(extra, len(chords))):
            out.append([ids[a], ids[b], rng.choice((2, 3)), False])
    for i in rng.sample(list(range(ring)), min(oneway, ring - 1)):
        out[i][3] = True
    return out


def stations_for(rng, count, kinds):
    """Distinct stations: one for each special kind asked for, the rest ordinary."""
    chosen = []
    for kind in kinds:           # a kind of quirk, or one station by id
        pool = [kind] if kind in network.BY_ID else [s for s in network.of_kind(kind) if s not in chosen]
        chosen.append(rng.choice(pool))
    plain = [s for s in network.of_kind("plain") if s not in chosen]
    chosen += rng.sample(plain, count - len(chosen))
    return rng.shuffled(chosen)


def draft(rng, spec):
    """One candidate round from a spec {stations, kinds, parcels, cap, extra, oneway, loud, cold}. Not yet proved."""
    count = spec["stations"]
    ids = stations_for(rng, count, spec["kinds"])
    specials = [s for s in ids if network.BY_ID[s]["kind"] != "plain"]
    home = rng.choice([s for s in ids if network.BY_ID[s]["kind"] == "plain"])
    goods = rng.sample(list(network.GOODS), spec["parcels"])
    loud = rng.sample(list(network.LOUD), spec.get("loud", 0))
    cold = rng.sample(list(network.COLD), spec.get("cold", 0))
    tags = ["loud"] * len(loud) + ["cold"] * len(cold) + [""] * (spec["parcels"] - len(loud) - len(cold))
    names = loud + cold + goods
    ends = []
    for i in range(spec["parcels"]):
        # every special station that is not a fuel depot or ice house should matter: aim the first parcels at or from them
        start = home if i == 0 else rng.choice(ids)
        goal = rng.choice([s for s in ids if s != start])
        useful = [s for s in specials if network.BY_ID[s]["kind"] not in ("depot", "ice")]
        if useful and i < len(useful) + 1 and rng.chance(0.75):
            special = useful[i % len(useful)]
            if rng.chance(0.5) and special != start:
                goal = special
            elif special != goal:
                start = special
        ends.append((start, goal))
    parcels = [{"id": i, "from": a, "to": b, "name": names[i], "tag": tags[i]} for i, (a, b) in enumerate(ends)]
    return {"stations": ids, "pos": layout(count), "lanes": lanes(rng, ids, count, spec.get("extra", 1), spec.get("oneway", 0)),
            "home": home, "tank": spec.get("tank", 30), "cap": spec["cap"], "parcels": parcels}


def trim_tank(rnd, best, slack):
    """Make fuel matter: the smallest tank that still allows the best plan, plus `slack`."""
    low, high = 1, rnd["tank"]
    while low < high:
        mid = (low + high) // 2
        frames, tug = sim.run(dict(rnd, tank=mid), best["stops"])
        if tug.all_done(rnd) and not frames[-1]["fail"]:
            high = mid
        else:
            low = mid + 1
    return min(low + slack, rnd["tank"])


NIGHT_SPECS = (("depot", "shutter"), ("drum", "depot"), ("crane", "shutter"), ("toll", "depot"), ("hoard", "drum"), ("shutter", "toll"),
               ("crane", "hoard"), ("depot", "drum"))
MAX_NIGHT = 999999


def night(number):
    """Night Post round `number`: the first seeded draft that can be done in four to eleven hops."""
    rng = seed.rng("orbital-postmaster:night:%d" % number)
    kinds = NIGHT_SPECS[rng.below(len(NIGHT_SPECS))]
    for _ in range(200):
        rnd = draft(rng, {"stations": 6, "kinds": kinds, "parcels": 3, "cap": 2, "extra": 1, "tank": 20})
        best = solver.solve(rnd, limit=8000, max_hops=12)
        if best and 4 <= best["hops"] <= 11:
            rnd["tank"] = trim_tank(rnd, best, 2)
            best = solver.solve(rnd, limit=8000, max_hops=12)
            if best:
                rnd.update({"id": "night-%d" % number, "title": "Night Post %d" % number, "sector": "night", "note": "",
                            "par": best["fuel"], "ref": best["stops"]})
                return rnd
    raise ValueError("no night round for %d" % number)
