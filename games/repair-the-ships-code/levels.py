"""All 36 repairs: six chapters of six, in the suggested order. Every chapter is open from the start."""

import levels_1
import levels_2
import levels_3
import levels_4
import levels_5
import levels_6
from sandbox import load

CHAPTERS = (
    {"id": "numbers", "name": "Numbers", "blurb": "Arithmetic and rounding.", "levels": levels_1.LEVELS},
    {"id": "choices", "name": "Choices", "blurb": "If and else, comparisons, and, or, not.", "levels": levels_2.LEVELS},
    {"id": "repeats", "name": "Repeats", "blurb": "Loops: for, while and range.", "levels": levels_3.LEVELS},
    {"id": "lists", "name": "Lists", "blurb": "Positions, building lists and adding them up.", "levels": levels_4.LEVELS},
    {"id": "words", "name": "Words", "blurb": "Strings and their methods.", "levels": levels_5.LEVELS},
    {"id": "systems", "name": "Systems", "blurb": "Tables, and functions working together.", "levels": levels_6.LEVELS},
)
ALL = tuple(lv for chapter in CHAPTERS for lv in chapter["levels"])
ORDER = tuple(lv["id"] for lv in ALL)
BY_ID = {lv["id"]: lv for lv in ALL}
TOTAL = len(ALL)
CHAPTER_OF = {lv["id"]: c for c, chapter in enumerate(CHAPTERS) for lv in chapter["levels"]}
NUMBER_OF = {lv["id"]: n for chapter in CHAPTERS for n, lv in enumerate(chapter["levels"], 1)}


def helper_ids(lid, seen=()):
    """The levels whose repaired functions a level calls, deepest first, each once."""
    out = []
    for used in BY_ID[lid]["uses"]:
        for item in helper_ids(used) + [used]:
            if item not in out:
                out.append(item)
    return out


def helper_code(lid):
    return "\n\n".join(BY_ID[i]["fix"] for i in helper_ids(lid))


def helper_trees(lid):
    return [load(BY_ID[i]["fix"]) for i in helper_ids(lid)]
