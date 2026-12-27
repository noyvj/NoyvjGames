"""Salvage Yard -- turn a job (or an Odd Lot code) into the concrete bench: slot markings, the pile with its strays, and the repair sheet.

Everything comes from shared/seed.py, so a job is the same every time it is opened."""

import functools

import jobs
import logs
import parts
import seed
import solver

MAX_ODD = 999999
ODD_PREFIX = "odd-"

AFTER_LINES = ("The {b} goes in after the {a}.", "The {b} needs the {a} in first.", "Put the {a} in before the {b}.")
FOLLOW_LINE = "Fit the {b} straight after the {a}: the glue sets fast."


def is_odd(jid):
    return isinstance(jid, str) and jid.startswith(ODD_PREFIX) and jid[4:].isdigit() and jid[4] != "0" and int(jid[4:]) <= MAX_ODD


def known(jid):
    return isinstance(jid, str) and (jid in jobs.BY_ID or is_odd(jid))


def odd_spec(code):
    """A made-up job from a code number: a machine kind, a set of parts closed under `needs`, up to two quick-setting pairs."""
    rng = seed.rng("salvage-odd:%d" % code)
    kind = rng.choice(sorted(parts.KINDS))
    library = parts.BY_ID[kind]
    size = rng.randint(6, 10)
    chosen = []
    while len(chosen) < size:
        ready = [pid for pid, p in library.items() if pid not in chosen and all(n in chosen for n in p["needs"])]
        chosen.append(rng.choice(ready))
    needs = {pid: library[pid]["needs"] for pid in chosen}
    follow = []
    for _ in range(6):
        if len(follow) == 2:
            break
        a, b = rng.sample(chosen, 2)
        if a in library[b]["needs"] and solver.prove(needs, tuple(follow + [(a, b)]))[0]:
            follow.append((a, b))
    return {"id": ODD_PREFIX + str(code), "crate": 0, "kind": kind, "title": "Odd Lot %d, a %s" % (code, kind), "owner": "Unknown, found adrift",
            "parts": tuple(chosen), "next": tuple(follow), "strays": rng.randint(3, 4)}


def spec_for(jid):
    return jobs.BY_ID[jid] if jid in jobs.BY_ID else odd_spec(int(jid[4:]))


def _signatures(rng, shapes):
    """(shape, pins, band) for every slot, all different."""
    taken, out = set(), []
    for shape in shapes:
        options = [(shape, pins, band) for pins in parts.PINS for band in parts.BANDS if (shape, pins, band) not in taken]
        pick = rng.choice(options)
        taken.add(pick)
        out.append(pick)
    return out, taken


def _stray(rng, kind, real, taken):
    """A part that fits no slot: usually a look-alike (same name and shape, wrong pins or band), sometimes one from another machine."""
    for _ in range(200):
        if rng.below(4):
            model = rng.choice(real)
            shape, name = model["shape"], model["name"]
            pins, band = model["pins"], model["band"]
            if rng.below(2):
                pins = rng.choice([p for p in parts.PINS if p != pins])
            else:
                band = rng.choice([b for b in parts.BANDS if b != band])
        else:
            other = rng.choice(sorted(k for k in parts.KINDS if k != kind))
            model = rng.choice(list(parts.KINDS[other]["parts"]))
            shape, name, pins, band = model["shape"], model["name"], rng.choice(parts.PINS), rng.choice(parts.BANDS)
        if (shape, pins, band) not in taken:
            taken.add((shape, pins, band))
            return {"shape": shape, "pins": pins, "band": band, "name": name, "part": ""}
    raise ValueError("no stray possible")


@functools.lru_cache(maxsize=64)
def build(jid):
    spec = spec_for(jid)
    kind = spec["kind"]
    library = parts.BY_ID[kind]
    rng = seed.rng("salvage-job:" + jid)
    signatures, taken = _signatures(rng, [library[pid]["shape"] for pid in spec["parts"]])
    real = [dict(library[pid], pins=pins, band=band) for pid, (_shape, pins, band) in zip(spec["parts"], signatures)]
    pile = [{"shape": p["shape"], "pins": p["pins"], "band": p["band"], "name": p["name"], "part": p["id"]} for p in real]
    for _ in range(spec["strays"]):
        pile.append(_stray(rng, kind, real, taken))
    rng.shuffle(pile)
    needs = {p["id"]: p["needs"] for p in real}
    names = {p["id"]: p["name"].lower() for p in real}
    lines = []
    for p in real:
        for need in p["needs"]:
            if (need, p["id"]) not in spec["next"]:
                lines.append({"kind": "after", "a": need, "b": p["id"], "text": rng.choice(AFTER_LINES).format(a=names[need], b=names[p["id"]])})
    for a, b in spec["next"]:
        lines.append({"kind": "follow", "a": a, "b": b, "text": FOLLOW_LINE.format(a=names[a], b=names[b])})
    rng.shuffle(lines)
    return {"id": jid, "crate": spec["crate"], "kind": kind, "title": spec["title"], "owner": spec["owner"], "log": logs.LOGS.get(jid, ""),
            "parts": tuple(real), "by_id": {p["id"]: p for p in real}, "pile": tuple(pile), "needs": needs, "follow": spec["next"],
            "lines": tuple(lines)}
