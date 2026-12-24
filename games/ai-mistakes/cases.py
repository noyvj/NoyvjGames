"""All 36 cases in their six chapters. Data only; the cases_c*.py files hold them."""

import cases_c1
import cases_c2
import cases_c3
import cases_c4
import cases_c5
import cases_c6

CHAPTERS = (
    {"id": "few", "name": "Too Few", "blurb": "Tiny piles and one or two tired labels.", "cases": cases_c1.CASES},
    {"id": "same", "name": "Same Old", "blurb": "Piles that are lopsided, or that only ever show one sort of thing.", "cases": cases_c2.CASES},
    {"id": "looks", "name": "Looks Right", "blurb": "The answer is in the picture, just not where you think.", "cases": cases_c3.CASES},
    {"id": "never", "name": "Never Seen", "blurb": "Things outside the pile, and a world that moved on.", "cases": cases_c4.CASES},
    {"id": "words", "name": "Words and Meaning", "blurb": "Reading words is not the same as reading.", "cases": cases_c5.CASES},
    {"id": "sure", "name": "Sure of Itself", "blurb": "Certainty, earned and otherwise.", "cases": cases_c6.CASES},
)

ALL = [c for chapter in CHAPTERS for c in chapter["cases"]]
BY_ID = {c["id"]: c for c in ALL}
ORDER = [c["id"] for c in ALL]
CHAPTER_OF = {c["id"]: i for i, chapter in enumerate(CHAPTERS) for c in chapter["cases"]}
TOTAL = len(ALL)
MISTAKES = [c for c in ALL if c["kind"]]
FINE = [c for c in ALL if not c["kind"]]
