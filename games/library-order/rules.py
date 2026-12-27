"""Reading Order: put letters and journal pages in the order they must have been written, from the details inside them. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"order": [paper index, earliest first]}. What the papers say is timeline.py."""

import levels
import timeline

CHAPTERS = levels.CHAPTERS
THING, THINGS = "bundle", "bundles"
REWARD_TITLE, REWARD_TITLE_ONE = "Sorted bundles", "New sorted bundle"

LABELS = {
    "first_solve": "First Bundle", "five_solves": "Tied with String", "one_chapter": "A Whole Drawer", "half_way": "Halfway through the Years",
    "all_solved": "Keeper of the Years", "own_hands": "Good Memory", "second_opinion": "Second Opinion",
    "every_chapter": "Something from Every Drawer", "two_chapters": "Two Drawers in Order",
}
ABOUT = {
    "framing": "A bundle of letters and journal pages, all undated, left in the cabin by the people who lived here before. Stack them with the "
               "oldest on top. Their writers, their dog and their bell are invented.",
    "how": [
        "Read what each paper says about the same things: the bridge, the well, the child, the roof and more.",
        "Those things only move one way: a bridge is posts before it is planks, and planks before it is painted.",
        "Tap one paper and then another to swap them, or use the up and down arrows. The top paper is the earliest.",
        "Every bundle has exactly one order that agrees with every detail.",
        "Keys: U undoes, C clears, N goes to the next bundle, H asks for a suggestion. Every control is a button.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every bundle is proved to have exactly one order.",
               "Every bundle is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Sort a bundle in every chapter.", 4, _visited), ("two_chapters", "Finish every bundle in two chapters.", 2, _full_chapters)]


def start(level):
    """The bundle as it was found: the order the papers are listed in, which is never the answer."""
    return {"order": list(range(len(level["docs"])))}


def solved(level, work):
    return work["order"] == level["answer"]


def move(level, work, request):
    order, a, b = list(work["order"]), request.get("a"), request.get("b")
    if request.get("do") != "swap":
        return None, "There is no such move."
    if type(a) is not int or type(b) is not int or not 0 <= a < len(order) or not 0 <= b < len(order) or a == b:
        return None, "There is no such pair of places."
    order[a], order[b] = order[b], order[a]
    return {"order": order}, "Swapped places %d and %d." % (min(a, b) + 1, max(a, b) + 1)


def clean(level, data):
    n = len(level["docs"])
    if not isinstance(data, dict) or set(data) != {"order"} or not isinstance(data["order"], list):
        return None
    order = data["order"]
    if not all(type(v) is int for v in order) or sorted(order) != list(range(n)):
        return None
    return {"order": list(order)}


def answer(level, work):
    return {"order": list(level["answer"])}


def hint(level, work):
    docs, goal, order = level["docs"], level["answer"], work["order"]
    place = next(i for i in range(len(goal)) if order[i] != goal[i])
    paper = goal[place]
    nxt = goal[place + 1] if place + 1 < len(goal) else None
    thread = timeline.linking_thread(docs, paper, nxt) if nxt is not None else None
    if thread is None:
        thread = docs[paper]["marks"][0][0]
    name = timeline.THREADS[thread][0]
    listed = ", then ".join(docs[i]["title"] for i in goal)
    return {"nudge": "Compare what the papers say about %s." % name, "hint": "Place %d from the top belongs to %s." % (place + 1, docs[paper]["title"]),
            "answer": "From the top: %s." % listed, "marks": {"doc": paper, "place": place}}


def status(level, work):
    if solved(level, work):
        return "Every paper is where its details put it."
    return "%d papers. The earliest goes on top." % len(level["docs"])


def board(level, work, marks):
    papers = [{"id": i, "title": d["title"], "kind": d["kind"], "text": timeline.body(d)} for i, d in enumerate(level["docs"])]
    return {"papers": [papers[i] for i in work["order"]], "marks": marks}
