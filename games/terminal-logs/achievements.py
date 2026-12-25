"""The fourteen achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save). All are computed
from the records the game keeps, which only ever grow, so none can be lost. None is timed, hidden or lucky."""

import scripts
import shell
from fs import DIR_IDS

FILES = shell.FILES

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_login", "First Login", "Open your first file.", "read", 1),
    ("ten_files", "Ten Files", "Read 10 files.", "read", 10),
    ("deck_read", "Deck Read", "Read every file in one directory (percent of your best one).", "deck", 100),
    ("every_directory", "Every Directory", "Read a file in all nine directories.", "dirs", len(DIR_IDS)),
    ("whole_archive", "Whole Archive", "Read all %d files." % len(FILES), "read", len(FILES)),
    ("first_script", "First Script", "Run a script.", "ran", 1),
    ("all_scripts", "All Scripts", "Run all %d scripts (in any runs)." % len(scripts.SCRIPTS), "ran", len(scripts.SCRIPTS)),
    ("first_fork", "First Fork", "Make a choice at a fork.", "forks", 1),
    ("every_fork", "Every Fork", "Make a choice at all %d forks." % len(scripts.FORK_IDS), "forks", len(scripts.FORK_IDS)),
    ("first_ending", "First Ending", "Reach an ending.", "endings", 1),
    ("three_endings", "Three Endings", "Reach three different endings.", "endings", 3),
    ("every_ending", "Every Ending", "Reach all five endings.", "endings", 5),
    ("back_up", "Back Up", "Rewind 5 times.", "rewinds", 5),
    ("second_opinion", "Second Opinion", "Open all three hint steps for one next move.", "rungs", 3),
)
IDS = tuple(a[0] for a in ACHIEVEMENTS)


def facts(read, ran, endings_seen, rewinds, hints):
    per_dir = {d: [0, 0] for d in DIR_IDS}
    for path, record in FILES.items():
        per_dir[record["dir"]][1] += 1
        per_dir[record["dir"]][0] += path in read
    return {"read": len(read), "deck": max(int(100 * a / b) for a, b in per_dir.values()), "dirs": sum(1 for a, _ in per_dir.values() if a),
            "ran": len(ran), "forks": sum(1 for s in ran if s in scripts.FORK_IDS), "endings": len(endings_seen), "rewinds": rewinds,
            "rungs": max(list(hints.values()) + [0])}


def earned(fact_values):
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if fact_values.get(fact, 0) >= need]


def view(fact_values):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(fact_values.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out


def next_goals(fact_values, count=3):
    """The three-goals strip: the nearest unearned achievements, ties in manifest order."""
    open_ones = [a for a in view(fact_values) if not a["earned"]]
    open_ones.sort(key=lambda a: -a["have"] / a["need"])
    return open_ones[:count]
