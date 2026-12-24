"""Saboteur Puzzle -- the chapters and the authored cases, ready to use."""

import cases_1
import cases_2
import cases_3
import cases_4
import cases_5
from casetext import CASE_TEXT

CHAPTERS = (
    ("Knights and Liars", "One rule: the crew tell the truth, the saboteur may say anything. One shift.", cases_1.CASES),
    ("Rooms and Shifts", "Two shifts, and a door log that is always right.", cases_2.CASES),
    ("Roles", "An Engineer you can trust, and sometimes a Joker whose every word is untrue.", cases_3.CASES),
    ("Pairs and Fainters", "A Pair who cover for each other, and a Fainter who has one room wrong.", cases_4.CASES),
    ("Two Saboteurs", "Two failures, two saboteurs, and statements about height.", cases_5.CASES),
)
ORDER = tuple(case["id"] for _n, _i, chapter in CHAPTERS for case in chapter)
BY_ID = {case["id"]: case for _n, _i, chapter in CHAPTERS for case in chapter}
TOTAL = len(ORDER)


def chapter_of(case_id):
    """The chapter index (0 to 4) of an authored case id."""
    return int(case_id[1]) - 1


def title(case_id):
    return CASE_TEXT[case_id][0]


def opening(case_id):
    return CASE_TEXT[case_id][1]


def reasons(case_id, names):
    return [line.format(*names) for line in CASE_TEXT[case_id][2]]


def log_line(case_id):
    return CASE_TEXT[case_id][3]
