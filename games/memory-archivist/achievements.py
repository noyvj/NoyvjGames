"""Memory Archivist -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

All 14 are computed from facts the game keeps (memories restored, how they were restored, scraps cleaned, texts read), never stored on their own, so a
loaded save and a played one cannot disagree. None is timed, hidden, lucky or losable."""

import memories

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_memory", "First Memory", "Restore your first memory.", "restored", 1),
    ("ten_restored", "Ten Restored", "Restore 10 memories.", "restored", 10),
    ("twenty_restored", "Twenty Restored", "Restore 20 memories.", "restored", 20),
    ("all_forty", "All Forty", "Restore all 40 memories.", "restored", memories.TOTAL),
    ("kitchen_done", "Kitchen Done", "Restore all eight memories of Kitchen Hours.", "b1", 8),
    ("corridors_done", "Corridors Done", "Restore all eight memories of Corridors.", "b2", 8),
    ("garden_done", "Garden Done", "Restore all eight memories of The Garden Deck.", "b3", 8),
    ("night_done", "Night Done", "Restore all eight memories of Night Shift.", "b4", 8),
    ("last_winter", "The Last Winter", "Restore all eight memories of The Last Winter.", "b5", 8),
    ("clean_run", "Clean Run", "Restore 5 memories without pressing Check or opening the Answer.", "clean", 5),
    ("no_hints", "No Hints", "Restore 10 memories without opening any suggestion.", "nohint", 10),
    ("deep_clean", "Deep Clean", "Clean 50 corrupted scraps.", "cleaned", 50),
    ("whole_story", "Whole Story", "Open the station's timeline when every memory is restored.", "story", 1),
    ("quiet_listener", "Quiet Listener", "Read 20 restored memories to the end.", "read", 20),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)
TOTAL_ACHIEVEMENTS = len(ACHIEVEMENTS)


def facts(restored, clean, nohint, cleaned, story, read):
    done = [i for i in restored if i in memories.BY_ID]
    out = {"restored": len(done), "clean": len(clean), "nohint": len(nohint), "cleaned": len(cleaned), "story": int(bool(story)), "read": len(read)}
    for n in range(len(memories.BANKS)):
        out["b%d" % (n + 1)] = sum(1 for i in done if memories.BANK_OF[i] == n)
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
