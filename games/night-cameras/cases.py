"""Night Cameras -- the index of all 36 cases in six chapters. Every case is open from the start; the order is only a suggestion (harder down the list).
Case ids (c3n4) are in saves: never rename or renumber them."""

import cases_1
import cases_2
import cases_3
import cases_4
import cases_5
import cases_6
from world import Case

CHAPTERS = (
    ("One Door", "One small change, a few cameras. Learn the desk.", cases_1.CASES),
    ("Two Rooms", "Nobody is filmed doing it: one view rules some out, another the rest.", cases_2.CASES),
    ("The Lift", "Three landings, a slow lift, and people with habits.", cases_3.CASES),
    ("Blind Corners", "Cameras that show a thing but never who is beside it.", cases_4.CASES),
    ("Tampered Footage", "A camera drops out just when you want it.", cases_5.CASES),
    ("The Long Night", "Some nights hold two events, and the second leans on the first.", cases_6.CASES),
)

BY_ID = {data["id"]: data for _n, _b, cases in CHAPTERS for data in cases}
ORDER = tuple(data["id"] for _n, _b, cases in CHAPTERS for data in cases)
CHAPTER_OF = {data["id"]: i for i, (_n, _b, cases) in enumerate(CHAPTERS) for data in cases}
TOTAL = len(ORDER)
NOTES_TOTAL = sum(len(BY_ID[i]["events"]) for i in ORDER)

_MADE = {}


def get(case_id):
    if case_id not in _MADE:
        _MADE[case_id] = Case(BY_ID[case_id])
    return _MADE[case_id]
