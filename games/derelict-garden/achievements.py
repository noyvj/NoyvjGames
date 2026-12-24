"""Derelict Garden -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (beds grown, sections restored, cards, placements), never stored on their own. Everything they count only
ever goes up, so none can be lost. None is timed, hidden or lucky."""

import plants
import sections

HERBS = len(plants.of_shelf("herb"))
LEAVES = len(plants.of_shelf("leaf"))
RARITIES = len(plants.of_shelf("rarity"))

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_sprout", "First Sprout", "Grow your first sprout.", "sprouts", 1),
    ("ten_sprouts", "Ten Sprouts", "Grow 10 beds to sprout or more.", "sprouts", 10),
    ("first_section", "First Section", "Restore a section: every bed in full bloom at once.", "restored", 1),
    ("six_sections", "Six Sections", "Restore 6 sections.", "restored", 6),
    ("twelve_sections", "Twelve Sections", "Restore all %d sections." % sections.TOTAL, "restored", sections.TOTAL),
    ("full_bloom", "Full Bloom", "Bring 30 beds to full bloom.", "bloom", 30),
    ("greenhouse_book", "Greenhouse Book", "Fill 30 cards in the Greenhouse Book.", "cards", 30),
    ("whole_book", "Whole Book", "Fill all %d cards." % plants.TOTAL, "cards", plants.TOTAL),
    ("herb_shelf", "Herb Shelf", "Fill every herb card (%d)." % HERBS, "herbs", HERBS),
    ("salad_bar", "Salad Bar", "Fill every salad leaf card (%d)." % LEAVES, "leaves", LEAVES),
    ("rarities", "Rarities", "Fill all %d ship rarity cards." % RARITIES, "rarities", RARITIES),
    ("tidy_beds", "Tidy Beds", "Restore a section within its tidy number of placements (Empty the section lets you try again).", "tidy", 1),
    ("moved_things", "Moved Things", "Rearrange a section twice after something has grown. Nothing is lost.", "moved", 2),
    ("moss_approves", "Moss Approves", "Place 1,000 fixtures. Moss keeps count.", "placements", 1000),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(best, restored, found, tidy, moved, placements):
    """best: section id -> stage per instance; restored, tidy: section ids; found: plant ids; moved: section id -> rearrangements."""
    stages = [s for row in best.values() for s in row]
    return {"sprouts": sum(1 for s in stages if s >= 1), "bloom": sum(1 for s in stages if s >= 3), "restored": len(restored),
            "cards": len(found), "herbs": sum(1 for p in found if plants.BY_ID[p]["shelf"] == "herb"),
            "leaves": sum(1 for p in found if plants.BY_ID[p]["shelf"] == "leaf"),
            "rarities": sum(1 for p in found if plants.BY_ID[p]["shelf"] == "rarity"), "tidy": len(tidy),
            "moved": max(list(moved.values()) + [0]), "placements": placements}


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
        out[-1]["quiet"] = far_off(out[-1])         # kept out of the shared next-up chip too
    return out


def summary(fact_values):
    n = len(earned(fact_values))
    return {"earned": n, "total": TOTAL_ACHIEVEMENTS, "text": "%d of %d achievements earned" % (n, TOTAL_ACHIEVEMENTS)}


LONG_HAUL = "moss_approves"       # a very long count: it only counts as a next goal once it is halfway there


def far_off(entry):
    return entry["id"] == LONG_HAUL and 2 * entry["have"] < entry["need"]


def next_goals(fact_values, count=3):
    """The three-goals strip: the achievements not yet earned, the nearest first (ties in manifest order)."""
    open_ones = [a for a in view(fact_values) if not a["earned"]]
    open_ones.sort(key=lambda a: (far_off(a), -a["have"] / a["need"]))
    return open_ones[:count]
