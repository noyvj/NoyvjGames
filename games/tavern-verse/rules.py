"""Singer's Verses: put a scrambled song back together by beats, rhyme, sentence stops and the singer's notes. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck. Every song is made up for this game.

A board is {"slots": [line index or null, one per place]}. The fitting logic is song.py."""

import levels
import song

CHAPTERS = levels.CHAPTERS
THING, THINGS = "song", "songs"
REWARD_TITLE, REWARD_TITLE_ONE = "The songbook", "New song for the book"

LABELS = {
    "first_solve": "First Verse", "five_solves": "In Good Voice", "one_chapter": "A Full Set", "half_way": "Half the Songbook",
    "all_solved": "Keeper of Songs", "own_hands": "By Ear", "second_opinion": "Second Opinion",
    "every_chapter": "Every Page Turned", "two_chapters": "Two Sets Sung",
}
ABOUT = {
    "framing": "The singer's pages fell by the fire and the lines are out of order. Hedda wants the songs for the book. Every song here was made up "
               "for this game.",
    "how": [
        "Tap a line, then tap a place. Tap a filled place with no line chosen to take the line out.",
        "Each place asks for a number of beats, shown as dots. Every line shows how many beats it has.",
        "Places with the same letter rhyme with each other. Places with different letters do not. Each line shows its rhyme sound.",
        "A line ending with a full stop closes a sentence, so the next line starts with a capital. Any other line carries straight on, so the next starts small.",
        "The singer's notes settle what the shape leaves open. Every song has exactly one order.",
        "Keys: up and down move between places, U undoes, C clears, N goes to the next song, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every song is proved to have exactly one order.",
               "Every song is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Restore a song in every chapter.", 4, _visited), ("two_chapters", "Finish every song in two chapters.", 2, _full_chapters)]


def start(level):
    return {"slots": [None] * len(level["lines"])}


def solved(level, work):
    return song.fits(level, work["slots"])


def move(level, work, request):
    count = len(level["lines"])
    slots, do, slot = list(work["slots"]), request.get("do"), request.get("slot")
    if type(slot) is not int or not 0 <= slot < count:
        return None, "There is no such place."
    if do == "lift":
        if slots[slot] is None:
            return None, "That place is empty."
        slots[slot] = None
        return {"slots": slots}, "Line taken out."
    if do != "put":
        return None, "There is no such move."
    line = request.get("line")
    if type(line) is not int or not 0 <= line < count:
        return None, "There is no such line."
    if slots[slot] == line:
        return None, "That line is already there."
    if line in slots:
        slots[slots.index(line)] = slots[slot]
    slots[slot] = line
    return {"slots": slots}, "Line set as line %d." % (slot + 1)


def clean(level, data):
    count = len(level["lines"])
    if not isinstance(data, dict) or set(data) != {"slots"} or not isinstance(data["slots"], list) or len(data["slots"]) != count:
        return None
    slots = data["slots"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in slots):
        return None
    used = [v for v in slots if v is not None]
    return {"slots": list(slots)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"slots": list(range(len(level["lines"])))}


def status(level, work):
    slots = work["slots"]
    if solved(level, work):
        return "The song is whole again."
    bad = sum(bool(song.problems(level, slots, p)) for p in range(len(slots)))
    bad_notes = sum(song.note_holds(level, slots, n) is False for n in level["notes"])
    line = "%d of %d lines placed." % (sum(v is not None for v in slots), len(slots))
    if bad or bad_notes:
        parts = (["%d place%s off" % (bad, "" if bad == 1 else "s")] if bad else []) + (["%d note%s broken" % (bad_notes, "" if bad_notes == 1 else "s")] if bad_notes else [])
        return "%s %s." % (line, ", ".join(parts))
    return line + " Nothing is out of place."


def hint(level, work):
    slots = work["slots"]
    wrong = [p for p, v in enumerate(slots) if v is not None and v != p]
    place = wrong[0] if wrong else next((p for p, v in enumerate(slots) if v is None), 0)
    beats = level["lines"][place]["beats"]
    if wrong:
        nudge = "The line in place %d does not belong there." % (place + 1)
    else:
        nudge = "Look at place %d: it needs %d beats and %s." % (place + 1, beats,
                                                                 "starts a sentence" if place == 0 or song.ends_sentence(level["lines"][place - 1]) else "carries on a sentence")
    return {"nudge": nudge, "hint": "Place %d: \u201c%s\u201d" % (place + 1, level["lines"][place]["text"]),
            "answer": "The whole song: %s" % " / ".join(line["text"] for line in level["lines"]), "marks": {"slot": place, "line": place}}


def board(level, work, marks):
    slots, lines = work["slots"], level["lines"]
    places = [{"beats": beats, "letter": letter, "line": slots[p], "problems": song.problems(level, slots, p)} for p, (beats, letter) in enumerate(song.shape(level))]
    states = {True: "kept", False: "broken", None: "open"}
    notes = [{"words": song.note_words(level, n), "state": states[song.note_holds(level, slots, n)]} for n in level["notes"]]
    tray = [{"index": i, "text": lines[i]["text"], "beats": lines[i]["beats"], "rhyme": lines[i]["rhyme"], "placed": i in slots} for i in level["start"]]
    return {"places": places, "tray": tray, "notes": notes, "marks": marks}
