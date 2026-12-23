"""Teach the Machine -- achievements (the hub-wide framework: a static manifest `achievements.json` plus `achievements_earned` in the save).

Everything is computed from facts about the player's progress (the lessons cleared, the notebook, the tally), never stored separately, so a
loaded save and a played one can never disagree and the saved list is a write-only projection that load never reads back. All fourteen are
reachable by plain play (a test plays them), none is hidden, none is timed or luck-based, and every one shows a number so the player can see
how close they are. Three of them (All Forty, Fair Treatment, Full Notebook) need the Fair Treatment shelf, so they wait for it if the
player switched it off in Settings (nothing is lost). Nothing here reads a clock or a random source.
"""

import lessons
import why

TOTAL = lessons.TOTAL
SHELF_SIZE = len(lessons.SHELVES[lessons.FAIR_SHELF]["lessons"])
BOOK = len(why.CATEGORY_IDS) + TOTAL                  # every kind of mistake found, plus a "what Pip learned" card for every lesson

# (id, label, description, fact, need)
ACHIEVEMENTS = (
    ("first_lesson", "First Lesson", "Clear your first lesson.", "cleared", 1),
    ("ten_cleared", "Ten Cleared", "Clear 10 lessons.", "cleared", 10),
    ("twenty_five_cleared", "Twenty-Five Cleared", "Clear 25 lessons.", "cleared", 25),
    ("all_forty", "All Forty", "Clear all %d lessons." % TOTAL, "cleared", TOTAL),
    ("shelf_done", "Shelf Done", "Clear every lesson on one shelf.", "shelves", 1),
    ("three_shelves", "Three Shelves", "Clear every lesson on three shelves.", "shelves", 3),
    ("why_opened", "Why Opened", "Open a Why on a wrong answer.", "whys", 1),
    ("why_collected", "Why Collected", "Find all %d kinds of mistake for the Failure Notebook." % len(why.CATEGORY_IDS), "notebook", len(why.CATEGORY_IDS)),
    ("the_right_few", "The Right Few", "Clear 10 lessons with exactly the right features.", "best", 10),
    ("less_is_more", "Less Is More", "Clear a lesson with fewer features switched on than it started with.", "less", 1),
    ("shortcut_spotted", "Shortcut Spotted", "Open a Why on a Shortcut mistake.", "shortcut", 1),
    ("fair_treatment", "Fair Treatment", "Clear every lesson on the Fair Treatment shelf.", "fair", SHELF_SIZE),
    ("tutors_patience", "Tutor's Patience", "Press Train 50 times.", "trains", 50),
    ("full_notebook", "Full Notebook", "Find every kind of mistake and keep a card for every lesson (%d in all)." % BOOK, "book", BOOK),
)

IDS = tuple(a[0] for a in ACHIEVEMENTS)
FACTS = ("cleared", "shelves", "whys", "notebook", "best", "less", "shortcut", "fair", "trains", "book")


def facts_of(cleared, tally, notebook):
    """The numbers the achievements read: `cleared` (lesson id -> the switched-on features of the clear), `tally` (trains, whys...) and
    `notebook` (kind of mistake -> lessons where an example was found)."""
    found = sum(1 for c in why.CATEGORY_IDS if notebook.get(c))
    return {
        "cleared": len(cleared),
        "shelves": lessons.shelves_finished(cleared),
        "whys": tally.get("whys", 0),
        "notebook": found,
        "best": sum(1 for lid, on in cleared.items() if list(on) == list(lessons.BY_ID[lid]["best"])),
        "less": sum(1 for lid, on in cleared.items() if len(on) < len(lessons.BY_ID[lid]["start"])),
        "shortcut": 1 if notebook.get("shortcut") else 0,
        "fair": lessons.shelf_done(cleared, lessons.FAIR_SHELF),
        "trains": tally.get("trains", 0),
        "book": found + len(cleared),
    }


def earned(facts):
    """The ids earned right now, in manifest order."""
    return [i for i, _l, _d, fact, need in ACHIEVEMENTS if facts.get(fact, 0) >= need]


def view(facts):
    out = []
    for i, label, description, fact, need in ACHIEVEMENTS:
        have = min(facts.get(fact, 0), need)
        out.append({"id": i, "label": label, "description": description, "earned": have >= need, "have": have, "need": need})
    return out
