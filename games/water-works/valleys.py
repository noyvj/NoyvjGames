"""Water Works -- the 36 valleys in five chapters. The numbers live in valleys_1.py .. valleys_5.py."""

from valleys_1 import VALLEYS as ONE
from valleys_2 import VALLEYS as TWO
from valleys_3 import VALLEYS as THREE
from valleys_4 import VALLEYS as FOUR
from valleys_5 import VALLEYS as FIVE

NEED_TO_OPEN = 5      # settled valleys in one chapter before the next opens

CHAPTERS = (
    {"name": "Teal Valley", "intro": "A small valley and two voices: the townsfolk, who want clean water at home, and the town clerk, who keeps the budget.",
     "valleys": ONE},
    {"name": "The Orchard Plain", "intro": "Farmers join. The same water cannot be in two places, so the share dials start to matter.", "valleys": TWO},
    {"name": "Reed Marsh", "intro": "The wetland keeper joins. The marsh needs water flowing through it, and every well draws some of its ground water away.",
     "valleys": THREE},
    {"name": "The Long River", "intro": "The village downstream joins. It only asks for the water it has always had.", "valleys": FOUR},
    {"name": "Dry Years", "intro": "All five voices, and dry years that halve the spring. A reservoir can carry water over, at a price.", "valleys": FIVE},
)
ALL = tuple(v for chapter in CHAPTERS for v in chapter["valleys"])
BY_ID = {v["id"]: v for v in ALL}
ORDER = tuple(v["id"] for v in ALL)
TOTAL = len(ALL)


def settled_in(chapter, done):
    return sum(1 for v in CHAPTERS[chapter]["valleys"] if v["id"] in done)


def is_open(chapter, done):
    """`done`: ids of settled valleys. The first chapter is always open; each later one opens at five settled in the one before."""
    return chapter == 0 or settled_in(chapter - 1, done) >= NEED_TO_OPEN
