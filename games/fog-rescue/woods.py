"""Fog Rescue -- the forty woods in five chapters, in order. The data lives in woods_1.py .. woods_5.py."""

import woods_1
import woods_2
import woods_3
import woods_4
import woods_5

OPEN_AT = 5          # this many woods of a chapter cleared opens the next chapter

CHAPTERS = (
    {"name": "The Edge", "intro": "Where the old road leaves the fields. A Fawn walks all the way to your light; a traveller takes three steps at a time.",
     "woods": woods_1.WOODS},
    {"name": "The Orchard", "intro": "Old fruit trees, thick as walls. The Owl glides over them to a lantern no more than two tiles away.",
     "woods": woods_2.WOODS},
    {"name": "The Bog", "intro": "The paths twist and your flame cannot jump far. Lanterns carry less light down here: watch the rings.",
     "woods": woods_3.WOODS},
    {"name": "The Old Road", "intro": "The Fox keeps two steps from a lamp, coming closer or slipping back. The Lamb ignores lamps and trots after "
     "whoever is nearest.", "woods": woods_4.WOODS},
    {"name": "The Heart of the Wood", "intro": "Everyone at once, each in their own way.", "woods": woods_5.WOODS},
)

ALL = tuple(w for chapter in CHAPTERS for w in chapter["woods"])
BY_ID = {w["id"]: w for w in ALL}
ORDER = tuple(w["id"] for w in ALL)
TOTAL = len(ALL)
CHAPTER_OF = {w["id"]: i for i, chapter in enumerate(CHAPTERS) for w in chapter["woods"]}
