"""Loadout Lab -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (the builds filed, the Broken stamps, the parts run, the pair bonuses run), so a loaded save and a played
one cannot disagree. None is timed, hidden, lucky or losable."""

import calc
import challenges
import parts

PAIRS_NEEDED = 10
BUILDS_NEEDED = 200
CONVERSION_CHAPTER = 3       # index of the Conversions chapter

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_pass", "First Pass", "Pass your first challenge.", "passed", 1),
    ("ten_passes", "Ten Passes", "Pass 10 challenges.", "passed", 10),
    ("twenty_passes", "Twenty Passes", "Pass 20 challenges.", "passed", 20),
    ("forty_passes", "Forty Passes", "Pass all 40 challenges.", "passed", challenges.TOTAL),
    ("first_broken", "First Broken", "File a Broken stamp: build the most overpowered thing a bench allows.", "broken", 1),
    ("ten_broken", "Ten Broken", "File 10 Broken stamps.", "broken", 10),
    ("all_broken", "All Broken", "File all 40 Broken stamps.", "broken", challenges.TOTAL),
    ("pair_bonus", "Pair Bonus", "Run builds that switch on %d pair bonuses in all." % PAIRS_NEEDED, "pairs", PAIRS_NEEDED),
    ("cool_head", "Cool Head", "Pass a challenge with a build at Heat 0.", "heat0", 1),
    ("light_load", "Light Load", "Pass a challenge with a build of Mass 5 or less.", "light", 1),
    ("found_all", "Found Them All", "Find every passing build of one challenge.", "complete", 1),
    ("parts_shelf", "Parts Shelf", "Run every one of the 24 parts at least once.", "used", 24),
    ("conversion_done", "Conversion Done", "Pass all eight challenges of Conversions.", "conversion", 8),
    ("one_of_everything", "One Of Everything", "File %d different passing builds." % BUILDS_NEEDED, "builds", BUILDS_NEEDED),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(found, broken, used, pairs):
    """`found`: {challenge id: [passing build codes]}; `broken`: challenge ids; `used`: part ids run; `pairs`: pair bonuses run."""
    stats = [calc.table(challenges.BY_ID[c]["rig"])[code] for c, codes in found.items() for code in codes]
    shelf = set(used) | {p["id"] for codes in found.values() for code in codes for p in parts.parts_of(code)}
    return {
        "passed": sum(1 for codes in found.values() if codes),
        "broken": len(broken),
        "pairs": pairs,
        "heat0": int(any(s["heat"] == 0 for s in stats)),
        "light": int(any(s["mass"] <= 5 for s in stats)),
        "complete": int(any(len(codes) >= challenges.BY_ID[c]["passes"] for c, codes in found.items())),
        "used": len(shelf),
        "conversion": sum(1 for c, codes in found.items() if codes and challenges.CHAPTER_OF[c] == CONVERSION_CHAPTER),
        "builds": sum(len(codes) for codes in found.values()),
    }


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}
