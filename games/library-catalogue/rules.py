"""Catalogue Sort: put the returned books back in the one order the old records describe. The rules module shared/workshop_core.py drives;
no DOM, no clock, no luck.

A board is {"shelf": [book index or null, one per place]}. The clue logic is shelf.py."""

import levels
import shelf

CHAPTERS = levels.CHAPTERS
THING, THINGS = "shelf", "shelves"
REWARD_TITLE, REWARD_TITLE_ONE = "Catalogued shelves", "New catalogued shelf"

LABELS = {
    "first_solve": "First Shelf", "five_solves": "Five Rows Tidy", "one_chapter": "A Whole Bay", "half_way": "Halfway round the Room",
    "all_solved": "Keeper of the Catalogue", "own_hands": "No Notes Needed", "second_opinion": "Second Opinion",
    "every_chapter": "Every Bay Visited", "two_chapters": "Two Full Bays",
}
ABOUT = {
    "framing": "The librarian's returned books lie in the cart, and the old records say where each one stood. Shelve them in the one order that fits "
               "every record. The librarian, the books and the authors are invented.",
    "how": [
        "Tap a book in the cart, then tap a place on the shelf. Tap a shelved book to take it back, or choose another book and tap over it to swap.",
        "Each record below says something about the books. A record can speak of a title, an author, a colour or a subject.",
        "A mark beside each record shows whether it is certain to hold, already broken, or still open.",
        "Every shelf has exactly one order that fits all its records.",
        "Keys: arrows move along the shelf, 1 to 7 choose a book in the cart, U undoes, C clears, N goes to the next shelf, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every shelf is proved to have exactly one answer.",
               "Every shelf is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Solve a shelf in every chapter.", 4, _visited), ("two_chapters", "Finish every shelf in two chapters.", 2, _full_chapters)]


def start(level):
    return {"shelf": [None] * len(level["books"])}


def solved(level, work):
    order = work["shelf"]
    return None not in order and all(shelf.holds(level["books"], order, c) for c in level["clues"])


def move(level, work, request):
    books = level["books"]
    order, do = list(work["shelf"]), request.get("do")
    slot = request.get("slot")
    if type(slot) is not int or not 0 <= slot < len(books):
        return None, "There is no such place."
    if do == "lift":
        if order[slot] is None:
            return None, "That place is already empty."
        title = books[order[slot]]["title"]
        order[slot] = None
        return {"shelf": order}, "“%s” is back in the cart." % title
    if do != "shelve":
        return None, "There is no such move."
    book = request.get("book")
    if type(book) is not int or not 0 <= book < len(books):
        return None, "There is no such book."
    if order[slot] == book:
        return None, "That book is already in that place."
    if book in order:
        order[order.index(book)] = order[slot]
    order[slot] = book
    return {"shelf": order}, "“%s” is on the shelf." % books[book]["title"]


def clean(level, data):
    n = len(level["books"])
    if not isinstance(data, dict) or set(data) != {"shelf"} or not isinstance(data["shelf"], list) or len(data["shelf"]) != n:
        return None
    order = data["shelf"]
    if not all(v is None or (type(v) is int and 0 <= v < n) for v in order):
        return None
    used = [v for v in order if v is not None]
    if len(used) != len(set(used)):
        return None
    return {"shelf": list(order)}


def answer(level, work):
    return {"shelf": list(level["answer"])}


def hint(level, work):
    books, goal, order = level["books"], level["answer"], work["shelf"]
    wrong = [p for p in range(len(goal)) if order[p] is not None and order[p] != goal[p]]
    place = wrong[0] if wrong else next(p for p in range(len(goal)) if order[p] != goal[p])
    at = [i for i, c in enumerate(level["clues"]) if c[0] in ("at", "end", "not_end")]
    pick = (at[0] if at else 0) + 1
    nudge = "The book in place %d does not belong there." % (place + 1) if wrong else "Record %d is a good place to start." % pick
    listed = "; ".join("%d: “%s”" % (p + 1, books[b]["title"]) for p, b in enumerate(goal))
    return {"nudge": nudge, "hint": "Place %d belongs to “%s”." % (place + 1, books[goal[place]]["title"]), "answer": "From left to right, %s." % listed,
            "marks": {"slot": place, "book": goal[place]}}


def status(level, work):
    order = work["shelf"]
    if solved(level, work):
        return "Every book is where the records say."
    certain = sum(1 for c in level["clues"] if shelf.state(level["books"], order, c) == "holds")
    return "%d of %d books shelved. %d of %d records are certain to hold." % (
        sum(1 for v in order if v is not None), len(order), certain, len(level["clues"]))


def board(level, work, marks):
    order = work["shelf"]
    books = [dict(b, id=i, placed=i in order) for i, b in enumerate(level["books"])]
    records = [{"number": i + 1, "text": shelf.words(c), "state": shelf.state(level["books"], order, c)} for i, c in enumerate(level["clues"])]
    return {"books": books, "shelf": list(order), "records": records, "marks": marks}
