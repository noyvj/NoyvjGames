"""Torn Page: rejoin the scraps of a ledger page by their torn edges and by what is written on them. The rules module shared/workshop_core.py
drives; no DOM, no clock, no luck.

A board is {"spots": [scrap index or null, row by row]}. The fitting logic is page.py."""

import levels
import page

CHAPTERS = levels.CHAPTERS
THING, THINGS = "page", "pages"
REWARD_TITLE, REWARD_TITLE_ONE = "Mended pages", "New mended page"

LABELS = {
    "first_solve": "First Mending", "five_solves": "Paste and Patience", "one_chapter": "A Whole Quire", "half_way": "Half the Ledger",
    "all_solved": "Bound Again", "own_hands": "Sharp Eyes", "second_opinion": "Second Opinion",
    "every_chapter": "A Page from Each Quire", "two_chapters": "Two Quires Whole",
}
ABOUT = {
    "framing": "Someone who kept the cabin before you kept a ledger, and its pages came apart. Lay the scraps back in the frame so the tears meet "
               "and the words read on. The ledger and everyone in it are invented.",
    "how": [
        "Tap a scrap in the pile, then tap a space in the frame. Tap a placed scrap to lift it, or pick another and tap over it to swap.",
        "Torn edges have shapes: wave, point, notch, step and saw. Two scraps meet when their edges have the same shape. The outside of the page is straight.",
        "Edges alone are not always enough, so read the words: every line of the finished page reads in full.",
        "A cross marks a join that does not meet.",
        "Keys: arrows move across the frame, U undoes, C clears, N goes to the next page, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every page is proved to read only one way.",
               "Every page is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Solve a page in every chapter.", 4, _visited), ("two_chapters", "Finish every page in two chapters.", 2, _full_chapters)]


def start(level):
    return {"spots": [None] * len(level["home"])}


def solved(level, work):
    spots = work["spots"]
    return None not in spots and not page.bad_joins(level, spots) and page.lines_of(level, spots) == level["text"]


def move(level, work, request):
    count = len(level["home"])
    spots, do, spot = list(work["spots"]), request.get("do"), request.get("spot")
    if type(spot) is not int or not 0 <= spot < count:
        return None, "There is no such space."
    if do == "lift":
        if spots[spot] is None:
            return None, "That space is already empty."
        spots[spot] = None
        return {"spots": spots}, "The scrap is back in the pile."
    if do != "place":
        return None, "There is no such move."
    i = request.get("piece")
    if type(i) is not int or not 0 <= i < count:
        return None, "There is no such scrap."
    if spots[spot] == i:
        return None, "That scrap is already there."
    if i in spots:
        spots[spots.index(i)] = spots[spot]
    spots[spot] = i
    broken = any(s == spot for s, _ in page.bad_joins(level, spots))
    return {"spots": spots}, "Laid, but an edge does not meet." if broken else "Laid in the frame."


def clean(level, data):
    count = len(level["home"])
    if not isinstance(data, dict) or set(data) != {"spots"} or not isinstance(data["spots"], list) or len(data["spots"]) != count:
        return None
    spots = data["spots"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in spots):
        return None
    used = [v for v in spots if v is not None]
    return {"spots": list(spots)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"spots": page.answer(level)}


def _where(level, spot):
    r, c = divmod(spot, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    goal, spots = page.answer(level), work["spots"]
    wrong = [s for s in range(len(goal)) if spots[s] is not None and spots[s] != goal[s]]
    spot = wrong[0] if wrong else next(s for s in range(len(goal)) if spots[s] != goal[s])
    nudge = ("The scrap in %s does not belong there." % _where(level, spot)) if wrong else \
        "Corners have two straight edges: find the scrap for the first empty space."
    text = page.fragment(level, spot)
    lines = "; ".join("line %d reads “%s”" % (i + 1, line) for i, line in enumerate(level["text"]))
    words = next((row.strip() for row in text if row.strip()), None)   # a scrap from the foot of a page may start blank
    which = "the scrap that begins “%s”" % words if words else "the blank scrap"
    return {"nudge": nudge, "hint": "%s takes %s." % (_where(level, spot).capitalize(), which),
            "answer": "The finished page: %s." % lines, "marks": {"spot": spot, "piece": goal[spot]}}


def status(level, work):
    spots = work["spots"]
    if solved(level, work):
        return "The page is whole and reads again."
    bad = len(page.bad_joins(level, spots))
    return "%d of %d scraps placed. %s" % (sum(1 for v in spots if v is not None), len(spots),
                                          "Every placed edge meets." if not bad else "%d edge%s not meet." % (bad, " does" if bad == 1 else "s do"))


def board(level, work, marks):
    spots = work["spots"]
    scraps = [dict(page.piece(level, i), id=i, placed=i in spots, words=page.describe(level, i)) for i in range(len(spots))]
    bad = [list(b) for b in page.bad_joins(level, spots)]
    return {"rows": level["rows"], "cols": level["cols"], "width": page.width_of(level), "spots": list(spots), "scraps": scraps, "bad": bad,
            "page": level["text"] if solved(level, work) else [], "marks": marks}
