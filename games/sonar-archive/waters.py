"""Sonar Archive -- one chart, whether it is one of the 36 or a numbered Drift chart: the squares each contact covers, the instruments and
what they read. A Drift chart is made from its number alone, so the same number is always the same chart."""

from functools import lru_cache

import charts
import logic
import maker
import seed
import species

DRIFT_PREFIX = "drift-"
MAX_DRIFT = 999999
DRIFT_COUNT = {1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3}

CAMPAIGN = {row[0]: row for row in charts.CHARTS}
IDS = tuple(CAMPAIGN)
TOTAL = len(IDS)


def drift_code(cid):
    """The number of a Drift chart id, or None."""
    if not isinstance(cid, str) or not cid.startswith(DRIFT_PREFIX):
        return None
    digits = cid[len(DRIFT_PREFIX):]
    if not digits.isdigit() or not digits.isascii() or len(digits) > 6 or digits.startswith("0"):
        return None
    return int(digits)


def known(cid):
    return isinstance(cid, str) and (cid in CAMPAIGN or drift_code(cid) is not None)


def _drift(code):
    zone = (code - 1) % 6 + 1
    n = species.ZONES[zone - 1]["size"]
    near = [s for s in species.SPECIES if zone - 1 <= s["zone"] <= zone]
    for attempt in range(20):
        rng = seed.Rng("SONARARCHIVE-DRIFT-%d-%d" % (code, attempt))
        chosen = rng.sample(near, DRIFT_COUNT[zone])
        try:
            masks, instruments = maker.make(rng, n, [s["shape"] for s in chosen], maker.KINDS_BY_ZONE[zone], choices=3)
        except ValueError:
            continue
        return ("drift-%d" % code, "Drift chart %d" % code, n, tuple((s["id"], m) for s, m in zip(chosen, masks)), tuple(instruments))
    raise ValueError("no drift chart %d" % code)


def chart(cid):
    """The chart for a known id. The 36 are kept once made; only the last few Drift charts are (they take longer to make)."""
    return _campaign_chart(cid) if cid in CAMPAIGN else _drift_chart(cid)


def _build(cid):
    cid_, title, n, contacts, instruments = CAMPAIGN[cid] if cid in CAMPAIGN else _drift(drift_code(cid))
    solution = 0
    for _sid, mask in contacts:
        solution |= mask
    zone = int(cid_[1]) if cid_ in CAMPAIGN else (drift_code(cid_) - 1) % 6 + 1
    return {"id": cid_, "title": title, "zone": zone, "n": n, "solution": solution,
            "contacts": [(species.BY_ID[sid], mask) for sid, mask in contacts],
            "shapes": [species.BY_ID[sid]["shape"] for sid, _m in contacts],
            "instruments": list(instruments),
            "readings": [(inst, logic.reading(inst, solution, n)) for inst in instruments],
            "buoys": logic.fixed_water(instruments)}


_campaign_chart = lru_cache(maxsize=None)(_build)
_drift_chart = lru_cache(maxsize=8)(_build)


def square_name(cell, n):
    return "%s%d" % ("ABCDEFGH"[cell % n], cell // n + 1)


def instrument_name(inst, n):
    kind, at = inst
    if kind == "r":
        return "line sweep of row %d" % (at + 1)
    if kind == "c":
        return "line sweep of column %s" % "ABCDEFGH"[at]
    return "%s at %s" % ("sounder" if kind == "s" else "listening dish", square_name(at, n))
