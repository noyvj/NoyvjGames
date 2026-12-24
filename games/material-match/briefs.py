"""Material Match -- the chapters and their briefs. The order is only a suggestion: everything is open from the start."""

import briefs_c1
import briefs_c2
import briefs_c3
import briefs_c4
import briefs_c5

CHAPTER_MODULES = (briefs_c1, briefs_c2, briefs_c3, briefs_c4, briefs_c5)
CHAPTERS = tuple({"id": m.CHAPTER_ID, "name": m.NAME, "blurb": m.BLURB, "briefs": m.BRIEFS} for m in CHAPTER_MODULES)
ALL = tuple(b for c in CHAPTERS for b in c["briefs"])
BY_ID = {b["id"]: b for b in ALL}
CHAPTER_OF = {b["id"]: c["id"] for c in CHAPTERS for b in c["briefs"]}
TOTAL = len(ALL)


def is_pair(brief):
    return len(brief["parts"]) > 1


def views_of(brief):
    return brief.get("views", ())
