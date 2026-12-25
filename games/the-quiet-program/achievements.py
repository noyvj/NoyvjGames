"""The Quiet Program -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps, never stored on their own, so a loaded save and a played one cannot disagree. None is timed,
hidden, lucky or losable."""

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_evening", "First Evening", "Keep your first Evening with Wick (any result).", "kept", 1),
    ("ten_evenings", "Ten Evenings", "Keep 10 Evenings.", "kept", 10),
    ("chapter_kept", "Chapter Kept", "Keep all six Evenings of one chapter.", "chapter", 6),
    ("whole_net", "Whole Net", "Keep all 30 Evenings.", "kept", 30),
    ("delivered", "Delivered", "Deliver everything on one Evening.", "delivered", 1),
    ("twenty_delivered", "Twenty Delivered", "Deliver everything on 20 Evenings.", "delivered", 20),
    ("every_delivered", "Every One Delivered", "Deliver everything on all 30 Evenings.", "delivered", 30),
    ("first_fragment", "First Fragment", "Keep your first memory fragment.", "fragments", 1),
    ("twenty_fragments", "Twenty Fragments", "Keep 20 memory fragments.", "fragments", 20),
    ("everything_kept", "Everything Kept", "Keep all 40 memory fragments.", "fragments", 40),
    ("short_way", "Short Way", "Deliver 5 Evenings in as few advice lines as can be done.", "short", 5),
    ("remembered", "Remembered", "Deliver a forgetful Evening by saying “Remember this”.", "remembered", 1),
    ("quiet_company", "Quiet Company", "Sit through all three Quiet Hours.", "hours", 3),
    ("three_endings", "Three Endings", "See all three endings.", "endings", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(kept, delivered, fragments, short, remembered, hours, endings, evening_ids):
    """`kept`, `delivered`, `short`: Evening ids; `fragments`: fragment ids; `evening_ids`: all thirty in order."""
    chapters = [sum(1 for e in evening_ids[i:i + 6] if e in kept) for i in range(0, len(evening_ids), 6)]
    return {"kept": sum(1 for e in evening_ids if e in kept), "chapter": max(chapters or [0]),
            "delivered": sum(1 for e in evening_ids if e in delivered), "fragments": len(fragments),
            "short": sum(1 for e in evening_ids if e in short), "remembered": int(bool(remembered)), "hours": len(hours), "endings": len(endings)}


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
