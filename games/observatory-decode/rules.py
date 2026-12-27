"""Loop Listener: the tower hears a looping signal only in snatches. Lay the snatches round the loop until they agree, and the message reads
itself. The rules module shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"at": [start slot or None, one per snatch]}; snatch 0, the call sign, always starts at slot 0. The loop logic is loop.py."""

import levels
import loop

CHAPTERS = levels.CHAPTERS
THING, THINGS = "loop", "loops"
REWARD_TITLE, REWARD_TITLE_ONE = "Messages heard", "New message"

LABELS = {
    "first_solve": "First Message", "five_solves": "Five Loops Closed", "one_chapter": "A Full Night", "half_way": "Halfway round",
    "all_solved": "Nothing Left Unheard", "own_hands": "Trained Ear", "second_opinion": "Replay the Tape",
    "every_chapter": "Every Night Listened", "two_chapters": "Two Full Nights",
}
ABOUT = {
    "framing": "A signal repeats from somewhere beyond the trees. The tower catches it only in short snatches, out of order. Lay them round the "
               "loop so that they agree, and read the message with the key. The signal and the messages are invented.",
    "how": [
        "Choose a snatch, then tap the slot where it begins. The loop goes round: a snatch that runs past the end carries on at the start.",
        "Snatches may overlap, and where they do they must agree. The first one, the call sign, is already in place.",
        "Every slot must be heard. The loop is cut into groups; the key card says which letter each group means.",
        "Some snatches have static in them: a ? can stand for any pulse.",
        "Keys: arrows move round the loop, 2 to 9 choose a snatch, U undoes, C clears, N goes to the next loop, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every loop is proved to have exactly one reading.",
               "Every loop is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Close a loop on every night.", 4, _visited), ("two_chapters", "Close every loop on two nights.", 2, _full)]


def start(level):
    return {"at": [0] + [None] * (len(level["snatches"]) - 1)}


def solved(level, work):
    ring = loop.cover(level["size"], level["snatches"], work["at"])
    return None not in work["at"] and ring is not None and all(ring)


def move(level, work, request):
    snatches, size = level["snatches"], level["size"]
    places, do, which = list(work["at"]), request.get("do"), request.get("snatch")
    if type(which) is not int or not 0 <= which < len(snatches):
        return None, "There is no such snatch."
    if which == 0:
        return None, "The call sign stays at the start of the loop."
    if do == "lift":
        if places[which] is None:
            return None, "That snatch is not on the loop."
        places[which] = None
        return {"at": places}, "Snatch %d is off the loop." % (which + 1)
    at = request.get("at")
    if do != "place" or type(at) is not int or not 0 <= at < size:
        return None, "There is no such move."
    if places[which] == at:
        return None, "That snatch already begins there."
    bad = loop.clash(size, snatches, places, which, at)
    if bad >= 0:
        return None, "Snatch %d would disagree at slot %d." % (which + 1, bad + 1)
    places[which] = at
    return {"at": places}, "Snatch %d begins at slot %d." % (which + 1, at + 1)


def clean(level, data):
    n, size = len(level["snatches"]), level["size"]
    if not isinstance(data, dict) or set(data) != {"at"} or not isinstance(data["at"], list) or len(data["at"]) != n:
        return None
    places = data["at"]
    if places[0] != 0 or type(places[0]) is not int or not all(v is None or (type(v) is int and 0 <= v < size) for v in places):
        return None
    if loop.cover(size, level["snatches"], places) is None:
        return None
    return {"at": list(places)}


def answer(level, work):
    return {"at": list(level["answer_at"])}


def _right(level, which, at):
    ring = level["ring"]
    return all(p == "?" or ring[(at + i) % len(ring)] == p for i, p in enumerate(level["snatches"][which]))


def hint(level, work):
    places = work["at"]
    wrong = [i for i, at in enumerate(places) if at is not None and not _right(level, i, at)]
    waiting = [i for i, at in enumerate(places) if at is None]
    if wrong:
        which = wrong[0]
        nudge = "Snatch %d fits what is there now, but not the whole loop." % (which + 1)
    else:
        which = waiting[0] if waiting else 1
        nudge = "Snatch %d is a good one to place next: find what it shares with what you have." % (which + 1)
    at = level["answer_at"][which]
    listed = "; ".join("snatch %d at slot %d" % (i + 1, level["answer_at"][i] + 1) for i in range(1, len(places)))
    return {"nudge": nudge, "hint": "Snatch %d begins at slot %d." % (which + 1, at + 1),
            "answer": "Lay them like this: %s. The message is %s." % (listed, level["message"]), "marks": {"snatch": which, "slot": at}}


def status(level, work):
    ring = loop.cover(level["size"], level["snatches"], work["at"])
    if solved(level, work):
        return "The loop closes. It says %s." % level["message"]
    return "%d of %d snatches placed. %d of %d slots heard." % (sum(1 for v in work["at"] if v is not None), len(work["at"]),
                                                                  sum(1 for p in ring if p), level["size"])


def board(level, work, marks):
    places, size, k = work["at"], level["size"], level["group"]
    ring = loop.cover(size, level["snatches"], places)
    snatches = [{"id": i, "pulses": text, "words": loop.words(text), "at": places[i], "fixed": i == 0} for i, text in enumerate(level["snatches"])]
    key = [{"group": g, "words": loop.words(g), "letter": level["key"][g]} for g in sorted(level["key"])]
    return {"size": size, "group": k, "ring": ring, "letters": loop.letters(ring, k, level["key"]), "snatches": snatches, "key": key, "marks": marks}
