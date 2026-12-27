"""Almanac Figures: draw the one unbroken line through the stars that the old almanac's rules allow. The rules module shared/workshop_core.py
drives; no DOM, no clock, no luck.

A board is {"line": [star numbers, the lamp star first]}. The geometry is figure.py."""

import figure
import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "figure", "figures"
REWARD_TITLE, REWARD_TITLE_ONE = "Almanac pages", "New almanac page"

LABELS = {
    "first_solve": "First Figure", "five_solves": "A Week of Clear Nights", "one_chapter": "A Whole Season", "half_way": "Half the Sky",
    "all_solved": "The Full Almanac", "own_hands": "No Chart Needed", "second_opinion": "Second Look",
    "every_chapter": "Every Season Seen", "two_chapters": "Two Full Seasons",
}
ABOUT = {
    "framing": "The observatory's old almanac names figures in the sky, but its drawings have faded. Only the rules under each name are left. "
               "Draw each figure again, one unbroken line from the lamp star. The almanac and its figures are invented.",
    "how": [
        "The line starts at the star with the lamp ring. Tap a star to join it next. Tap the last star to take it back, or an earlier one to cut back to it.",
        "Each figure lists its own rules: how many stars, how far one line may reach, and the order of star shapes along it.",
        "No line may cross or touch another, or pass through a star.",
        "A dashed ring marks a star the figure must visit. A double ring marks the star where the line ends.",
        "Each figure has exactly one line that keeps every rule.",
        "Keys: arrows move between stars, Backspace takes back a star, U undoes, C clears, N goes to the next figure, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed.", "Nothing is lost: undo and clear are free.", "No luck: every figure is proved to have exactly one answer.",
               "Every figure is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _full(workshop):
    return sum(1 for c in workshop.chapters if all(lv["id"] in workshop.solved_ids for lv in c["levels"]))


EXTRA = [("every_chapter", "Draw a figure in every season.", 4, _visited), ("two_chapters", "Draw every figure in two seasons.", 2, _full)]


def start(level):
    return {"line": [level["start"]]}


def solved(level, work):
    return figure.complete(level, work["line"])


def move(level, work, request):
    line, star = list(work["line"]), request.get("star")
    if request.get("do") != "join":
        return None, "There is no such move."
    if type(star) is not int or not 0 <= star < len(level["stars"]):
        return None, "There is no such star."
    if star in line:
        at = line.index(star)
        if at == len(line) - 1:
            if at == 0:
                return None, "The line starts at the lamp star. It stays."
            return {"line": line[:-1]}, "One star taken back."
        return {"line": line[:at + 1]}, "The line is cut back to that star."
    why = figure.refusal(level, line, star)
    if why:
        return None, why
    line.append(star)
    return {"line": line}, "Joined. %d of %d stars." % (len(line), level["count"])


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"line"} or not isinstance(data["line"], list):
        return None
    line = data["line"]
    if not line or any(type(v) is not int or not 0 <= v < len(level["stars"]) for v in line) or line[0] != level["start"]:
        return None
    for i in range(1, len(line)):
        if figure.refusal(level, line[:i], line[i]):
            return None
    return {"line": list(line)}


def answer(level, work):
    return {"line": list(level["answer"])}


def _place(level, star):
    s = level["stars"][star]
    return "row %d, column %d" % (s[0] + 1, s[1] + 1)


def hint(level, work):
    goal, line = level["answer"], work["line"]
    right = 1
    while right < min(len(line), len(goal)) and line[right] == goal[right]:
        right += 1
    at = min(right, len(goal) - 1)
    nudge = ("The line goes wrong after star %d." % right if len(line) > right
             else "Look first at the stars that have the fewest neighbours within reach.")
    listed = "; ".join(_place(level, s) for s in goal)
    return {"nudge": nudge, "hint": "Star %d of the line is in %s." % (at + 1, _place(level, goal[at])),
            "answer": "In order: %s." % listed, "marks": {"star": goal[at]}}


def status(level, work):
    line = work["line"]
    if solved(level, work):
        return "The figure is drawn."
    words = "%d of %d stars on the line." % (len(line), level["count"])
    ringed = level.get("ringed", [])
    if ringed:
        words += " %d of %d ringed stars reached." % (sum(1 for s in ringed if s in line), len(ringed))
    if len(line) == level["count"]:
        words += " Something does not fit yet: check the ringed and ending stars%s." % (" and the closing line" if level.get("closed") else "")
    return words


def rule_lines(level, work):
    line = work["line"]
    full = len(line) == level["count"]
    order = ", ".join(figure.name_of(k) for k in level["pattern"])
    out = [("Join %d stars in one line, starting at the lamp star." % level["count"], "holds" if full else "open"),
           ("No line is longer than %d squares, across or down." % level["reach"], "holds" if full else "open"),
           ("Star shapes go %s, then repeat." % order.replace(" star", ""), "holds" if full else "open")]
    if level.get("rising"):
        out.append(("Each line is at least as long as the one before.", "holds" if full else "open"))
    if level.get("ringed"):
        out.append(("The line visits every star with a dashed ring.", "holds" if all(s in line for s in level["ringed"]) else ("broken" if full else "open")))
    if level.get("end") is not None:
        out.append(("The line ends on the star with the double ring.", ("holds" if line[-1] == level["end"] else "broken") if full else "open"))
    if level.get("closed"):
        out.append(("A last line of the same kind closes the figure back to the lamp star.",
                    ("holds" if figure.closes(level, line) else "broken") if full else "open"))
    return [{"text": t, "state": s} for t, s in out]


def board(level, work, marks):
    line = work["line"]
    stars = [{"id": i, "r": s[0], "c": s[1], "kind": s[2], "words": figure.name_of(s[2]), "start": i == level["start"],
              "ringed": i in level.get("ringed", []), "end": i == level.get("end"), "order": line.index(i) + 1 if i in line else 0}
             for i, s in enumerate(level["stars"])]
    loop = bool(level.get("closed")) and len(line) == level["count"] and figure.closes(level, line)
    return {"w": level["w"], "h": level["h"], "stars": stars, "line": list(line), "loop": loop, "rules": rule_lines(level, work), "marks": marks}
