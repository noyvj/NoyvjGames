"""GG-7: the daily Cold Case's fixed tables and the scenario for one UTC date. Pure: no browser calls and no state.

A Cold Case is one scenario per UTC day, the same for everyone: Regions A to C start at fixed temperatures already part way
up the curve (Region D starts with A) and one twist changes the rules for 14 rounds. Both come from the shared daily seed
(shared/seed.py), so nothing is random and nothing is timed. It reuses the challenge ladder's run state (`runstate.challenge`
with the id "cold:YYYY-MM-DD") and its rule keys, so a saved Cold Case loads on any later day exactly as it was."""

import datetime
import re

import seed

COLD_PREFIX = "cold:"
COLD_ROUNDS = 14
COLD_STARTS = tuple(6.0 + 0.5 * step for step in range(11))  # 6.0 to 11.0 degrees
COLD_STORAGE_KEY = "thaw_coldcase_v1"
COLD_HISTORY = 30  # days of best scores kept on this device
# (key, title, the ladder rule keys it sets, one-line blurb)
COLD_TWISTS = (
    ("short_supplies", "Short Supplies", {"cap": 9}, "At most nine units in each region."),
    ("industry_first", "Industry First", {"only_output_until": 4}, "Only Output can be bought until round 4."),
    ("dead_radios", "Dead Radios", {"locked": ("monitor",)}, "Monitoring and Response is closed."),
    ("closed_works", "Closed Works", {"locked": ("output",)}, "Output is closed, so there is no income."),
    ("thin_budget", "Thin Budget", {"funds": -100.0}, "Every region starts with 100 fewer funds."),
    ("windfall", "Windfall", {"funds": 150.0}, "Every region starts with 150 extra funds."),
    ("severe_front", "Severe Front", {"difficulty": "severe"}, "The Severe preset for the whole case."),
    ("whiteout", "Whiteout", {"blind_until": 6}, "No previews and no graphs until round 6."),
)
_ID = re.compile(r"^cold:(\d{4}-\d{2}-\d{2})$")
_cache = {}


def utc_today():
    """Today's date in UTC, the same moment for every player."""
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def cold_date(cid):
    """The date inside a Cold Case id, or "" when the id is not a real one."""
    match = _ID.match(cid) if isinstance(cid, str) else None
    if not match:
        return ""
    try:
        datetime.date.fromisoformat(match.group(1))
    except ValueError:
        return ""
    return match.group(1)


def cold_case(cid):
    """The challenge table row for a Cold Case id (same shape as a ladder rung, plus "starts", "date" and "seed"),
    or None. The medal bands are filled in by thaw_coldcase, which can play the reference plans."""
    date = cold_date(cid)
    if not date:
        return None
    if cid not in _cache:
        text = seed.daily_seed("thaw", date)
        rng = seed.Rng(text)
        _key, title, mods, blurb = rng.choice(COLD_TWISTS)
        starts = tuple(rng.choice(COLD_STARTS) for _ in range(3))
        _cache[cid] = {
            "id": cid, "title": f"Cold Case {date}: {title}", "twist": title, "kind": "daily", "rounds": COLD_ROUNDS,
            "mods": dict(mods), "blurb": blurb, "starts": starts, "date": date, "seed": text,
        }
    return _cache[cid]
