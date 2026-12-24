"""Food Bank -- the 36 weeks in six seasons (the numbers are in weeks_1.py to weeks_6.py, made by tools/design.py)."""

import weeks_1
import weeks_2
import weeks_3
import weeks_4
import weeks_5
import weeks_6

NEED_TO_OPEN = 4            # covered weeks of a season that open the next one

SEASONS = (
    {"name": "First Week", "intro": "Three households, a full-enough shelf and time to learn the ropes. Pick a family, pack their box, choose their day."},
    {"name": "Autumn Intake", "intro": "Four households now, and donations with short dates. Money comes in twice a week, so some days are thin."},
    {"name": "Winter Boxes", "intro": "Some homes have no cooker or no fridge this winter. What you pack has to work in the home it goes to."},
    {"name": "Spring Gaps", "intro": "Fewer donations and tighter money. Plan the whole week before you spend it."},
    {"name": "Summer Holidays", "intro": "School is out, so packed lunches are missing from many homes. Lunch things matter this season."},
    {"name": "The Big Week", "intro": "Six households, a tight budget and every donation counted. Everything you have learned, at once."},
)

_PACKS = (weeks_1, weeks_2, weeks_3, weeks_4, weeks_5, weeks_6)


def _week(raw, season, number):
    week = dict(raw)
    week["season"] = season
    week["number"] = number
    week["families"] = [dict(f) for f in raw["families"]]
    return week


for index, pack in enumerate(_PACKS):
    SEASONS[index]["weeks"] = tuple(_week(w, index, n + 1) for n, w in enumerate(pack.WEEKS))

ALL = tuple(w for s in SEASONS for w in s["weeks"])
BY_ID = {w["id"]: w for w in ALL}
ORDER = tuple(w["id"] for w in ALL)
TOTAL = len(ORDER)


def covered_in(season, done):
    return sum(1 for w in SEASONS[season]["weeks"] if w["id"] in done)


def is_open(season, done):
    return season == 0 or (is_open(season - 1, done) and covered_in(season - 1, done) >= NEED_TO_OPEN)
