"""Loadout Lab -- the index of the 40 challenges: chapter names, order and the opening rule. The data is in challenges_1.py .. challenges_5.py.

A challenge: id (saved, never rename), name, brief, rig (rigs.py), head (the stat the brief is about), req ((stat, "min"/"max"/"eq", number), ...),
passes (how many builds meet every requirement), par (the lowest Mass among them), broken (the one build with the most of `head` on that bench).
`passes`, `par` and `broken` are checked against the full enumeration by tests/test_challenges.py."""

import challenges_1
import challenges_2
import challenges_3
import challenges_4
import challenges_5

OPEN_AT = 5      # passes in a chapter that open the next one

CHAPTERS = (
    {"name": "First Builds", "intro": "Exact numbers. Get to know the shelf.", "challenges": challenges_1.CHALLENGES},
    {"name": "Heat and Haul", "intro": "Floors to reach and ceilings not to cross.", "challenges": challenges_2.CHALLENGES},
    {"name": "Pairs", "intro": "Two parts that share a trait do more together. Every pass here uses a pair bonus.", "challenges": challenges_3.CHALLENGES},
    {"name": "Conversions", "intro": "Some Tools turn one number into another. Every pass here uses one.", "challenges": challenges_4.CHALLENGES},
    {"name": "The Whole Lab", "intro": "All five dials are checked.", "challenges": challenges_5.CHALLENGES},
)

BY_ID = {c["id"]: c for chapter in CHAPTERS for c in chapter["challenges"]}
ORDER = tuple(c["id"] for chapter in CHAPTERS for c in chapter["challenges"])
CHAPTER_OF = {c["id"]: n for n, chapter in enumerate(CHAPTERS) for c in chapter["challenges"]}
TOTAL = len(ORDER)
PASS_TOTAL = sum(c["passes"] for c in BY_ID.values())
