"""Map Restoration: fit the fragments of a torn survey map back together so coastlines and roads carry on. The rules module
shared/workshop_core.py drives; no DOM, no clock, no luck.

A board is {"spots": [fragment index or null, row by row]}. The fitting logic is chart.py."""

import chart
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "map", "maps"
REWARD_TITLE, REWARD_TITLE_ONE = "Restored maps", "New restored map"

LABELS = {
    "first_solve": "First Sheet", "five_solves": "Steady Hand", "one_chapter": "A Whole Folio", "half_way": "Half the Country",
    "all_solved": "Cartographer", "own_hands": "Good Bearings", "second_opinion": "Second Opinion",
    "every_chapter": "Sheets from Every Folio", "two_chapters": "Two Folios Whole",
}
ABOUT = {
    "framing": "The old survey of the forest and its waters lies in pieces in the map drawer. Lay each fragment back where coast and road carry "
               "straight on. The places on it are invented.",
    "how": [
        "Tap a fragment in the pile, then tap a space. Tap a placed fragment to lift it, or pick another and tap over it to swap.",
        "Where two fragments touch, land meets land, water meets water and roads meet roads at the same point.",
        "Pencil marks on the old frame show what the outside edge of the map must be. Later folios have fewer marks.",
        "A cross marks a join that does not meet. Every map fits together in exactly one way. Fragments are never turned.",
        "Keys: arrows move across the map, U undoes, C clears, N goes to the next map, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every map is proved to fit one way only.",
               "Every map is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full_chapters(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Restore a map in every chapter.", 4, _visited), ("two_chapters", "Finish every map in two chapters.", 2, _full_chapters)]


def start(level):
    return {"spots": [None] * len(level["tiles"])}


def solved(level, work):
    return None not in work["spots"] and not chart.bad_joins(level, work["spots"])


def move(level, work, request):
    count = len(level["tiles"])
    spots, do, spot = list(work["spots"]), request.get("do"), request.get("spot")
    if type(spot) is not int or not 0 <= spot < count:
        return None, "There is no such space."
    if do == "lift":
        if spots[spot] is None:
            return None, "That space is already empty."
        spots[spot] = None
        return {"spots": spots}, "The fragment is back in the pile."
    if do != "place":
        return None, "There is no such move."
    i = request.get("piece")
    if type(i) is not int or not 0 <= i < count:
        return None, "There is no such fragment."
    if spots[spot] == i:
        return None, "That fragment is already there."
    if i in spots:
        spots[spots.index(i)] = spots[spot]
    spots[spot] = i
    broken = any(s == spot for s, _ in chart.bad_joins(level, spots))
    return {"spots": spots}, "Laid, but a line does not carry on." if broken else "Laid on the map."


def clean(level, data):
    count = len(level["tiles"])
    if not isinstance(data, dict) or set(data) != {"spots"} or not isinstance(data["spots"], list) or len(data["spots"]) != count:
        return None
    spots = data["spots"]
    if not all(v is None or (type(v) is int and 0 <= v < count) for v in spots):
        return None
    used = [v for v in spots if v is not None]
    return {"spots": list(spots)} if len(used) == len(set(used)) else None


def answer(level, work):
    return {"spots": chart.answer(level)}


def _where(level, spot):
    r, c = divmod(spot, level["cols"])
    return "row %d, column %d" % (r + 1, c + 1)


def hint(level, work):
    goal, spots = chart.answer(level), work["spots"]
    wrong = [s for s in range(len(goal)) if spots[s] is not None and spots[s] != goal[s]]
    if wrong:
        spot, nudge = wrong[0], "The fragment in %s does not belong there." % _where(level, wrong[0])
    else:
        marked = {m[0] for m in level["frame"]}
        empty = [s for s in range(len(goal)) if spots[s] != goal[s]]
        spot = max(empty, key=lambda s: (sum(m[0] == s for m in level["frame"]), -s)) if marked else empty[0]
        nudge = "Start where the frame says most: look at %s." % _where(level, spot)
    tile = level["tiles"][goal[spot]]
    return {"nudge": nudge, "hint": "The fragment for %s has %s." % (_where(level, spot), chart.describe(tile)),
            "answer": "Every fragment has its place: put the answer on the board to see the whole map.", "marks": {"spot": spot, "piece": goal[spot]}}


def status(level, work):
    spots = work["spots"]
    if solved(level, work):
        return "Every coast and road carries on. The map is whole."
    bad = len(chart.bad_joins(level, spots))
    return "%d of %d fragments placed. %s" % (sum(1 for v in spots if v is not None), len(spots),
                                              "Every placed line carries on." if not bad else "%d join%s not meet." % (bad, " does" if bad == 1 else "s do"))


def board(level, work, marks):
    spots = work["spots"]
    pieces = [dict(t, id=i, placed=i in spots, words=chart.describe(t)) for i, t in enumerate(level["tiles"])]
    frame = [{"spot": s, "side": side, "ends": [a, b], "road": road, "words": chart.SIDES[side]} for s, side, a, b, road in level["frame"]]
    return {"rows": level["rows"], "cols": level["cols"], "spots": list(spots), "pieces": pieces, "frame": frame,
            "bad": [list(b) for b in chart.bad_joins(level, spots)], "marks": marks}
