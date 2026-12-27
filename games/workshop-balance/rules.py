"""Blueprint Balance: lay beams on posts so every roof stone is held and no post carries more than its limit. Rules module for
shared/workshop_core.py; no DOM, no clock, no luck.

A board is {"beams": [[a, b], ...], "props": [x, ...]} with columns a < b, both sorted."""

import levels
import statics

CHAPTERS = levels.CHAPTERS
THING, THINGS = "plan", "plans"
REWARD_TITLE, REWARD_TITLE_ONE = "Sturdier buildings", "Sturdier building"
BEST_WORDS = "as sturdy as it can be"

LABELS = {
    "first_solve": "It Holds", "five_solves": "Sound Footing", "one_chapter": "Roofed Over", "half_way": "Halfway up the Beams",
    "all_solved": "Master of Loads", "own_hands": "By Feel", "second_opinion": "Second Opinion", "best_one": "Sturdy as Oak",
    "best_ten": "Built to Last", "best_all": "Nothing Creaks", "heavy_hand": "Heavy Timber", "prop_up": "Propped Up",
}
EXTRA = (
    ("heavy_hand", "Solve a plan where the beams have weight.", 1, lambda w: sum(1 for i in w.solved_ids if w.by_id[i]["heavy"])),
    ("prop_up", "Solve a plan from the Props and footings chapter.", 1, lambda w: sum(1 for i in w.solved_ids if w.by_id[i].get("props"))),
)
ABOUT = {
    "framing": "The builder chalks each roof on a board: where the posts stand, what each can bear and where the slates and stones will sit. "
               "Lay the beams so it all holds. The numbers are a simple model, not real engineering.",
    "how": [
        "Tap one post, then another, to lay a beam from the yard between them. Its length is the number of spaces it spans.",
        "Tap a laid beam to lift it again. Beams never overlap; a long one passes over the posts between without touching them.",
        "A stone on a beam is shared by its two posts: the nearer post takes more. A stone right over a beam's end goes to that post.",
        "Every stone needs a beam under it, and no post may carry more than its number.",
        "Each solved plan also shows how hard its busiest post works. The sturdiest plan is the one where that share is lowest.",
        "Keys: arrows are not needed; Tab moves between posts and beams, U undoes, C clears, N goes to the next plan, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing collapses and nothing is lost: undo and clear are free.",
               "No luck: every plan is proved to stand by trying every layout.", "Every plan is open from the start."],
}

_SOLUTIONS = {}


def answers(level):
    if level["id"] not in _SOLUTIONS:
        _SOLUTIONS[level["id"]] = statics.solutions(level)
    return _SOLUTIONS[level["id"]]


def letters(level):
    """{column: letter} for every post and footing, left to right."""
    columns = sorted({x for x, _ in level["posts"]} | {x for x, _ in level.get("footings", ())})
    return {x: "ABCDEFGHIJKL"[i] for i, x in enumerate(columns)}


def beams_of(work):
    return tuple(tuple(b) for b in work["beams"])


def stock_left(level, work):
    left = {int(k): v for k, v in level["stock"].items()}
    for a, b in work["beams"]:
        left[b - a] = left.get(b - a, 0) - 1
    return left


def start(level):
    return {"beams": [], "props": []}


def solved(level, work):
    return statics.stands(level, beams_of(work), work["props"])


def _int(value):
    return type(value) is int


def move(level, work, request):
    what = request.get("do")
    names = letters(level)
    beams = [list(b) for b in work["beams"]]
    props = list(work["props"])
    standing = statics.post_limits(level, props)
    if what == "prop":
        x = request.get("x")
        footings = dict(level.get("footings", ()))
        if not _int(x) or x not in footings:
            return None, "There is no footing there."
        if x in props:
            props.remove(x)
            beams = [b for b in beams if x not in b]
            return {"beams": beams, "props": props}, "The prop at %s is taken down, with any beam that rested on it." % names[x]
        if len(props) >= level.get("props", 0):
            return None, "There are only %d props. Take one down first." % level.get("props", 0)
        return {"beams": beams, "props": sorted(props + [x])}, "A prop now stands at %s." % names[x]
    a, b = request.get("a"), request.get("b")
    if not (_int(a) and _int(b)) or a == b:
        return None, "Pick two different posts."
    a, b = min(a, b), max(a, b)
    if what == "lift":
        if [a, b] not in beams:
            return None, "There is no beam there."
        beams.remove([a, b])
        return {"beams": beams, "props": props}, "Beam lifted back to the yard."
    if what != "lay":
        return None, "There is no such move."
    if a not in standing or b not in standing:
        return None, "A beam needs a standing post at both ends."
    if any(a < d and c < b for c, d in beams):
        return None, "That would cross a beam already laid. Lift it first."
    if stock_left(level, work).get(b - a, 0) < 1:
        return None, "The yard has no beam %d long to spare." % (b - a)
    return {"beams": sorted(beams + [[a, b]]), "props": props}, "A beam now rests from %s to %s." % (names[a], names[b])


def clean(level, data):
    if not isinstance(data, dict) or not isinstance(data.get("beams"), list) or not isinstance(data.get("props"), list):
        return None
    work = start(level)
    for x in data["props"]:
        work, _ = move(level, work, {"do": "prop", "x": x}) if _int(x) and x not in work["props"] else (None, "")
        if work is None:
            return None
    for beam in data["beams"]:
        if not isinstance(beam, list) or len(beam) != 2 or not all(_int(v) for v in beam) or beam[0] >= beam[1]:
            return None
        work, _ = move(level, work, {"do": "lay", "a": beam[0], "b": beam[1]})
        if work is None:
            return None
    return work


def score(level, work):
    return statics.peak(level, beams_of(work), work["props"])


def par(level):
    beams, props = answers(level)[0]
    return statics.peak(level, beams, props)


def _percent(share):
    return ("%.1f" % (float(share) * 100)).replace(".0", "") + "%"


def score_words(level, work):
    if not solved(level, work):
        return "Sturdiest possible: the busiest post at %s of its limit." % _percent(par(level))
    return "Busiest post: %s of its limit. Sturdiest possible: %s." % (_percent(score(level, work)), _percent(par(level)))


def _amount(value):
    return str(value.numerator) if value.denominator == 1 else ("%.1f" % float(value))


def status(level, work):
    carried, loose = statics.loads_on(level, beams_of(work), work["props"])
    limits = statics.post_limits(level, work["props"])
    names = letters(level)
    over = [x for x in sorted(limits) if carried[x] > limits[x]]
    if over:
        x = over[0]
        return "Post %s carries %s and can bear %d: too much." % (names[x], _amount(carried[x]), limits[x])
    if loose:
        return "%d of %d stones still have no beam under them." % (len(loose), len(level["stones"]))
    return "It stands. Every stone is held and no post is over."


def board(level, work, marks):
    carried, loose = statics.loads_on(level, beams_of(work), work["props"])
    names = letters(level)
    footings = dict(level.get("footings", ()))
    posts = []
    for x, limit in sorted(statics.post_limits(level, work["props"]).items()):
        posts.append({"x": x, "name": names[x], "limit": limit, "load": _amount(carried[x]), "over": carried[x] > limit, "prop": x in footings})
    unheld = {x for x, _ in loose}
    return {
        "width": level["width"], "posts": posts, "heavy": level["heavy"],
        "footings": [{"x": x, "name": names[x], "limit": limit, "raised": x in work["props"]} for x, limit in sorted(footings.items())],
        "props_left": level.get("props", 0) - len(work["props"]),
        "stones": [{"x": x, "weight": w, "held": x not in unheld} for x, w in level["stones"]],
        "beams": [{"a": a, "b": b, "from": names[a], "to": names[b]} for a, b in work["beams"]],
        "stock": [{"length": n, "left": c} for n, c in sorted(stock_left(level, work).items())],
        "marks": marks,
    }


def _nearest(level, work):
    """The standing layout that keeps the most of what is already laid; among equals, the sturdiest."""
    have = {tuple(b) for b in work["beams"]} | {("p", x) for x in work["props"]}

    def overlap(found):
        beams, props = found
        mine = set(beams) | {("p", x) for x in props}
        return len(have - mine), -len(have & mine)

    return min(answers(level), key=overlap)


def answer(level, work):
    beams, props = answers(level)[0]
    return {"beams": sorted(list(b) for b in beams), "props": sorted(props)}


def hint(level, work):
    names = letters(level)
    beams, props = _nearest(level, work)
    text = lambda pairs: ", ".join("%s to %s" % (names[a], names[b]) for a, b in pairs)
    best_beams, best_props = answers(level)[0]
    full = ("Lay beams %s." % text(sorted(best_beams))) + (" Raise the prop at %s." % ", ".join(names[x] for x in best_props) if best_props else "")
    wrong_beams = [b for b in work["beams"] if tuple(b) not in beams]
    wrong_props = [x for x in work["props"] if x not in props]
    if wrong_props:
        x = wrong_props[0]
        nudge, hint_words, marks = ("One of your props does not help.", "Take down the prop at %s." % names[x], [x])
    elif wrong_beams:
        a, b = wrong_beams[0]
        nudge, hint_words, marks = ("One of your beams is in the way of a sound plan.", "Lift the beam from %s to %s." % (names[a], names[b]), [a, b])
    else:
        new_props = [x for x in props if x not in work["props"]]
        if new_props:
            nudge, hint_words, marks = ("The standing posts are not enough.", "Raise a prop at %s." % names[new_props[0]], [new_props[0]])
        else:
            a, b = max((beam for beam in beams if list(beam) not in work["beams"]), key=lambda beam: beam[1] - beam[0])
            nudge, hint_words, marks = ("Think about where the longest missing beam should rest.",
                                        "Lay a beam from %s to %s, marked with dashes." % (names[a], names[b]), [a, b])
    return {"nudge": nudge, "hint": hint_words, "answer": full, "marks": {"cols": marks}}
