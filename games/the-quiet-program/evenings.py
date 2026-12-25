"""The Quiet Program -- the index of the thirty Evenings: five chapters of six. Every one is open from the start."""

import evenings_1
import evenings_2
import evenings_3
import evenings_4
import evenings_5

CHAPTERS = (
    {"name": "Two Nodes", "evenings": evenings_1.EVENINGS,
     "intro": "Small nets and plain lines. Each line carries one message a beat, and Wick can hold only so many lines at once."},
    {"name": "Three Roads", "evenings": evenings_2.EVENINGS,
     "intro": "More roads, tighter deadlines, and some post for two addresses: send two copies and both cross."},
    {"name": "The Flicker", "evenings": evenings_3.EVENINGS,
     "intro": "Flickering lines work on odd beats only. On some nights a flicker makes Wick say things twice."},
    {"name": "The Forgetting", "evenings": evenings_4.EVENINGS,
     "intro": "Wick loses the first thing said, and looks straight past one line. Everything it does wrong is written on the fault card."},
    {"name": "The Last Ring", "evenings": evenings_5.EVENINGS,
     "intro": "The far stations wake. Big nets, many habits at once. Take all the time you like."},
)
ORDER = tuple(e["id"] for c in CHAPTERS for e in c["evenings"])
BY_ID = {e["id"]: e for c in CHAPTERS for e in c["evenings"]}
CHAPTER_OF = {e["id"]: n for n, c in enumerate(CHAPTERS) for e in c["evenings"]}
NAMES = tuple(BY_ID[i]["name"] for i in ORDER)
TOTAL = len(ORDER)
LAST = ORDER[-1]
