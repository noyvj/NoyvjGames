"""Colour of Heat: choose the colour each job is worked at, so the piece is always hot enough and never too hot, on as little coal as you can. Rules
module for shared/workshop_core.py; no DOM, no clock (the piece cools only when a job is done), no luck.

A board is {"work": [colour number, ...]}, one for each job done so far. Everything else (the heat left in the piece, the coal burned) is worked out
again from the start. A level's fields are in tools/make_levels.py."""

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "piece", "pieces"
REWARD_TITLE, REWARD_TITLE_ONE = "The nail tray", "New work in the tray"
BEST_WORDS = "on the least coal"
COLOURS = ["Black iron", "Dim red", "Blood red", "Cherry", "Orange", "Lemon", "Yellow", "White"]
RAKE = 2          # coal to stir the fire up, every time the piece goes in
QUENCH = 7        # a job that cools this much leaves the piece black

LABELS = {
    "first_solve": "First Heat", "five_solves": "Good Fire", "one_chapter": "A Full Rack", "half_way": "Halfway Hot",
    "all_solved": "Reader of Colours", "own_hands": "Smith's Eye", "second_opinion": "Second Opinion", "best_one": "Banked Fire",
    "best_ten": "Thrifty Smith", "best_all": "Not a Coal Wasted", "every_chapter": "Every Kind of Iron", "temperer": "Straw and Blue",
}
ABOUT = {
    "framing": "Iron tells its heat by its colour. Each job on a piece needs the colour to be right: too cold and it will not move, too hot and it "
               "burns. The piece keeps some of its heat from one job to the next, so plan the fire ahead.",
    "how": [
        "Do the jobs in order. For each one, choose the colour you work it at.",
        "Choosing the colour the piece already has costs nothing. A hotter colour means a trip to the fire: 2 coal, and 1 more for each colour step up.",
        "You cannot work a piece colder than it is. Every job takes some colour out of it, and a quench leaves it black.",
        "Fine steel may only be worked above the marked colour a few times. The coal bin is all you have.",
        "Undo takes back a job and Clear starts the piece again. A best result burns as little coal as any way can.",
        "Keys: 0 to 7 choose a colour, U undoes, C clears, N goes to the next piece, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the piece cools only when you finish a job.", "Nothing is lost: undo and clear are free.",
               "No luck: every piece is proved to be workable.", "Every piece is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _tempered(workshop):
    return sum(1 for i in workshop.solved_ids if any(s["cool"] >= QUENCH for s in workshop.by_id[i]["stages"]))


EXTRA = [("every_chapter", "Finish a piece in every chapter.", 4, _visited), ("temperer", "Finish 4 pieces that are quenched.", 4, _tempered)]


def after(stage, heat):
    return max(0, heat - stage["cool"])


def replay(level, done):
    """(heat left, coal burned, times above the fine-steel colour) after the jobs in `done`; None if one of them was not allowed."""
    heat, coal, high = 0, 0, 0
    for i, h in enumerate(done):
        if i >= len(level["stages"]) or _why(level, i, heat, coal, high, h):
            return None
        coal += cost(heat, h)
        high += 1 if level["fine"] and h > level["fine"][0] else 0
        heat = after(level["stages"][i], h)
    return heat, coal, high


def cost(heat, chosen):
    return RAKE + chosen - heat if chosen > heat else 0


def _why(level, i, heat, coal, high, chosen):
    stage = level["stages"][i]
    if chosen < stage["lo"]:
        return "too cold for this job"
    if chosen > stage["hi"]:
        return "too hot for this job"
    if chosen < heat:
        return "the piece is already hotter"
    if coal + cost(heat, chosen) > level["budget"]:
        return "not enough coal"
    if level["fine"] and chosen > level["fine"][0] and high >= level["fine"][1]:
        return "the fine steel would coarsen"
    return ""


def best(level, done=()):
    """The colours for the remaining jobs that burn the least coal: (coal for those jobs, list), or None when there is no way from here."""
    now = replay(level, list(done))
    if now is None:
        return None
    memo = {}

    def go(i, heat, coal, high):
        if i == len(level["stages"]):
            return 0, []
        key = (i, heat, coal, high)
        if key not in memo:
            found = None
            for h in range(len(COLOURS)):
                if _why(level, i, heat, coal, high, h):
                    continue
                extra = cost(heat, h)
                rest = go(i + 1, after(level["stages"][i], h), coal + extra, high + (1 if level["fine"] and h > level["fine"][0] else 0))
                if rest is not None and (found is None or extra + rest[0] < found[0]):
                    found = (extra + rest[0], [h] + rest[1])
            memo[key] = found
        return memo[key]

    return go(len(done), *now)


def start(level):
    return {"work": []}


def solved(level, work):
    return len(work["work"]) == len(level["stages"]) and replay(level, work["work"]) is not None


def move(level, work, request):
    do, h = request.get("do"), request.get("heat")
    if do != "work" or type(h) is not int or not 0 <= h < len(COLOURS):
        return None, "There is no such colour."
    done = list(work["work"])
    if len(done) >= len(level["stages"]):
        return None, "The piece is finished. Undo or Clear to try another way."
    heat, coal, high = replay(level, done)
    why = _why(level, len(done), heat, coal, high, h)
    if why:
        return None, "%s: %s." % (COLOURS[h], why)
    name = level["stages"][len(done)]["name"]
    spent = cost(heat, h)
    return {"work": done + [h]}, "%s at %s%s." % (name, COLOURS[h].lower(), ", %d coal" % spent if spent else ", no coal needed")


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"work"} or not isinstance(data["work"], list) or len(data["work"]) > len(level["stages"]):
        return None
    done = data["work"]
    if not all(type(h) is int and 0 <= h < len(COLOURS) for h in done) or replay(level, done) is None:
        return None
    return {"work": list(done)}


def answer(level, work):
    return {"work": list(level["answer"])}


def score(level, work):
    return replay(level, work["work"])[1]


def par(level):
    return replay(dict(level, budget=10 ** 6), level["answer"])[1]


def score_words(level, work):
    return "%d coal burned. The most careful way burns %d." % (score(level, work), par(level))


def status(level, work):
    heat, coal, _ = replay(level, work["work"])
    if solved(level, work):
        return "The piece is finished, on %d coal." % coal
    stage = level["stages"][len(work["work"])]
    words = "The piece is %s. %d of %d coal left." % (COLOURS[heat].lower(), level["budget"] - coal, level["budget"])
    if best(level, work["work"]) is None:
        words += " There is no way to finish from here: undo a job."
    elif heat > stage["hi"]:
        words += " It is too hot for the next job."
    return words


def hint(level, work):
    done = work["work"]
    plan = "From a cold piece: %s." % ", ".join("%s %s" % (s["name"].lower(), COLOURS[h].lower()) for s, h in zip(level["stages"], level["answer"]))
    ahead = best(level, done)
    if ahead is None:
        return {"nudge": "From here the piece cannot be finished.", "hint": "Undo a job, or Clear and look further ahead.", "answer": plan, "marks": {}}
    nudge = "Look two jobs ahead: one hot heat can carry the piece through both, or burn it on the second."
    if not ahead[1]:
        return {"nudge": nudge, "hint": "Nothing is left to do.", "answer": plan, "marks": {}}
    stage = level["stages"][len(done)]
    return {"nudge": nudge, "hint": "For %s, work at %s." % (stage["name"].lower(), COLOURS[ahead[1][0]].lower()), "answer": plan,
            "marks": {"heat": ahead[1][0]}}


def board(level, work, marks):
    done = work["work"]
    heat, coal, high = replay(level, done)
    stages = []
    for i, stage in enumerate(level["stages"]):
        stages.append({"name": stage["name"], "lo": stage["lo"], "hi": stage["hi"], "cool": stage["cool"], "quench": stage["cool"] >= QUENCH,
                       "worked": done[i] if i < len(done) else None, "state": "done" if i < len(done) else "now" if i == len(done) else "later"})
    choices = []
    if len(done) < len(stages):
        for h in range(len(COLOURS)):
            choices.append({"heat": h, "name": COLOURS[h], "cost": cost(heat, h), "why": _why(level, len(done), heat, coal, high, h)})
    fine = None
    if level["fine"]:
        fine = {"above": COLOURS[level["fine"][0]], "times": level["fine"][1], "used": high}
    return {"colours": COLOURS, "stages": stages, "heat": heat, "coal": coal, "budget": level["budget"], "fine": fine, "choices": choices,
            "marks": marks}
