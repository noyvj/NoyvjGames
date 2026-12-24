"""Shared Station -- the twelve waves and the three sample crews (all invented), so visiting works with no friends at all."""

import card
import deeds

WAVES = (
    "Lamp left on for you.", "The kettle is still warm.", "I waved from the window.", "Your corridors are lovely.",
    "Left a chair by the viewport.", "The lights looked good from outside.", "Watered the seedlings on my way past.",
    "Quietly impressed.", "Come and see mine some time.", "That is a good place to sit for a while.",
    "Closed the door softly behind me.", "See you next orbit.",
)


def _rooms(numbers):
    return {deeds.ORDER[n - 1] for n in numbers}


CREWS = (
    {"id": "kettle", "name": [0, 1], "date": "20261201", "wave": 2,
     "about": "Night cooks on a slow orbit. They finish one thing before they start the next.",
     "lit": _rooms([1, 2, 3, 9, 11, 14, 18, 20, 21, 24, 28, 32, 34, 36, 39, 41, 43, 44, 49, 51, 55, 58])},
    {"id": "otter", "name": [5, 2], "date": "20261210", "wave": 6,
     "about": "A two-person ship that likes the puzzle decks and keeps meaning to tidy the rest.",
     "lit": _rooms([3, 6, 7, 11, 12, 15, 16, 19, 22, 24, 27, 30] + list(range(31, 41)) + [41, 42, 43, 44, 46, 51, 53, 57, 60])},
    {"id": "moth", "name": [8, 7], "date": "20261218", "wave": 1,
     "about": "Old hands. Their lantern has been burning a long while, and there is still a dark room or two.",
     "lit": _rooms([n for n in range(1, 61) if n % 4 != 0])},
)
BY_ID = {c["id"]: c for c in CREWS}


def title(crew):
    return "The %s crew" % card.name_text(crew["name"])
