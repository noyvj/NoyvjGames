"""Fog Rescue -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (woods cleared, flame marks, who came home, one dead end walked out of), never stored on their own, so a
loaded save and a played one cannot disagree. None is timed, hidden, lucky or losable."""

import cast
import wood
import woods

TAGS_NEEDED = 10

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_light", "First Light", "Lead everyone home in your first wood.", "cleared", 1),
    ("ten_woods", "Ten Woods", "Clear 10 woods.", "cleared", 10),
    ("twenty_woods", "Twenty Woods", "Clear 20 woods.", "cleared", 20),
    ("all_forty", "All Forty", "Clear all 40 woods.", "cleared", woods.TOTAL),
    ("edge_done", "The Edge", "Clear all eight woods of The Edge.", "c1", 8),
    ("orchard_done", "The Orchard", "Clear all eight woods of The Orchard.", "c2", 8),
    ("bog_done", "The Bog", "Clear all eight woods of The Bog.", "c3", 8),
    ("road_done", "The Old Road", "Clear all eight woods of The Old Road.", "c4", 8),
    ("heart_done", "Heart of the Wood", "Clear all eight woods of The Heart of the Wood.", "c5", 8),
    ("every_creature", "Every Creature", "Bring home a Fawn, a Traveller, an Owl, a Fox and a Lamb.", "kinds", len(wood.KINDS)),
    ("twelve_travellers", "Twelve Travellers", "Bring home all twelve named travellers.", "travellers", len(cast.TRAVELLERS)),
    ("few_flames", "Few Flames", "Earn %d flame marks (a wood cleared with the fewest lanterns)." % TAGS_NEEDED, "tags", TAGS_NEEDED),
    ("fox_door", "Fox at the Door", "Lead a Fox home.", "fox", 1),
    ("waiting", "Waiting Patiently", "Step back or Restore out of a spot from which nobody could get home.", "waited", 1),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(cleared, tags, waited):
    """`cleared`, `tags`: wood ids; `waited`: has a dead end been walked out of."""
    done = [i for i in cleared if i in woods.BY_ID]
    kinds, travellers = set(), set()
    for wood_id in done:
        data = woods.BY_ID[wood_id]
        for row in data["map"]:
            kinds.update(wood.LETTERS[ch] for ch in row if ch in wood.LETTERS)
        travellers.update(data["names"])
    out = {"cleared": len(done), "kinds": len(kinds), "travellers": len(travellers), "tags": sum(1 for i in tags if i in woods.BY_ID),
           "fox": int("fox" in kinds), "waited": int(bool(waited))}
    for n in range(len(woods.CHAPTERS)):
        out["c%d" % (n + 1)] = sum(1 for i in done if woods.CHAPTER_OF[i] == n)
    return out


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
