"""The cases, chapter by chapter. Data only; the cases_c*.py files hold them."""

import cases_c1

CHAPTERS = (
    {"id": "few", "name": "Too Few", "blurb": "Tiny piles and one or two tired labels.", "cases": cases_c1.CASES},
)

ALL = [c for chapter in CHAPTERS for c in chapter["cases"]]
BY_ID = {c["id"]: c for c in ALL}
ORDER = [c["id"] for c in ALL]
CHAPTER_OF = {c["id"]: i for i, chapter in enumerate(CHAPTERS) for c in chapter["cases"]}
TOTAL = len(ALL)
MISTAKES = [c for c in ALL if c["kind"]]
FINE = [c for c in ALL if not c["kind"]]
