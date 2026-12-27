"""Rivet Hold: rivet loose plates to the anvil wall and to each other so that nothing can swing or slide, with as few rivets as you can. Rules module
for shared/workshop_core.py; no DOM, no clock, no luck.

A rivet goes through everything stacked at its hole and lets those pieces turn about it, but not come apart. A plate holds when no motion of any kind
is left to it: this is worked out from the small motions (slide across, slide down, turn) each plate could make with every rivet obeyed. The sums are
done in whole numbers modulo a large prime, so there is no rounding.

A board is {"rivets": [hole number, ...]} in rising order. A level's fields are in tools/make_levels.py."""

from itertools import combinations

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "frame", "frames"
REWARD_TITLE, REWARD_TITLE_ONE = "Ironwork wall", "New ironwork on the wall"
BEST_WORDS = "with the fewest rivets"
PRIME = 1000003

LABELS = {
    "first_solve": "Held Fast", "five_solves": "Good Heads", "one_chapter": "A Full Bay", "half_way": "Half the Wall",
    "all_solved": "Master Riveter", "own_hands": "No Plans Needed", "second_opinion": "Second Opinion", "best_one": "Spare the Iron",
    "best_ten": "Lean Frames", "best_all": "Not a Rivet Over", "every_chapter": "Every Bay", "big_frame": "Great Frames",
}
ABOUT = {
    "framing": "Loose plates hang against the anvil wall. A rivet goes through everything stacked at a hole and lets the pieces turn about it. Make "
               "the whole frame stiff, so that nothing can swing or slide.",
    "how": [
        "Tap a hole to set a rivet, tap it again to knock it out. The letters on a hole say what it goes through; # is the wall.",
        "A plate on one rivet swings. Two rivets into something that holds will hold it.",
        "Plates can hold each other: three pieces pinned in a ring are stiff, as long as the three rivets are not in one straight line.",
        "The list under the frame says which plates still move. You have only so many rivets in the tin.",
        "A best result uses as few rivets as any way can. Keys: U undoes, C clears, N goes on, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: rivets knock out freely.", "No luck: every frame is proved to hold.",
               "Every frame is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _big(workshop):
    return sum(1 for i in workshop.solved_ids if len(workshop.by_id[i]["plates"]) >= 5)


EXTRA = [("every_chapter", "Hold a frame in every chapter.", 4, _visited), ("big_frame", "Hold 4 frames of five plates or more.", 4, _big)]


def inside(rect, point):
    return rect[0] <= point[0] <= rect[2] and rect[1] <= point[1] <= rect[3]


def bodies(level, point):
    """What a rivet at `point` goes through: 0 is the wall, 1.. are the plates."""
    out = [0] if any(inside(w, point) for w in level["walls"]) else []
    return out + [i for i, plate in enumerate(level["plates"], 1) if inside(plate, point)]


def equations(level, rivets):
    rows, width = [], 3 * len(level["plates"])
    for n in rivets:
        x, y = level["holes"][n]
        through = bodies(level, (x, y))
        first = through[0]
        for other in through[1:]:
            across, down = [0] * width, [0] * width
            for body, sign in ((other, 1), (first, -1)):
                if body:
                    k = 3 * (body - 1)
                    across[k], across[k + 2] = sign, -sign * y
                    down[k + 1], down[k + 2] = sign, sign * x
            rows += [across, down]
    return rows


def reduce_rows(rows, prime=PRIME):
    """Reduced row echelon form modulo `prime`: {pivot column: row}."""
    pivots = {}
    for row in rows:
        row = [v % prime for v in row]
        for col, other in pivots.items():
            if row[col]:
                f = row[col]
                row = [(a - f * b) % prime for a, b in zip(row, other)]
        lead = next((i for i, v in enumerate(row) if v), None)
        if lead is None:
            continue
        inverse = pow(row[lead], prime - 2, prime)
        row = [v * inverse % prime for v in row]
        for col, other in pivots.items():
            if other[lead]:
                f = other[lead]
                pivots[col] = [(a - f * b) % prime for a, b in zip(other, row)]
        pivots[lead] = row
    return pivots


def held(level, rivets):
    """The numbers (from 0) of the plates that cannot move at all."""
    pivots = reduce_rows(equations(level, rivets))

    def fixed(col):
        return col in pivots and sum(1 for v in pivots[col] if v) == 1

    return [i for i in range(len(level["plates"])) if all(fixed(3 * i + d) for d in range(3))]


def stiff(level, rivets):
    return len(reduce_rows(equations(level, rivets))) == 3 * len(level["plates"])


def fewest(level, most=None):
    """A smallest set of holes that holds every plate, or None when even `most` rivets will not."""
    holes = range(len(level["holes"]))
    for n in range(1, (len(level["holes"]) if most is None else most) + 1):
        for chosen in combinations(holes, n):
            if stiff(level, chosen):
                return list(chosen)
    return None


def start(level):
    return {"rivets": []}


def solved(level, work):
    return stiff(level, work["rivets"])


def move(level, work, request):
    do, n = request.get("do"), request.get("hole")
    if do != "rivet" or type(n) is not int or not 0 <= n < len(level["holes"]):
        return None, "There is no such hole."
    rivets = list(work["rivets"])
    if n in rivets:
        rivets.remove(n)
        return {"rivets": rivets}, "Rivet knocked out."
    if len(rivets) >= level["limit"]:
        return None, "The tin is empty. Knock a rivet out first."
    return {"rivets": sorted(rivets + [n])}, "Rivet set."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"rivets"} or not isinstance(data["rivets"], list) or len(data["rivets"]) > level["limit"]:
        return None
    rivets = data["rivets"]
    if not all(type(n) is int and 0 <= n < len(level["holes"]) for n in rivets) or rivets != sorted(set(rivets)):
        return None
    return {"rivets": list(rivets)}


def answer(level, work):
    return {"rivets": list(level["answer"])}


def score(level, work):
    return len(work["rivets"])


def par(level):
    return len(level["answer"])


def score_words(level, work):
    n = score(level, work)
    return "%d rivet%s set. The leanest way uses %d." % (n, "" if n == 1 else "s", par(level))


def letter(body):
    return "#" if body == 0 else "ABCDEFGHIJ"[body - 1]


def status(level, work):
    firm = held(level, work["rivets"])
    loose = [letter(i + 1) for i in range(len(level["plates"])) if i not in firm]
    tin = "%d of %d rivets used." % (len(work["rivets"]), level["limit"])
    if not loose:
        return "Everything holds. %s" % tin
    return "Plate%s %s can still move. %s" % ("" if len(loose) == 1 else "s", ", ".join(loose), tin)


def _hole_words(level, n):
    x, y = level["holes"][n]
    return "%s at column %d, row %d" % ("".join(letter(b) for b in bodies(level, (x, y))), x + 1, y + 1)


def hint(level, work):
    mine = work["rivets"]
    goal = level["answer"]
    nudge = "Count what each plate needs: two rivets into something firm, or a place in a stiff ring with its neighbours."
    plan = "Rivet these: %s." % "; ".join(_hole_words(level, n) for n in goal)
    wrong = [n for n in mine if n not in goal]
    left = [n for n in goal if n not in mine]
    if solved(level, work):
        words, marks = "The frame holds.", {}
    elif wrong:
        words, marks = "Knock out the rivet %s." % _hole_words(level, wrong[0]), {"hole": wrong[0]}
    else:
        n = max(left, key=lambda n: (len(bodies(level, level["holes"][n])), 0 in bodies(level, level["holes"][n])))
        words, marks = "Set a rivet %s." % _hole_words(level, n), {"hole": n}
    return {"nudge": nudge, "hint": words, "answer": plan, "marks": marks}


def board(level, work, marks):
    firm = held(level, work["rivets"])
    cols = 1 + max(max(r[2] for r in level["plates"]), max(r[2] for r in level["walls"]))
    rows = 1 + max(max(r[3] for r in level["plates"]), max(r[3] for r in level["walls"]))
    plates = [{"name": letter(i + 1), "rect": list(r), "held": i in firm} for i, r in enumerate(level["plates"])]
    holes = []
    for n, (x, y) in enumerate(level["holes"]):
        holes.append({"x": x, "y": y, "joins": "".join(letter(b) for b in bodies(level, (x, y))), "set": n in work["rivets"]})
    return {"cols": cols, "rows": rows, "walls": [list(w) for w in level["walls"]], "plates": plates, "holes": holes, "limit": level["limit"],
            "used": len(work["rivets"]), "marks": marks}
