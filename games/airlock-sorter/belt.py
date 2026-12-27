"""Airlock Sorter -- the belt: which twelve parcels a shift sends, and how long the airlock gives for each.

The queue is worked out from a seed made of the shift and the attempt number (shared/seed.py), so it is the same after a save and load and
different on the next attempt. Every line of the card gets an equal share of the twelve."""

import parcels
import seed as noyvj_seed
import shifts

PER_SHIFT = 12
SPEEDS = ("practice", "slower", "normal", "faster")
SPEED_WORDS = {"practice": "Practice", "slower": "Slower", "normal": "Normal", "faster": "Faster"}
SPEED_NOTES = {
    "practice": "No clock at all.",
    "slower": "A long clock.",
    "normal": "The clock as designed.",
    "faster": "A short clock.",
}
# (milliseconds for a two-line card, extra milliseconds for each further line)
_LIMITS = {"practice": (0, 0), "slower": (12000, 1500), "normal": (7000, 1000), "faster": (4500, 500)}

_cache = {}


def limit_ms(shift_id, speed):
    base, extra = _LIMITS[speed]
    return base + extra * (len(shifts.BY_ID[shift_id]["rules"]) - 2) if base else 0


def queue(shift_id, attempt):
    """The parcels of one attempt at a shift, in order."""
    key = (shift_id, attempt)
    if key not in _cache:
        if len(_cache) > 40:
            _cache.clear()
        _cache[key] = _make(shift_id, attempt)
    return _cache[key]


def _make(shift_id, attempt):
    shift = shifts.BY_ID[shift_id]
    rules = shift["rules"]
    rng = noyvj_seed.Rng("AIRLOCK-%s-%d" % (shift_id, attempt))
    buckets = [[] for _ in rules]
    for parcel in parcels.all_parcels(shifts.shows(shift)):
        buckets[parcels.line_for(rules, parcel)].append(parcel)
    lines = [i % len(rules) for i in range(PER_SHIFT)]
    rng.shuffle(lines)
    out = []
    for line in lines:
        choice = dict(rng.choice(buckets[line]))
        if out and choice == out[-1]:           # two identical parcels in a row look like a press that did nothing
            choice = dict(rng.choice([p for p in buckets[line] if p != out[-1]] or buckets[line]))
        out.append(choice)
    return out
