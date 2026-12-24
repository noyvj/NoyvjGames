"""Material Match -- the fourteen achievements, each worked out from what has been done, so none can be lost or missed.
achievements.json holds the same ids, names and words for the hub."""

import briefs
import extras
import materials

PAIRS = tuple(b["id"] for b in briefs.ALL if briefs.is_pair(b))
CHAPTER_SIZE = len(briefs.CHAPTERS[0]["briefs"])

# id, label, description, fact, need
ACHIEVEMENTS = (
    ("first_part", "First Part", "Make your first part.", "parts", 1),
    ("ten_parts", "Ten on the Wall", "Make ten parts.", "parts", 10),
    ("chapter", "Chapter Built", "Clear every brief in one chapter.", "chapter", CHAPTER_SIZE),
    ("full_workshop", "Full Workshop", "Clear all %d briefs." % briefs.TOTAL, "cleared", briefs.TOTAL),
    ("first_ten", "Right First Time", "Clear 10 briefs on the first check after opening them. Come back to any brief to try again.", "first", 10),
    ("first_thirty", "Practised Eye", "Clear 30 briefs on the first check after opening them.", "first", 30),
    ("half_book", "Half the Book", "Put 15 materials in the Materials Book.", "known", 15),
    ("full_book", "The Whole Book", "Put all %d materials in the Materials Book." % materials.TOTAL, "known", materials.TOTAL),
    ("first_pair", "Two at Once", "Clear a brief with two parts.", "pairs", 1),
    ("five_pairs", "Good Company", "Clear 5 briefs with two parts.", "pairs", 5),
    ("ten_views", "The Other Side", "Hear 10 points of view.", "notes", 10),
    ("all_views", "All Sides", "Hear every point of view.", "notes", len(extras.ALL_NOTES)),
    ("filtered", "Sifter", "Use the shelf's filters on 10 briefs.", "filtered", 10),
    ("second_opinion", "Second Opinion", "Ask for all three hint rungs on one brief.", "rungs", 3),
)


def facts(game):
    done = set(game.cleared)
    return {"parts": sum(len(briefs.BY_ID[b]["parts"]) for b in done),
            "chapter": max(sum(1 for b in c["briefs"] if b["id"] in done) for c in briefs.CHAPTERS),
            "cleared": len(done), "first": len(game.first), "known": len(game.known), "pairs": sum(1 for b in PAIRS if b in done),
            "notes": len(game.notes), "filtered": len(game.filtered), "rungs": max(game.hints.values(), default=0)}


def progress(game):
    have = facts(game)
    return [{"id": i, "label": label, "description": text, "have": min(have[fact], need), "need": need, "earned": have[fact] >= need}
            for i, label, text, fact, need in ACHIEVEMENTS]


def earned(game):
    return [a["id"] for a in progress(game) if a["earned"]]


def manifest():
    return {"achievements": [{"id": i, "label": label, "description": text} for i, label, text, _fact, _need in ACHIEVEMENTS]}
