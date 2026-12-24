"""GG-7: the daily Cold Case as a fixed function of the UTC date: the three regions' starting temperatures and one twist
(one of the ladder's own rules), drawn from the shared daily seed. No state and no browser calls; the run itself is a
ladder run (thaw_challenge) whose id is "cold:YYYY-MM-DD"."""

import datetime
import functools
import re

import seed


COLD_PREFIX = "cold:"
COLD_CASE_ROUNDS = 14
COLD_CASE_START_TEMPS = (3.0, 4.0, 5.0, 6.0, 7.0, 8.0)  # all below the melt threshold of 10
COLD_CASE_TWISTS = (
    ("Thin budget", {"funds": -100.0}),
    ("Silent post", {"locked": ("monitor",)}),
    ("Output first", {"only_output_until": 4}),
    ("Small crews", {"cap": 12}),
    ("Blind start", {"blind_until": 5}),
    ("Severe season", {"difficulty": "severe"}),
)
_ID = re.compile(r"^cold:(\d{4}-\d{2}-\d{2})$")


def today_utc():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


@functools.lru_cache(maxsize=8)
def cold_case(date_text):
    """The challenge table row for one date, or None for text that is not a real date."""
    try:
        rng = seed.rng(seed.daily_seed("thaw", date_text))
    except ValueError:
        return None
    temps = tuple(COLD_CASE_START_TEMPS[rng.below(len(COLD_CASE_START_TEMPS))] for _ in range(3))
    title, mods = COLD_CASE_TWISTS[rng.below(len(COLD_CASE_TWISTS))]
    return {
        "id": COLD_PREFIX + date_text, "title": f"Cold Case {date_text}: {title}", "kind": "daily",
        "rounds": COLD_CASE_ROUNDS, "mods": dict(mods), "start_temps": temps, "medals": (),
    }


def cold_case_for(key):
    """The row for a "cold:..." id, else None."""
    match = _ID.match(key) if isinstance(key, str) else None
    return cold_case(match.group(1)) if match else None
